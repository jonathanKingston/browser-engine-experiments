import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_footprint
from servo_footprint import (
    PAGES, SAVED, check, encode, figures, memory, processes, run, runs_needed, sizes, table, write_pages,
)
from servo_score import PINS

# Stands in for a browser: it reports what the pages would, from a child process that has
# left its group and session, as Chrome's crash handlers do.
BROWSER = """#!{python}
import json, os, sys, time, urllib.parse, urllib.request
url = sys.argv[-1]
if "--version" in sys.argv:
    print("Stand-in 1")
    sys.exit()
if {mode!r} == "crash":
    sys.exit(3)
if os.fork() == 0:
    os.setsid()
    time.sleep(60)
urllib.request.urlopen(url).read()
query = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
start = "/start.html" in url
report = {{"run": query["__run"][0], "origin": time.time() * 1000, "frame": 20, "paint": 10}}
target = urllib.parse.urljoin(url, "/__start" if start else "/__load")
urllib.request.urlopen(urllib.request.Request(target, json.dumps(report).encode())).read()
time.sleep(60)
"""


def result(**changes):
    """A run that can be saved, with one memory sample and one start of each browser."""
    names = ["servo", "base", "chrome"]
    samples = [{"page": page, "browser": name, "round": 0, "status": "ok", "peak_mb": 100.0,
                "peak_private_mb": 50.0, "settled_mb": 90.0} for page in PAGES for name in names]
    samples += [{"page": "start", "browser": name, "round": 0, "status": "ok", "navigation_ms": 100.0,
                 "paint_ms": 150.0, "frame_ms": 160.0} for name in names]
    size = {"name": "browser", "binary": 3000000, "stripped": 2000000, "beside": 1000000, "gzip": 1500000, "files": 2}
    return {"browsers": names, "rounds": 1, "starts": 1,
            "servo": {"revision": PINS["servo"], "stage": PINS["patches"][-1]["name"], "optimized": True},
            "sizes": dict.fromkeys(names, size), "samples": samples, **changes}


class FootprintTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def fake(self, pid, parent, group, session, environ=b"", rollup=None):
        directory = self.directory / str(pid)
        directory.mkdir()
        (directory / "stat").write_text(f"{pid} (a) b) S {parent} {group} {session} 0")
        (directory / "environ").write_bytes(environ)
        if rollup:
            (directory / "smaps_rollup").write_text(
                "0-1 ---p 0 00:00 0 [rollup]\n" + "".join(f"{key}: {value} kB\n" for key, value in rollup.items()))

    def test_processes_of_a_browser(self):
        self.fake(10, 1, 10, 10)
        self.fake(11, 10, 11, 11)  # A child in a session of its own, and its child.
        self.fake(12, 11, 11, 11)
        self.fake(13, 1, 10, 10)  # Its parent has gone.
        self.fake(14, 1, 14, 14, b"A=1\0RUN=one\0")
        self.fake(15, 1, 15, 15, b"RUN=two\0")
        self.assertEqual(processes(10, proc=self.directory), {10, 11, 12, 13})
        self.assertEqual(processes(10, b"RUN=one", self.directory), {10, 11, 12, 13, 14})

    def test_memory_adds_shares_and_leaves_out_files(self):
        self.fake(10, 1, 10, 10, rollup={"Rss": 5000, "Pss": 1000, "Pss_File": 400})
        self.fake(11, 10, 10, 10, rollup={"Rss": 5000, "Pss": 500, "Pss_File": 100})
        total, private = memory([10, 11, 12], self.directory)  # 12 has ended.
        self.assertAlmostEqual(total, 1.536)
        self.assertAlmostEqual(private, 1.024)

    def test_pages_are_the_same_every_time(self):
        digests = []
        for name in ("one", "two"):
            (self.directory / name).mkdir()
            digests.append(write_pages(self.directory / name, pictures=1))
        self.assertEqual(*digests)
        self.assertTrue((self.directory / "one/0.png").read_bytes().startswith(b"\x89PNG"))
        for page in ("start", *PAGES):
            self.assertIn("<title>", (self.directory / f"one/{page}.html").read_text())

    def browser(self, mode="ok"):
        path = self.directory / f"{mode}-browser"
        path.write_text(BROWSER.format(python=sys.executable, mode=mode))
        path.chmod(0o755)
        return path

    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "no memory sampler")
    def test_run_measures_and_stops_a_browser(self):
        with patch.dict(servo_footprint.perfrun.BROWSERS, servo=self.browser(), base=self.browser("crash")), \
                patch.object(servo_footprint, "SETTLE", 0.1), patch.object(servo_footprint, "PAGES", ("blank",)), \
                patch("builtins.print"):
            _, samples = run(["servo", "base"], 1, 1, 20)
        rows = {(item["page"], item["browser"]): item for item in samples}
        self.assertEqual(rows["blank", "base"]["status"], "exit 3")
        self.assertEqual(rows["start", "base"]["status"], "exit 3")
        blank, start = rows["blank", "servo"], rows["start", "servo"]
        self.assertEqual((blank["status"], start["status"]), ("ok", "ok"))
        peak = "peak_footprint_mb" if sys.platform == "darwin" else "peak_mb"
        self.assertGreater(blank[peak], 1)
        self.assertEqual(blank["processes"], 2)
        self.assertAlmostEqual(start["paint_ms"] - start["navigation_ms"], 10, delta=0.2)
        self.assertGreater(start["navigation_ms"], 0)
        left = [path for path in Path("/proc").glob("[0-9]*/cmdline")
                if str(self.directory).encode() in self.read(path)]
        self.assertEqual(left, [])

    def test_darwin_footprint_and_trials_stay_out_of_linux_figures(self):
        mac = result()
        mac["samples"][0] = {"page": "blank", "browser": "servo", "round": 0, "status": "ok",
                             "peak_footprint_mb": 85.0, "settled_footprint_mb": 75.0}
        self.assertEqual(figures(mac)["blank", "peak_footprint_mb"]["servo"]["median"], 85)
        self.assertNotIn("servo", figures(mac)["blank", "peak_mb"])
        with self.assertRaisesRegex(ValueError, "Linux PSS"):
            check(mac)
        for sample in (result(prefs={"servo": {"feature": "true"}}), result(servo_args=["-y"]),
                       result(browsers=["base", "servo", "chrome", "trial"])):
            with self.assertRaisesRegex(ValueError, "experimental"):
                check(sample)

    def test_only_the_named_servo_gets_the_preference(self):
        with patch.object(servo_footprint.perfrun, "serve"), patch.object(servo_footprint, "write_pages"), \
                patch.object(servo_footprint, "PAGES", ()), patch("builtins.print"), \
                patch.object(servo_footprint, "sample", return_value={"status": "ok"}) as sample:
            run(["servo", "trial", "chrome"], 1, 1, 5, ["-y"], {"trial": {"feature": "true"}})
        self.assertEqual([call.args[-1] for call in sample.call_args_list[-3:]],
                         [["-y"], ["-y", "--pref", "feature=true"], []])

    @staticmethod
    def read(path):
        try:
            return path.read_bytes()
        except OSError:
            return b""

    @unittest.skipUnless(sys.platform.startswith("linux"), "strips an ELF binary")
    def test_sizes_of_a_package(self):
        package = self.directory / "package"
        (package / "resources").mkdir(parents=True)
        (package / "browser").write_bytes(Path(os.path.realpath("/bin/sh")).read_bytes())
        (package / "resources/icon").write_bytes(b"a" * 100)
        (package / "link").symlink_to("browser")
        archive = self.directory / "package.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            bundle.add(package, "servo")
        for source in (package, archive):
            size = sizes(source)
            self.assertEqual((size["name"], size["beside"], size["files"]), ("browser", 100, 2))
            self.assertEqual(size["binary"], (package / "browser").stat().st_size)
            self.assertTrue(0 < size["gzip"] < size["binary"])

    def test_runs_needed(self):
        self.assertEqual(runs_needed([100.0] * 10), 1)
        self.assertGreater(runs_needed([90.0, 100.0, 100.0, 100.0, 110.0] * 4), 1)
        self.assertIsNone(runs_needed([50.0, 100.0, 200.0]))

    def test_figures_and_table(self):
        run = result()
        cell = figures(run)["blank", "peak_mb"]["servo"]
        self.assertEqual((cell["median"], cell["spread"], cell["runs"], cell["samples"]), (100.0, 0, 1, 1))
        shown = table(run)
        self.assertIn("| start paint_ms | 150 (150–150, 1) |", shown)
        self.assertIn("| binary | 3.0 | 3.0 | 3.0 |", shown)
        self.assertIn("0 of 15 samples failed", shown)

    def test_check(self):
        check(result())
        for changes in ({"servo": {**result()["servo"], "optimized": False}},
                        {"servo": {**result()["servo"], "stage": "base"}},
                        {"servo": {**result()["servo"], "revision": "0" * 40}},
                        {"browsers": ["servo", "base"]}, {"sizes": {}}, {"rounds": 2},
                        {"samples": [{**item, "status": "timeout"} for item in result()["samples"]]}):
            with self.assertRaises(ValueError):
                check(result(**changes))

    def test_encoding_keeps_everything(self):
        self.assertEqual(json.loads(encode(result())), result())

    @unittest.skipUnless(SAVED.exists(), "no saved run")
    def test_saved_run_matches_its_page(self):
        saved = json.loads(SAVED.read_text())
        self.assertIn(saved["servo"]["stage"], [stage["name"] for stage in PINS["patches"]])
        for line in table(saved).splitlines():
            if line.startswith("|"):
                self.assertIn(line, (SAVED.parent / "README.md").read_text())


if __name__ == "__main__":
    unittest.main()
