from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_index import label, patched_files, patched_paths, test_file, test_urls, url_index
from servo_score import PINS

PATCH = b"""Subject: [PATCH] servo: Example

diff --git a/components/a.rs b/components/a.rs
index 1..2 100644
--- a/components/a.rs
+++ b/components/a.rs
@@ -1 +1 @@
-diff --git a/not/a/header b/not/a/header
+rename to not/a/path
diff --git a/old name.rs b/new name.rs
similarity index 90%
rename from old name.rs
rename to new name.rs
"""


class IndexTests(unittest.TestCase):
    def test_urls_name_their_test_files(self):
        for url, file in {
            "css/a.html?x=1": "css/a.html",
            "dom/a.any.html": "dom/a.any.js",
            "dom/a.https.any.worker.html?b": "dom/a.https.any.js",
            "dom/a.any.sharedworker-module.html": "dom/a.any.js",
            "dom/a.window.html": "dom/a.window.js",
            "dom/a.worker.html": "dom/a.worker.js",
            "web-extensions/a.extension.html": "web-extensions/a.extension.js",
            "third_party/test262/test/a.test262.html": "third_party/test262/test/a.js",
            "third_party/test262/test/a.test262-module.html": "third_party/test262/test/a.js",
            "third_party/test262/test/a.test262.strict.html": "third_party/test262/test/a.js",
            "svg/a.svg": "svg/a.svg",
            "wasm/a.any.js": "wasm/a.any.js",
        }.items():
            self.assertEqual(test_file(url), file)
        self.assertEqual(test_urls(["a.any.html", "a.any.worker.html", "b.html"]),
                         {"a.any.js": ["a.any.html", "a.any.worker.html"], "b.html": ["b.html"]})

    def test_patch_headers_name_both_sides_of_a_rename(self):
        self.assertEqual(patched_paths(PATCH), {"components/a.rs", "old name.rs", "new name.rs"})

    def test_files_list_their_stages_in_order(self):
        pins = {"patches": [
            {"name": "first", "files": {"servo": "one", "stylo": "two"}},
            {"name": "second", "files": {"servo": "one"}},
        ]}
        patches = {"one": b"diff --git a/a.rs b/a.rs\n", "two": b"diff --git a/a.rs b/a.rs\n"}
        self.assertEqual(patched_files(pins, patches.__getitem__),
                         {"servo": {"a.rs": ["first", "second"]}, "stylo": {"a.rs": ["first"]}})

    def test_every_saved_patch_names_a_file(self):
        files = patched_files()
        for stage in PINS["patches"]:
            for repo in stage["files"]:
                self.assertTrue(any(stage["name"] in names for names in files[repo].values()),
                                f"{stage['name']} patches nothing in {repo}")

    def test_newest_measurement_is_last(self):
        index = url_index([
            (["first"], {"a.html": ["FAIL", []], "b.html": ["OK", [["x", "FAIL"]]]},
             {"a.html": ["PASS", []], "b.html": ["OK", [["x", "PASS"]]]}),
            (["second", "third"], {"a.html": ["PASS", []]}, {"a.html": ["PASS", []]}),
        ])
        self.assertEqual(index["a.html"], [(["first"], "FAIL", "PASS", True),
                                           (["second", "third"], "PASS", "PASS", False)])
        # An assertion changed while the URL's status held.
        self.assertEqual(index["b.html"], [(["first"], "OK", "OK", True)])
        self.assertEqual([label(names) for names, *_ in index["a.html"]], ["first", "second..third"])


if __name__ == "__main__":
    unittest.main()
