import http.client
import json
from pathlib import Path
import socket
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_privacy import (CATEGORIES, FIRST, HSTS, INSECURE, LEFT_OUT, LIVE, RESULTS_HOST, RESULTS_PORT, SAVED,
                           SECOND, UPGRADABLE, Front, Leaks, Quiet, Session, check, counts, encode, outcome, reduce,
                           route, summary, tracker_cookies)
from servo_score import DATA


def raw(**categories):
    return {**{category: {} for category in CATEGORIES}, **categories}


class RouteTests(unittest.TestCase):
    def test_follows_the_nginx_configuration(self):
        self.assertEqual(route("https", SECOND, "/live/ctr?type=css")[:2], (LIVE, "/ctr?type=css"))
        self.assertEqual(route("https", FIRST, "/query.html")[:2], ("static", "/query.html"))
        self.assertEqual(route("https", RESULTS_HOST, "/post")[:2], (RESULTS_PORT, "/post"))
        self.assertEqual(route("https", HSTS, "/set_hsts.png")[:2], (LIVE, "/set_hsts.png"))
        for scheme in ("http", "https"):
            self.assertEqual(route(scheme, UPGRADABLE, "/content/image.png")[:2], ("live", "/image.png"))
        self.assertEqual(route("http", INSECURE[0], "/content/test.js")[:2], ("live", "/test.js"))

    def test_the_first_site_has_no_live_server(self):
        self.assertEqual(route("https", FIRST, "/live/ctr")[0], "static")

    def test_only_the_upgradable_host_answers_both_schemes(self):
        self.assertEqual(route("https", INSECURE[1], "/insecure.html")[0], 404)
        status, _, headers = route("http", SECOND, "/misc.html?a=1")
        self.assertEqual((status, headers["Location"]), (301, f"https://{SECOND}/misc.html?a=1"))

    def test_an_insecure_answer_sets_no_hsts_state(self):
        self.assertNotIn("Strict-Transport-Security", route("http", HSTS, "/test_hsts.png")[2])
        self.assertIn("Strict-Transport-Security", route("https", SECOND, "/misc.html")[2])


class LeaksTests(unittest.TestCase):
    def test_a_tracker_leaks_when_it_gets_its_cookie_back(self):
        leaks = Leaks()
        cookie = leaks.note("t.example", {"sessionId": ["7"], "pto_write_cookie": ["true"]}, None)
        self.assertIn("pto_cookie=7;", cookie["Set-Cookie"])
        read = {"sessionId": ["7"], "pto_read_cookie": ["true"]}
        leaks.note("other.example", read, None)
        leaks.note("other.example", read, "pto_cookie=8")
        self.assertEqual(leaks.hosts, {})
        self.assertEqual(leaks.note("t.example", read, "a=b; pto_cookie=7"), {})
        self.assertEqual(leaks.hosts, {"7": {"t.example"}})

    def test_reports_each_tracker(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, "static/trackers.json")
            path.parent.mkdir()
            path.write_text(json.dumps([{"name": "T", "url": "https://t.example/x"},
                                        {"name": "U", "url": "https://u.example/x"}]))
            self.assertEqual(tracker_cookies(Path(temp), {"t.example"}),
                             {"T": {"passed": False}, "U": {"passed": True}})


class FrontTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        Path(temp.name, "static").mkdir()
        Path(temp.name, "static/insecure.html").write_text("page")
        Path(temp.name, "secret").write_text("secret")
        self.server = Quiet(("127.0.0.1", 0), Front)
        self.server.tests, self.server.trackers, self.server.secure_hosts = Path(temp.name).resolve(), set(), {SECOND}
        self.server.leaks = Leaks()
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, url):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=5)
        self.addCleanup(connection.close)
        connection.request("GET", url)
        response = connection.getresponse()
        return response.status, response.read()

    def test_serves_only_the_folder(self):
        self.assertEqual(self.get(f"http://{INSECURE[1]}/insecure.html?sessionId=1"), (200, b"page"))
        self.assertEqual(self.get(f"http://{INSECURE[1]}/../secret")[0], 404)
        self.assertEqual(self.get("http://elsewhere.example/")[0], 404)

    def test_refuses_tunnels_to_other_hosts(self):
        for host in ("elsewhere.example:443", f"{SECOND}:22"):
            with socket.create_connection(self.server.server_address, timeout=5) as client:
                client.sendall(f"CONNECT {host} HTTP/1.1\r\n\r\n".encode())
                self.assertIn(b" 502 ", client.recv(100))

    def tunnel(self, data):
        with socket.create_connection(self.server.server_address, timeout=5) as client:
            client.sendall(f"CONNECT {INSECURE[1]}:443 HTTP/1.1\r\n\r\n".encode())
            self.assertIn(b" 200 ", client.recv(1000))
            client.sendall(data)
            return client.recv(1000)

    def test_answers_plain_http_in_a_tunnel(self):
        # Servo sends http: requests this way.
        self.assertIn(b" 200 ", self.tunnel(b"GET /insecure.html HTTP/1.1\r\nHost: x\r\n\r\n"))

    def test_an_insecure_host_has_no_tls(self):
        try:
            self.assertEqual(self.tunnel(b"\x16\x03\x01"), b"")
        except ConnectionResetError:
            pass


class SessionTests(unittest.TestCase):
    def test_reads_one_message_a_line(self):
        with socket.create_server(("127.0.0.1", 0)) as server:
            def answer():
                client, _ = server.accept()
                client.sendall(b'{"sessionId": "7"}\n{"data": {"a"')
                client.sendall(b': 1}}\n')
                self.addCleanup(client.close)
            threading.Thread(target=answer, daemon=True).start()
            session = Session(server.getsockname()[1])
            self.addCleanup(session.socket.close)
            self.assertEqual((session.id, session.value(5)), ("7", {"a": 1}))
            with self.assertRaises(TimeoutError):
                session.value(0.1)


class ResultTests(unittest.TestCase):
    def test_sorts_results_as_the_published_tables_do(self):
        self.assertEqual(outcome({"passed": True}), "pass")
        self.assertEqual(outcome({"passed": False}), "fail")
        self.assertEqual(outcome({"unsupported": True, "testFailed": False}), "unsupported")
        self.assertEqual(outcome({"testFailed": True}), "inconclusive")

    def test_leaves_out_what_needs_the_network(self):
        name = "H3 connection"
        self.assertIn(name, LEFT_OUT)
        found = reduce(raw(supercookies={name: {"passed": True}, "blob": {"passed": True, "write": "source"}}))
        self.assertEqual(found["supercookies"], {"blob": {"outcome": "pass"}})

    def test_counts_only_the_tests_that_apply(self):
        first = reduce(raw(supercookies={"a": {"passed": True}, "b": {"passed": False}, "c": {"unsupported": True}}))
        second = reduce(raw(supercookies={"a": {"passed": True}, "b": {"passed": True}, "c": {"testFailed": True}}))
        self.assertEqual(counts(first)["total"], {"pass": 1, "fail": 1, "unsupported": 1, "inconclusive": 0})
        text = summary({"revision": "0" * 40, "date": "2026-12-23", "platform": "Linux", "browsers": {
            "servo": {"results": first}, "chrome": {"results": second}}})
        self.assertIn("| Total | 1 of 2 (1 unsupported) | 2 of 2 (1 inconclusive) |", text)
        self.assertIn("| b | fail | pass |", text)
        self.assertNotIn("| a |", text)


class SavedTests(unittest.TestCase):
    def setUp(self):
        self.text = SAVED.read_text()
        self.data = json.loads(self.text)

    def test_the_saved_run_is_complete_and_marked_preliminary(self):
        check(self.data)
        self.assertIs(self.data["preliminary"], True)
        self.assertEqual(encode(self.data), self.text)

    def test_the_note_has_the_saved_table(self):
        table = summary(self.data).split("\n\n")[1].split("\n")[2:]
        note = (DATA / "notes/privacy-checks.md").read_text()
        for row in table:
            self.assertIn(row, note)

    def test_rejects_a_run_with_different_tests_or_flags(self):
        del self.data["browsers"]["base"]["results"]["https"]["Upgradable image"]
        with self.assertRaisesRegex(ValueError, "same tests"):
            check(self.data)
        self.data = json.loads(self.text)
        self.data["browsers"]["servo"]["flags"] = ["--pref=a=false"]
        with self.assertRaisesRegex(ValueError, "flags"):
            check(self.data)


if __name__ == "__main__":
    unittest.main()
