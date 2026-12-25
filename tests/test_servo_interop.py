from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_dashboard import by_focus_area, focus_areas
from servo_interop import save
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
                patch("servo_dashboard.INTEROP", Path(directory) / "interop.json.xz"):
            save(self.areas, metadata, "abc")
            return focus_areas()

    def test_a_wider_area_replaces_its_parts_and_only_scored_years_count(self):
        found = self.saved(self.metadata)
        self.assertEqual(sorted(found, key=lambda area: area[0]), [
            ("Layout", [2022], {"a.html", "b.html?x"}), ("Sticky", [2021], {"c.html"})])

    def test_every_label_needs_a_test(self):
        with self.assertRaisesRegex(ValueError, "No tests for s"):
            self.saved({test: links for test, links in self.metadata.items() if test != "/c.html"})

    def test_totals_count_a_shared_test_once_and_skip_tests_without_a_result(self):
        areas = [("Old", [2024], {"a", "b", "new"}), ("Wide", [2024, 2025], {"b", "c"})]
        browsers = {"chrome": {"a", "b"}, "firefox": {"c"}, "safari": {"b"}}
        data = by_focus_area(areas, {"a", "b", "c", "d"}, {"b"}, {"a", "b"}, {"a"}, browsers)
        self.assertEqual([(row["name"], row["urls"], row["passed"], row["expected"], row["left"], row["priority_left"])
                          for row in data["areas"] + data["totals"]],
                         [("Wide", 2, 1, 0, 2, 1), ("Old", 2, 2, 1, 1, 1),
                          ("Every year", 3, 2, 1, 2, 1), ("2025", 2, 1, 0, 2, 1), ("2024", 3, 2, 1, 2, 1)])
        self.assertEqual(data["pages"], [["b", [0, 1], ["chrome", "safari"]], ["c", [0], ["firefox"]]])

    def test_saved_tests_match_the_pinned_inventory(self):
        tests = set().union(*(tests for _, _, tests in focus_areas()))
        self.assertLessEqual(len(tests - reference()[0].keys()), 1)


if __name__ == "__main__":
    unittest.main()
