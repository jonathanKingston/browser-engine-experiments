from collections import Counter
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_score import DATA, PINS

# A file is named NAME.patch or NAME-REPO.patch after its stage, with an optional leading tag.
FILE = r"patches/(?:([^-/]+)-)?{name}(?:-{repo})?\.patch"


def naming_problems(pins, files):
    """List patch files that do not match the stage order in pins.json.

    A numeric tag must be the stage's four-digit position. Later stages have no
    tag. Another tag, such as linux, is only checked against the stage name.
    """
    problems = [f"Stage name {name} is used {count} times"
                for name, count in Counter(stage["name"] for stage in pins["patches"]).items()
                if count > 1]
    used = Counter()
    for number, stage in enumerate(pins["patches"], 1):
        for repo, path in stage["files"].items():
            used[path] += 1
            match = re.fullmatch(FILE.format(name=re.escape(stage["name"]), repo=re.escape(repo)), path)
            if not match:
                problems.append(f"Stage {number} ({stage['name']}) uses {path}")
            elif match[1] and match[1].isdigit() and match[1] != f"{number:04d}":
                problems.append(f"Stage {number} ({stage['name']}) uses {path}, numbered {match[1]}")
    problems += [f"{path} is used {count} times" for path, count in used.items() if count > 1]
    problems += [f"{path} is missing" for path in sorted(used.keys() - files)]
    problems += [f"{path} is not in pins.json" for path in sorted(files - used.keys())]
    return problems


class ServoPatchTests(unittest.TestCase):
    def test_files_follow_stage_order(self):
        files = {f"patches/{path.name}" for path in (DATA / "patches").iterdir()}
        self.assertEqual(naming_problems(PINS, files), [])

    def test_renumbering_mistakes(self):
        pins = {"patches": [
            {"name": "first", "files": {"servo": "patches/0001-first.patch",
                                        "stylo": "patches/0001-first-stylo.patch"}},
            {"name": "late", "files": {"servo": "patches/0002-late.patch"}},
            # Another branch also appended a stage 2, and its file kept that number.
            {"name": "added", "files": {"servo": "patches/0002-added.patch"}},
            {"name": "added", "files": {"servo": "patches/0001-first.patch"}},
            {"name": "lines", "files": {"html5ever": "patches/linux-lines.patch"}},
            {"name": "landed", "files": {"servo": "patches/landed.patch",
                                         "stylo": "patches/landed-stylo.patch"}},
        ]}
        files = {"patches/0001-first.patch", "patches/0001-first-stylo.patch", "patches/0002-added.patch",
                 "patches/linux-lines.patch", "patches/landed.patch", "patches/landed-stylo.patch",
                 "patches/0003-old.patch"}
        self.assertEqual(naming_problems(pins, files), [
            "Stage name added is used 2 times",
            "Stage 3 (added) uses patches/0002-added.patch, numbered 0002",
            "Stage 4 (added) uses patches/0001-first.patch",
            "patches/0001-first.patch is used 2 times",
            "patches/0002-late.patch is missing",
            "patches/0003-old.patch is not in pins.json",
        ])


if __name__ == "__main__":
    unittest.main()
