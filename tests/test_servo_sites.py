import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_sites
from servo_sites import check, counts, encode, load, record, save, sites, summary, visit
from servo_score import PINS

# Stands in for servoshell: a WebDriver server that loads, fails, times out, hangs or panics by URL.
DRIVER = '''#!/usr/bin/env python3
import http.server, json, os, sys, time
class Driver(http.server.BaseHTTPRequestHandler):
    def answer(self, status, value):
        body = json.dumps({"value": value}).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        self.answer(200, {"ready": True})
    def do_DELETE(self):
        self.answer(200, None)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/session":
            return self.answer(200, {"sessionId": "1"})
        if self.path.endswith("/url"):
            Driver.failure = "Connection refused" if "refused" in body["url"] else None
        if self.path.endswith("/url") and "panic" in body["url"]:
            print("thread 'Script' panicked at components/script/dom/node.rs:12:5:\\nindex 7 out of range",
                  file=sys.stderr, flush=True)
            os._exit(101)
        if self.path.endswith("/url") and "slow" in body["url"]:
            return self.answer(500, {"error": "timeout", "message": ""})
        if self.path.endswith("/url") and "hang" in body["url"]:
            time.sleep(30)
        if self.path.endswith("/execute/sync"):
            return self.answer(200, {"elements": 3, "text": 40, "height": 600, "host": "site.example",
                                     "failure": Driver.failure})
        self.answer(200, None)
    def log_message(self, *args):
        pass
port = int(next(arg for arg in sys.argv if arg.startswith("--webdriver=")).split("=")[1])
http.server.HTTPServer(("127.0.0.1", port), Driver).serve_forever()
'''


def report(*rows):
    """A report of visits by servo, nightly and chrome, each given as a status and its text."""
    found = [{"url": url, "visits": {name: {"status": status, "text": text} for name, (status, text) in
                                     zip(("servo", "nightly", "chrome"), visits)}, **extra}
             for url, visits, extra in rows]
    return {"date": "2026-12-23", "platform": "Linux x86_64", "limit": 30,
            "browsers": {"servo": "Servo 1", "nightly": "Servo 0", "chrome": "Chrome 159"}, "sites": found}


# Stands in for recording a site. It runs in its own process, so it can't be a mock.
def capture(chrome, url, folder, limit, found):
    os.setsid()
    host = url.split("/")[2]
    with (folder / "tries").open("a") as tries:
        tries.write(host + " ")
    if host == "hang.example":
        time.sleep(600)
    found.put({"status": 200, "answers": 3})


class SitesTests(unittest.TestCase):
    def test_a_site_that_hangs_is_kept_without_answers_and_the_next_is_recorded(self):
        with tempfile.TemporaryDirectory() as temp, mock.patch("builtins.print"):
            record("chrome", ["https://hang.example/", "https://a.example/"], Path(temp), 1, capture)
            index = json.loads(Path(temp, "index.json").read_text())
            self.assertEqual(index, {
                "https://hang.example/": {"status": None, "error": "The recorder hung", "answers": 0},
                "https://a.example/": {"status": 200, "answers": 3}})
            self.assertEqual(json.loads(Path(temp, "hang.example.har").read_text()), {"log": {"entries": []}})
            self.assertEqual(Path(temp, "tries").read_text(), "hang.example hang.example a.example ")

    def test_a_visit_ends_as_a_load_an_error_a_timeout_or_a_crash(self):
        with tempfile.TemporaryDirectory() as temp:
            driver = Path(temp) / "servoshell"
            driver.write_text(DRIVER)
            driver.chmod(driver.stat().st_mode | stat.S_IXUSR)
            loaded = visit("servo", driver, "https://site.example/", 1)
            self.assertEqual({key: loaded[key] for key in ("status", "elements", "text", "host")},
                             {"status": "load", "elements": 3, "text": 40, "host": "site.example"})
            # Servo's own page about a failed load isn't the site.
            self.assertEqual(visit("servo", driver, "https://site.example/refused", 1),
                             {"status": "error", "error": "Connection refused"})
            # A browser that enforces the limit still says what the page holds.
            self.assertEqual(visit("servo", driver, "https://site.example/slow", 1),
                             {"status": "timeout", "elements": 3, "text": 40, "height": 600, "host": "site.example"})
            with mock.patch.object(servo_sites, "GRACE", 0):
                self.assertEqual(visit("servo", driver, "https://site.example/hang", 1), {"status": "timeout"})
            crashed = visit("servo", driver, "https://site.example/panic", 1)
            self.assertEqual(crashed["status"], "crash")
            self.assertEqual(crashed["signature"], "components/script/dom/node.rs:12:5 | index N out of range")

    def test_a_replay_sends_each_browser_through_the_proxy(self):
        proxy = (8899, "/recordings/mitmproxy/mitmproxy-ca-cert.pem")
        for name in ("chrome", "firefox"):
            capabilities = servo_sites.launch(name, "/usr/bin/" + name, 4444, "/tmp/x", proxy)[1]
            self.assertEqual(capabilities["proxy"]["sslProxy"], "127.0.0.1:8899")
            self.assertTrue(capabilities["acceptInsecureCerts"])
            self.assertNotIn("proxy", servo_sites.launch(name, "/usr/bin/" + name, 4444, "/tmp/x")[1])
        with mock.patch.object(servo_sites, "process_flags", return_value=[]):
            line = servo_sites.launch("servo", "/servo", 4444, "/tmp/x", proxy)[0]
            direct = servo_sites.launch("servo", "/servo", 4444, "/tmp/x")[0]
        self.assertIn("--pref=network_https_proxy_uri=http://127.0.0.1:8899", line)
        self.assertIn("--certificate-path=/recordings/mitmproxy/mitmproxy-ca-cert.pem", line)
        self.assertFalse([part for part in direct if "proxy" in part])

    def test_counts_use_the_sites_chrome_was_let_into(self):
        data = report(
            ("https://a.example/", (("load", 900), ("load", 100), ("load", 1000)), {}),
            # Servo shows under half of Chrome's text. The nightly never finishes.
            ("https://b.example/", (("load", 400), ("timeout", 0), ("load", 1000)), {}),
            # The site answered Chrome with an error when it was recorded, so nobody is counted.
            ("https://c.example/", (("load", 50), ("load", 50), ("load", 50)), {"recorded": {"status": 403}}),
            ("https://d.example/", (("crash", 0), ("load", 10), ("error", 0)), {"recorded": {"status": 200}}),
            ("https://e.example/", (("load", 5), ("load", 5), ("load", 5)), {"recorded": {"status": None}}),
            # The recording lost the page, so it comes back empty and there is no text to compare.
            ("https://f.example/", (("load", 0), ("load", 0), ("load", 0)), {"recorded": {"status": 200}}))
        found = counts(data)
        self.assertEqual((found["sites"], found["reference"]), (6, 2))
        self.assertEqual(found["browsers"]["servo"], {"load": 5, "timeout": 0, "crash": 1, "error": 0, "shown": 1, "stuck": 0})
        self.assertEqual(found["browsers"]["nightly"], {"load": 5, "timeout": 1, "crash": 0, "error": 0, "shown": 0, "stuck": 1})
        self.assertEqual(found["browsers"]["chrome"]["shown"], 2)
        text = summary(data)
        self.assertIn("| servo | Servo 1 | 5 | 0 | 1 | 0 | 1 of 2 |", text)
        self.assertIn("| https://b.example/ | load 400 | 1000 |", text)
        self.assertNotIn("| https://c.example/", text)

    def test_a_saved_report_visits_the_sample(self):
        urls = sites()
        self.assertEqual(len(urls), 100)
        self.assertEqual(len(set(urls)), 100)
        self.assertTrue(all(url.startswith("https://") and url.endswith("/") for url in urls))
        data = report(*((url, (("load", 1), ("load", 1), ("load", 1)), {}) for url in urls))
        with tempfile.TemporaryDirectory() as temp:
            source, saved = Path(temp) / "run.json", Path(temp) / "sites.json"
            source.write_text(encode(data))
            stage = PINS["patches"][-1]["name"]
            save(saved, stage, source)
            # One site on each line, so a new run reads as a list of changed sites.
            self.assertEqual(sum(line.startswith('  {"url":') for line in saved.read_text().splitlines()), 100)
            self.assertEqual(load(saved)["counts"]["browsers"]["servo"]["shown"], 100)
            self.assertEqual(json.loads(saved.read_text()), {"stage": stage, **data})
            with self.assertRaisesRegex(ValueError, "No stage"):
                save(saved, "nosuchstage", source)
            self.assertIsNone(load(Path(temp) / "missing.json"))
        data["sites"].pop()
        with self.assertRaisesRegex(ValueError, "sites.txt"):
            check(data)
        del data["browsers"]["chrome"]
        with self.assertRaisesRegex(ValueError, "servo and chrome"):
            check(data)


if __name__ == "__main__":
    unittest.main()
