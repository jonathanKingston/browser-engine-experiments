from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_site_compare


class SiteTests(unittest.TestCase):
    def test_a_taller_box_counts_once(self):
        left = {name: [0, y, 100, 20] for name, y in zip("abcd", (0, 20, 40, 60))}
        right = {"a": [0, 0, 100, 20], "b": [0, 20, 100, 50], "c": [0, 70, 100, 20],
                 "d": [0, 90, 100, 20]}
        # b has another height, and c starts further below b. d agrees again.
        self.assertEqual(servo_site_compare.layout(left, right), (0.5, 1.0))

    def test_shared_elements(self):
        box = [0, 0, 10, 10]
        self.assertEqual(servo_site_compare.layout({"a": box}, {"b": box}), (0.0, 0.0))
        self.assertEqual(servo_site_compare.layout({"a": box, "b": box}, {"a": box}), (1.0, 0.5))

    def test_outcomes(self):
        page = {"load": None, "page": {"boxes": {"a": []}}, "alive": True, "responds": True}
        for change, expected in (({}, "loaded"), ({"alive": False}, "crash"),
                                 ({"responds": {"failed": "timed out"}}, "hang"),
                                 ({"load": {"failed": "timeout: load"}}, "timeout"),
                                 ({"load": {"failed": "unknown error"}}, "error"),
                                 ({"page": {"boxes": {}}}, "blank")):
            self.assertEqual(servo_site_compare.outcome({**page, **change}), expected)

    def test_saved_list(self):
        self.assertTrue(50 <= len(servo_site_compare.pages(servo_site_compare.SITES / "sites.txt")) <= 100)

    def test_rejects_repeated_and_insecure_pages(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "list"
            for text in ("a https://x.test/\nb https://x.test/\n", "a http://x.test/\n"):
                path.write_text(text)
                with self.assertRaises(ValueError):
                    servo_site_compare.pages(path)


if __name__ == "__main__":
    unittest.main()
