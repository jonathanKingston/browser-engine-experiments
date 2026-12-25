from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_safari import compare


def page(boxes, text="text", height=100):
    return {"status": "load", "ms": 5, "page": {
        "boxes": {name: {"box": box, "plain": False} for name, box in boxes.items()}, "text": text,
        "size": [1280, height], "errors": None, "images": [["a.png", True, 4], ["b.png", True, 0]]}}


class SafariTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.shots = Path(folder.name, "servo.png"), Path(folder.name, "safari.png")

    def test_compare_counts_boxes_text_and_pictures(self):
        row = compare(page({"/div1": [0, 0, 10, 10], "/div2": [0, 10, 10, 10]}, height=120),
                      page({"/div1": [0, 0, 10, 10], "/div2": [0, 90, 10, 10]}, "longer text"), self.shots)
        self.assertEqual((row["boxes"], row["shared"]), (0.5, 1))
        self.assertEqual((row["text"], row["height"]), ([4, 11], [120, 100]))
        self.assertEqual((row["errors"], row["images"]), ([0, 0], [1, 1]))
        self.assertNotIn("pixels", row)

    def test_compare_keeps_the_status_of_a_page_that_was_not_measured(self):
        self.assertEqual(compare({"status": "crash"}, page({}), self.shots), {"status": "crash", "ms": None})

    def test_compare_keeps_what_an_action_returned(self):
        mine, theirs = page({}), page({})
        self.assertNotIn("act", compare(mine, theirs, self.shots))
        mine["act"], theirs["act"] = {"typed": ""}, {"typed": "news"}
        self.assertEqual(compare(mine, theirs, self.shots)["act"], [{"typed": ""}, {"typed": "news"}])


if __name__ == "__main__":
    unittest.main()
