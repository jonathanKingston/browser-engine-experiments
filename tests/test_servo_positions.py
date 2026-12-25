import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_baseline
from servo_positions import LINKS, VENDORS, address, join, linked, load, proposals, sort_pages, stance
from servo_score import reference


def request(position, *links, issue=1, peer=None):
    return {"issue": issue, "title": "", "position": position, "peer": peer, "links": list(links)}


def asked(position, url=None, peer=None, feature=None):
    return {"title": "", "position": position, "url": url, "feature": feature, "caniuse": None, "peer": peer}


class PositionTests(unittest.TestCase):
    def test_addresses_of_one_specification_match(self):
        self.assertEqual(address("https://www.w3.org/TR/css-grid-2/"), address("https://drafts.csswg.org/css-grid/"))
        self.assertEqual(address("https://a.example/spec/#part"), "a.example/spec#part")
        self.assertEqual(address("https://a.example/spec/#part", False), "a.example/spec")
        self.assertEqual(address(None), "")

    def test_links_come_from_addresses_peers_and_hand(self):
        features = {"grid": {"kind": "feature", "spec": "https://a.example/grid"}}
        directories = {"a.example/usb": {"usb/"}}
        found = {"mozilla": {1: asked("positive", "https://a.example/grid", peer=5), 2: asked("negative", "https://a.example/usb#x"),
                             3: asked(None, "https://a.example/usb"), 4: asked("positive", "https://a.example/usb")},
                 "webkit": {5: asked("support"), 6: asked("oppose", "https://a.example/usb"), 7: asked(None)}}
        manual = [{"name": "Small", "mozilla": [4], "webkit": [], "links": []},
                  {"name": "Part", "mozilla": [], "webkit": [7], "links": ["usb/part/"]}]
        links = join(found, features, directories, manual)
        self.assertEqual(links["mozilla", 1], {"f:grid"})
        self.assertEqual(links["webkit", 5], {"f:grid"})
        # Part of a specification doesn't stand for its whole directory.
        self.assertEqual(links["mozilla", 2], set())
        # An unanswered request counts only when linked by hand.
        self.assertEqual((links["mozilla", 3], links["webkit", 7]), (set(), {"usb/part/"}))
        self.assertEqual((links["mozilla", 4], links["webkit", 6]), (set(), {"usb/"}))

    def test_the_closest_path_decides_and_opposition_wins_a_tie(self):
        rows = [request("negative", "element/"), request("positive", "element/map/"), request(None, "element/new/"),
                request("neutral", "f:one"), request("positive", "tie/"), request("negative", "tie/")]
        inventory = {"element/a", "element/map/b", "element/new/c", "one", "tie/d", "other"}
        found = linked(rows, {"one": {"tests": ["one"]}}, inventory)
        self.assertEqual({test: stance(held) for test, held in found.items()},
                         {"element/a": "opposes", "element/map/b": "supports", "element/new/c": None,
                          "one": "undecided", "tie/d": "opposes"})

    def test_failing_pages_fall_in_one_group(self):
        features = {"old": {"tests": ["a", "b", "c"], "supported": ["firefox"]}}
        rows = [request("negative", "b"), request("positive", "e")]
        groups, held = sort_pages(rows, features, {"a", "b", "c", "d", "e"}, {"c"}, "firefox")
        self.assertEqual(groups, {"shipped": {"a"}, "supports": {"e"}, "unstated": {"d"}, "undecided": set(), "opposes": {"b"}})
        self.assertEqual(held["opposes"], {"b"})

    def test_requests_that_name_each_other_are_one_proposal(self):
        data = {"mozilla": [request("positive", "a/", issue=1), request("negative", "b/", issue=2)],
                "webkit": [request("support", "a/", issue=1, peer=1), request("oppose", "b/", issue=3)]}
        found = proposals(data, [{"name": "B", "mozilla": [2], "webkit": [3], "links": ["b/"]}])
        self.assertEqual([(name, [len(sides[vendor]) for vendor in VENDORS]) for name, sides in found], [("", [1, 1]), ("B", [1, 1])])

    def test_hand_links_have_pages_and_known_requests(self):
        data, inventory = load(), reference()[0]
        features = servo_baseline.load()["features"]
        numbers = {vendor: {row["issue"]: row for row in data[vendor]} for vendor in VENDORS}
        seen = set()
        for entry in json.loads(LINKS.read_text()):
            for link in entry["links"]:
                self.assertTrue(features[link[2:]]["tests"] if link.startswith("f:") else
                                any(test.startswith(link) for test in inventory), link)
            for vendor in VENDORS:
                for number in entry[vendor]:
                    self.assertNotIn((vendor, number), seen)
                    seen.add((vendor, number))
                    # The saved copy is stale when it differs from the hand-made links.
                    self.assertEqual(numbers[vendor][number]["links"], sorted(entry["links"]), (vendor, number))


if __name__ == "__main__":
    unittest.main()
