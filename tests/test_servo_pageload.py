import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_pageload
from servo_pageload import (
    LIST, MITM, NAMES, OPTIONS, PLAYBACK, RECORDINGS, REPLAYED, SAVED, TESTS, Playback, check, encode, fetch,
    firefox_prefs,
    load, medians, pin, playback_command, recording, sample, summary, table,
)
from servo_score import PINS

# Stands in for chromedriver: answers the WebDriver commands of one page load, and logs
# the page as the replay would.
DRIVER = """#!{python}
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

class Commands(BaseHTTPRequestHandler):
    def answer(self, value, status=200):
        body = json.dumps({{"value": value}}).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/session/one/screenshot" and {mode!r} == "unpainted":
            self.answer({{"error": "timeout", "message": "still painting"}}, 500)
        elif self.path == "/session/one/screenshot":
            self.answer("cGFpbnRlZA==")
        else:
            # A window is its viewport and a frame around it.
            self.answer({{"ready": True, "width": viewport[0] + 16, "height": viewport[1] + 100}})

    def do_DELETE(self):
        self.answer(None)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/session":
            self.answer({{"sessionId": "one"}})
        elif self.path == "/session/one/url" and {mode!r} == "crash":
            os._exit(1)
        elif self.path == "/session/one/url" and {mode!r} == "timeout":
            self.answer({{"error": "timeout", "message": "still loading"}}, 500)
        elif {mode!r} == "dialog" and self.path.split("/")[-1] in ("url", "async"):
            self.answer({{"error": "unexpected alert open", "message": "a dialog is open"}}, 500)
        elif self.path == "/session/one/url":
            with open({log!r}, "a") as log:
                for url, replayed in ({answered!r}, True), (body["url"] + "missing.js", False):
                    log.write(json.dumps({{"url": url, "status": 200, "replayed": replayed}}) + "\\n")
            self.answer(None)
        elif self.path == "/session/one/execute/async":
            self.answer({report!r})
        elif self.path == "/session/one/execute/sync":
            self.answer(viewport)
        elif self.path == "/session/one/window/rect" and {mode!r} != "fixed":
            viewport[:] = body["width"] - 16, body["height"] - 100
            self.answer(None)
        else:
            self.answer(None)

    def log_message(self, *args):
        pass

viewport = [1024, 668]
HTTPServer(("127.0.0.1", int(sys.argv[1].split("=")[1])), Commands).serve_forever()
"""
REPORT = {"url": "https://site.example/", "title": "Site", "response": 20.04, "load": 300.26, "elements": 9,
          "height": 700, "first-paint": 90, "first-contentful-paint": 120.5, "lcp": 250}


def served(test, body):
    """Serve the same bytes for every path on a loopback port. Return the URL and the requests made."""
    hits = []

    class Files(BaseHTTPRequestHandler):
        def do_GET(self):
            hits.append(self.path)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Files)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return f"http://127.0.0.1:{server.server_port}/file", hits


def pinned(name, body):
    return {"filename": name, "size": len(body), "digest": hashlib.sha512(body).hexdigest()}


def samples(site, browser, loads, **fixed):
    return [{"site": site, "browser": browser, "round": index, "status": "ok", "load": value, **fixed}
            if value else {"site": site, "browser": browser, "round": index, "status": "timeout"}
            for index, value in enumerate(loads)]


class PageLoadTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def checkout(self, version="12.2.1", visibility="public"):
        """The parts of a Firefox checkout that name the sites, recordings and tools."""
        for path, text in {
            TESTS: f'[DEFAULT]\ntype = "pageload"\nplayback = "mitmproxy"\nuse_live_sites = false\n'
                   f'playback_version = "{version}"\nplayback_pageset_manifest = "mitm7-{{subtest}}.manifest"\n'
                   '["wiki"]\ntest_url = "https://wiki.example/a"\n'
                   '["shop"]\nplayback_pageset_manifest = "mitm8-store.manifest"\ntest_url = "https://shop.example/"\n',
            PLAYBACK: "addons = []\n",
        }.items():
            (self.directory / path).parent.mkdir(parents=True, exist_ok=True)
            (self.directory / path).write_text(text)
        for path, name in ((f"{RECORDINGS}/mitm7-wiki.manifest", "wiki.zip"),
                           (f"{RECORDINGS}/mitm8-store.manifest", "store.zip"),
                           (f"{MITM}/manifests/mitmproxy-rel-bin-{version}-linux64.manifest", "mitmproxy.tar.gz")):
            (self.directory / path).parent.mkdir(parents=True, exist_ok=True)
            (self.directory / path).write_text(json.dumps([{
                "filename": name, "size": len(name), "algorithm": "sha512", "digest": name * 2,
                "visibility": visibility}]))
        return self.directory

    def test_pin_reads_each_test_with_its_own_recording_and_tool(self):
        pins = pin(self.checkout(), "abc")
        self.assertEqual(pins["sites"], [
            {"name": "shop", "url": "https://shop.example/", "mitmproxy": "12.2.1", "filename": "store.zip",
             "size": 9, "digest": "store.zipstore.zip"},
            {"name": "wiki", "url": "https://wiki.example/a", "mitmproxy": "12.2.1", "filename": "wiki.zip",
             "size": 8, "digest": "wiki.zipwiki.zip"}])
        self.assertEqual(pins["mitmproxy"], {"12.2.1": {"linux64": {
            "filename": "mitmproxy.tar.gz", "size": 16, "digest": "mitmproxy.tar.gz" * 2}}})
        self.assertEqual(pins["playback"], pinned("alt-serverplayback.py", b"addons = []\n"))
        self.assertEqual(pins["firefox"], "abc")

    def test_pin_refuses_private_files_and_other_replay_options(self):
        with self.assertRaisesRegex(ValueError, "public"):
            pin(self.checkout(visibility="internal"), "abc")
        with self.assertRaisesRegex(ValueError, "5.1.1"):
            pin(self.checkout(version="5.1.1"), "abc")

    def test_pinned_list_names_plain_files_for_every_site_and_tool(self):
        pins = json.loads(LIST.read_text())
        files = [pins["playback"], *pins["sites"], *(file for tools in pins["mitmproxy"].values()
                                                   for file in tools.values())]
        for file in files:
            self.assertEqual(Path(file["filename"]).name, file["filename"])
            self.assertRegex(file["digest"], "^[0-9a-f]{128}$")
            self.assertGreater(file["size"], 0)
        self.assertEqual(len({site["name"] for site in pins["sites"]}), len(pins["sites"]))
        for site in pins["sites"]:
            self.assertTrue(site["url"].startswith("https://"))
            self.assertIn("linux64", pins["mitmproxy"][site["mitmproxy"]])

    def test_fetch_keeps_only_the_pinned_bytes(self):
        body = b"recorded" * 1000
        url, hits = served(self, body)
        path = fetch(url, pinned("site.zip", body), self.directory)
        self.assertEqual(path.read_bytes(), body)
        # A verified copy is not downloaded again.
        fetch(url, pinned("site.zip", body), self.directory)
        self.assertEqual(len(hits), 1)
        for name, wrong in (("changed.zip", b"recorded" * 999 + b"modified"), ("short.zip", body + b"more"),
                            ("long.zip", body[:-1])):
            with self.assertRaisesRegex(ValueError, name):
                fetch(url, pinned(name, wrong), self.directory)
        self.assertEqual([file.name for file in self.directory.iterdir()], ["site.zip"])

    def test_fetch_replaces_a_damaged_copy(self):
        body = b"recorded"
        url, _ = served(self, body)
        (self.directory / "site.zip").write_bytes(b"recordee")
        self.assertEqual(fetch(url, pinned("site.zip", body), self.directory).read_bytes(), body)

    def test_recording_extracts_only_its_flow_file(self):
        archive = self.directory / "site.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("mitm8-site.mp", b"flows")
            bundle.writestr("../outside.json", b"{}")
        out = self.directory / "out"
        out.mkdir()
        self.assertEqual(recording(archive, out).read_bytes(), b"flows")
        self.assertEqual([path.name for path in self.directory.iterdir() if path != archive], ["out"])
        self.assertEqual(len(list(out.iterdir())), 1)
        with zipfile.ZipFile(archive, "a") as bundle:
            bundle.writestr("second.mp", b"flows")
        with self.assertRaisesRegex(ValueError, "2 flow files"):
            recording(archive, out)

    def test_playback_keeps_its_certificates_in_the_run_directory(self):
        command = playback_command("mitmdump", "playback.py", "site.mp", 8080, self.directory)
        settings = [command[index + 1] for index, part in enumerate(command) if part == "--set"]
        self.assertEqual(settings[:len(OPTIONS)], list(OPTIONS))
        self.assertIn(f"confdir={self.directory / 'conf'}", settings)
        # Our addon respells a request before the playback script looks for it.
        self.assertEqual([command[index + 1] for index, part in enumerate(command) if part == "--scripts"],
                         [str(REPLAYED), "playback.py"])
        self.assertEqual(Playback("mitmdump", "playback.py", "site.mp", self.directory).certificate.parents[1],
                         self.directory)

    def test_replay_finds_a_recorded_bar_under_its_escaped_spelling(self):
        flow_type = type("HTTPFlow", (), {})

        def flow(host, path):
            item = flow_type()
            item.request = SimpleNamespace(pretty_host=host, path=path)
            return item

        flows = [flow("cdn.example", "/a|b.css,c|d.css?x=1|2"), flow("cdn.example", "/plain.css"),
                 flow("log.example", "/hit%7Cone"), SimpleNamespace(request=None)]
        options = SimpleNamespace(alt_server_replay=[str(self.directory / "site.mp")], replayed_log="")
        (self.directory / "site.mp").write_bytes(b"")
        fake = {"mitmproxy": SimpleNamespace(), "mitmproxy.ctx": SimpleNamespace(options=options),
                "mitmproxy.http": SimpleNamespace(HTTPFlow=flow_type),
                "mitmproxy.io": SimpleNamespace(FlowReader=lambda file: SimpleNamespace(stream=lambda: flows))}
        for name in ("ctx", "http", "io"):
            setattr(fake["mitmproxy"], name, fake["mitmproxy." + name])
        with patch.dict(sys.modules, fake):
            spec = importlib.util.spec_from_file_location("replayed", REPLAYED)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            [addon] = module.addons
            for host, path, expected in (
                    # Chrome and Servo escape the bars of the path. The query is matched decoded anyway.
                    ("cdn.example", "/a%7Cb.css,c%7Cd.css?x=1%7C2", "/a|b.css,c|d.css?x=1%7C2"),
                    ("cdn.example", "/a|b.css,c|d.css", "/a|b.css,c|d.css"),
                    # Only a path the recording has with a bar is respelled, and only on its host.
                    ("cdn.example", "/other%7Cb.css", "/other%7Cb.css"),
                    ("log.example", "/hit%7Cone", "/hit%7Cone"),
                    ("else.example", "/a%7Cb.css,c%7Cd.css", "/a%7Cb.css,c%7Cd.css")):
                request = flow(host, path)
                addon.request(request)
                self.assertEqual(request.request.path, expected)

    def test_trial_is_a_separate_servo_in_the_same_rounds(self):
        pins = {"firefox": "revision", "playback": {}}
        sites = [{"name": "site", "url": "https://site.example/", "mitmproxy": "11", "digest": "x"}]
        browsers = {"servo": "control", "trial": "experiment", "firefox": "firefox"}
        sample_result = {"status": "ok", "replayed": 1, "missed": 0}
        flags = ["--pref", "enabled=true"]
        with patch.object(servo_pageload, "Playback"), patch.object(servo_pageload, "recording"), \
                patch.object(servo_pageload, "fetch"), patch.object(servo_pageload, "sample", return_value=sample_result) as one, \
                patch("sys.stdout", new_callable=StringIO):
            samples = servo_pageload.run(pins, sites, browsers, {}, {"11": "mitmdump"}, 2, 5, 0,
                                         self.directory, trial_args=flags)
        self.assertEqual([row["browser"] for row in samples], ["servo", "trial", "firefox", "trial", "firefox", "servo"])
        for call in one.call_args_list:
            product, binary = call.args[:2]
            self.assertEqual(product, "firefox" if binary == "firefox" else "servo")
            self.assertEqual(call.args[-1], flags if binary == "experiment" else ())

    def test_firefox_gets_every_preference_of_the_timing_harness(self):
        prefs = firefox_prefs()
        self.assertEqual(len(prefs), servo_pageload.FIREFOX_PREFS.read_text().count("user_pref("))
        self.assertIs(prefs["privacy.reduceTimerPrecision"], False)
        self.assertEqual(prefs["toolkit.startup.max_resumed_crashes"], -1)

    def load_once(self, mode, answered="https://site.example/", report=REPORT):
        playback = Playback("mitmdump", "playback.py", "site.mp", self.directory)
        playback.log.write_text(json.dumps({"url": "https://earlier.example/", "status": 200, "replayed": True}) + "\n")
        driver = self.directory / "driver"
        driver.write_text(DRIVER.format(python=sys.executable, mode=mode, log=str(playback.log), answered=answered,
                                        report=report))
        driver.chmod(0o755)
        return sample("chrome", Path("chrome"), driver, "https://site.example", playback, 5, 0,
                      self.directory / "shot.png")

    def test_sample_reports_times_and_what_the_recording_answered(self):
        result = self.load_once("load")
        wall = result.pop("wall")
        self.assertGreaterEqual(wall, 0)
        self.assertEqual(result, {"status": "ok", "load": 300.3, "fcp": 120.5, "lcp": 250, "response": 20.0,
                                  "elements": 9, "height": 700, "title": "Site", "replayed": 1, "missed": 1})
        self.assertEqual((self.directory / "shot.png").read_bytes(), b"painted")

    def test_sample_counts_without_its_screenshot(self):
        with patch("sys.stderr", StringIO()) as errors:
            self.assertEqual(self.load_once("unpainted")["status"], "ok")
        self.assertIn("No screenshot of https://site.example in chrome: timeout", errors.getvalue())
        self.assertFalse((self.directory / "shot.png").exists())

    def test_sample_names_what_went_wrong(self):
        self.assertEqual(self.load_once("timeout")["status"], "timeout")
        self.assertEqual(self.load_once("crash")["status"], "crash")
        # Times are only comparable at the same viewport.
        self.assertEqual(self.load_once("fixed")["status"], "error: The viewport is [1024, 668]")
        # The page opened a dialog, which nobody answers, instead of finishing its load.
        self.assertEqual(self.load_once("dialog")["status"], "unexpected alert open")
        # The proxy answered some other page, such as a redirect to a login form.
        self.assertEqual(self.load_once("load", answered="https://site.example/login")["status"], "not replayed")
        self.assertEqual(self.load_once("load", report={**REPORT, "load": None})["status"], "no load event")

    def test_medians_count_a_site_only_when_most_samples_load(self):
        result = {"browsers": ["servo", "chrome"], "samples": [
            *samples("fast", "servo", [300, 100, 200], fcp=50), *samples("fast", "chrome", [30, 10, 20], fcp=5),
            *samples("flaky", "servo", [900, None, 700]), *samples("flaky", "chrome", [90, 80, 70]),
            *samples("broken", "servo", [None, None, 500]), *samples("broken", "chrome", [50, 50, 50])]}
        rows = medians(result)
        self.assertEqual(rows["fast"]["servo"], {"samples": 3, "loaded": 3, "load": 200, "fcp": 50, "lcp": None})
        self.assertEqual(rows["flaky"]["servo"]["load"], 800)
        figures = summary(result)
        self.assertEqual({key: figures[key] for key in ("sites", "shared", "loaded")},
                         {"sites": 3, "shared": 2, "loaded": {"servo": 2, "chrome": 3}})
        # The geometric mean of 200 and 800 ms, and of 20 and 80 ms. The broken site counts for neither.
        self.assertAlmostEqual(figures["seconds"]["servo"], 0.4)
        self.assertAlmostEqual(figures["seconds"]["chrome"], 0.04)
        lines = table(result).splitlines()
        self.assertEqual(lines[:7], ["### Load", "", "| Site | Servo | Chrome |", "|---|---:|---:|",
                                     "| fast | 200 | 20 |", "| flaky | 800 (2 of 3) | 80 |",
                                     "| broken | timeout | 50 |"])
        self.assertEqual(lines[7], "| **Geometric mean of 2** | **400** | **40** |")
        # Only one site reports a first contentful paint in both browsers.
        self.assertEqual(lines[lines.index("### First contentful paint") + 4:][:4], [
            "| fast | 50 | 5 |", "| flaky | — | — |", "| broken | timeout | — |",
            "| **Geometric mean of 1** | **50** | **5** |"])
        self.assertNotIn("Geometric mean", "".join(lines[lines.index("### Largest contentful paint"):]))

    def test_summary_without_a_shared_site_has_no_time(self):
        result = {"browsers": ["servo", "chrome"], "samples": [
            *samples("broken", "servo", [None, None, None]), *samples("broken", "chrome", [50, 50, 50])]}
        self.assertEqual(summary(result), {"sites": 1, "shared": 0, "seconds": {},
                                           "loaded": {"servo": 0, "chrome": 1}})

    def test_check_accepts_only_a_complete_run_of_the_pinned_list(self):
        pins = {"firefox": "abc", "sites": [{"name": "one"}, {"name": "two"}]}
        good = {"firefox": "abc", "browsers": list(NAMES), "rounds": 3,
                "servo": {"revision": PINS["servo"], "stage": PINS["patches"][-1]["name"], "optimized": True},
                "samples": [item for site in ("one", "two") for name in NAMES
                            for item in samples(site, name, [1, 2, 3])]}
        check(good, pins)
        self.assertEqual(json.loads(encode(good)), good)
        for change in ({"firefox": "abd"}, {"rounds": 2}, {"samples": good["samples"][1:]},
                       {"samples": good["samples"] + good["samples"][:1]}, {"browsers": ["servo", "chrome"]},
                       {"servo": {**good["servo"], "stage": "servoshell"}},
                       {"servo": {**good["servo"], "optimized": False}},
                       {"servo": {**good["servo"], "revision": "0" * 40}}):
            with self.assertRaises(ValueError, msg=change):
                check({**good, **change}, pins)

    def test_saved_run_matches_its_table_and_fills_the_dashboard(self):
        result = json.loads(SAVED.read_text())
        self.assertEqual(SAVED.read_text(), encode(result))
        self.assertIn(table(result), (SAVED.parent / "README.md").read_text())
        figures = load()
        self.assertEqual(figures["times"].keys(), {"chrome", "firefox"})
        self.assertGreater(figures["seconds"], 0)
        self.assertIn(f"of {len(json.loads(LIST.read_text())['sites'])}.", figures["note"])


if __name__ == "__main__":
    unittest.main()
