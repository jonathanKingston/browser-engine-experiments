from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_interop
from servo_interop import focus_areas, load, save
from servo_score import reference


def year(**areas):
    return {"focus_areas": {key: {"description": name, "labels": labels, "countsTowardScore": scored}
                            for key, (name, labels, scored) in areas.items()}}


class InteropTests(unittest.TestCase):
    areas = {"valid_years": ["2021", "2022"],
             "2021": year(grid=("Grid", ["g"], True), sticky=("Sticky", ["s"], True)),
             "2022": year(layout=("Layout", ["g", "f"], True), sticky=("Sticky", ["s"], False))}
    metadata = {"/a.html": [{"label": "g"}, {"label": "other"}], "/b.html?x": [{"label": "f"}],
                "/c.html": [{"label": "s"}, {"product": "firefox"}]}

    def saved(self, metadata):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(servo_interop, "SAVED", Path(directory) / "interop.json.xz"):
            save(self.areas, metadata)
            return load()

    def test_a_wider_area_replaces_its_parts_and_only_scored_years_count(self):
        found = focus_areas(self.saved(self.metadata))
        self.assertEqual(sorted(found, key=lambda area: area[0]), [
            ("Layout", [2022], {"a.html", "b.html?x"}), ("Sticky", [2021], {"c.html"})])

    def test_every_label_needs_a_test(self):
        with self.assertRaisesRegex(ValueError, "No tests for s"):
            self.saved({test: links for test, links in self.metadata.items() if test != "/c.html"})

    def test_saved_tests_match_the_pinned_inventory(self):
        tests = set().union(*(tests for _, _, tests in focus_areas(load())))
        self.assertLessEqual(len(tests - reference()[0].keys()), 1)


if __name__ == "__main__":
    unittest.main()
