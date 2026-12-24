import copy
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parity import changes
from replay_servo import STYLO, build, local_lock, patch_bytes, prepare
from servo_score import (
    DATA, PINS, PREVIOUS, REBASES, RESULTS, archived_pins, first_rebase_pins, focused_sources,
    focused_stages, full_revision, full_sources, pins_for_revision, previous_pins, rebase_runs,
    source_pins,
)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.rebase = copy.deepcopy(REBASES[0])

    def test_archived_full_and_focused_sources_do_not_follow_current_pin(self):
        old = source_pins(previous_pins())
        middle = source_pins(first_rebase_pins())
        current = source_pins()
        for name in PREVIOUS["full_runs"]:
            self.assertEqual(full_sources()[name], old[name])
            self.assertEqual(full_revision(name), PREVIOUS["servo"])
        for name in self.rebase["full_runs"]:
            self.assertEqual(full_sources()[name], middle[name])
            self.assertNotEqual(middle[name]["servo"], current[name]["servo"])
            self.assertEqual(full_revision(name), self.rebase["from"])
        before, after = focused_sources("base", "selectors")
        self.assertEqual((before, after), (old["base"], old["selectors"]))
        # The same boundary stage was also built on d799 for the next pair.
        boundary = len(PREVIOUS["trees"])
        following = PINS["patches"][boundary]["name"]
        before, after = focused_sources(PREVIOUS["through"], following)
        self.assertEqual((before, after), (middle[PREVIOUS["through"]], middle[following]))
        last = PINS["patches"][-1]
        future = {"files": last["files"], "name": "future", "trees": {**last["trees"], "servo": "f" * 40}}
        with patch.dict(PINS, patches=[*PINS["patches"], future]):
            self.assertEqual(focused_sources(last["name"], "future"),
                             (current[last["name"]], future["trees"]))

    def test_every_archived_or_shared_patch_has_its_original_digest(self):
        pins = archived_pins(self.rebase)
        self.assertEqual(pins_for_revision(self.rebase["from"]), pins)
        self.assertIs(pins_for_revision(PINS["servo"]), PINS)
        files = {file for stage in pins["patches"] for file in stage["files"].values()}
        self.assertEqual(files, pins["patch_sha256"].keys())
        reused = replaced = 0
        for file, digest in pins["patch_sha256"].items():
            path = DATA / file
            if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                self.assertEqual(hashlib.sha256(patch_bytes(pins, file)).hexdigest(), digest, file)
                reused += 1
            else:
                replaced += 1
        self.assertGreater(reused, 0)
        self.assertGreater(replaced, 0)
        self.assertEqual(pins["patch_commit"], "de618cd996f12baf8aa01e7b27c69a56c29dcf01")
        self.assertFalse((DATA / self.rebase["archive"] / "patches").exists())

    def test_snapshot_hash_and_revision_are_both_checked(self):
        archive = self.directory / self.rebase["archive"]
        archive.mkdir(parents=True)
        for file in ("index.json", "pins.json", "previous.json"):
            shutil.copyfile(DATA / self.rebase["archive"] / file, archive / file)
        with patch("servo_score.DATA", self.directory):
            for file, message in (("index.json", "index hash"), ("pins.json", "pins hash"),
                                  ("previous.json", "previous pins hash")):
                path = archive / file
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                with self.assertRaisesRegex(ValueError, message):
                    archived_pins(self.rebase)
                path.write_bytes(original)
            pins = json.loads((archive / "pins.json").read_bytes())
            pins["servo"] = PINS["servo"]
            raw = json.dumps(pins).encode()
            (archive / "pins.json").write_bytes(raw)
            index = json.loads((archive / "index.json").read_bytes())
            index["pins_sha256"] = hashlib.sha256(raw).hexdigest()
            raw = json.dumps(index).encode()
            (archive / "index.json").write_bytes(raw)
            self.rebase["archive_sha256"] = hashlib.sha256(raw).hexdigest()
            with self.assertRaisesRegex(ValueError, "revision"):
                archived_pins(self.rebase)

    def test_previous_replay_uses_the_metadata_paired_with_archived_patch_bytes(self):
        historical = previous_pins()
        original = first_rebase_pins()["previous"]
        self.assertEqual(historical["servo"], original["servo"])
        self.assertEqual({s["name"]: s["trees"]["servo"] for s in historical["patches"]},
                         original["trees"])
        self.assertNotEqual(original["trees"]["svgdocument"], PREVIOUS["trees"]["svgdocument"])

    def test_appended_stage_keeps_its_formatted_d799_measurement_sources(self):
        pins = archived_pins(self.rebase)
        stage = next(item for item in pins["patches"] if item["name"] == "collectionattributes")
        record = stage["recorded_sources"]
        self.assertEqual(record["commit"], "8dd40f24b1082fe4b961bf82f378b9ee531a0e28")
        before, after = focused_sources("argumentobjectroot", stage["name"])
        self.assertEqual((before, after), (record["before"], record["after"]))
        self.assertNotEqual(after, source_pins()[stage["name"]])
        self.assertNotEqual(after["servo"], stage["trees"]["servo"])
        self.assertEqual(self.rebase["comparison"], "argumentobjectroot")
        with patch("servo_score.archived_pins", return_value=pins):
            for key, value in (("sha256", "0" * 64), ("stages", ["base", stage["name"]])):
                with self.subTest(key=key), patch.dict(record, {key: value}):
                    with self.assertRaisesRegex(ValueError, "focused source record"):
                        focused_sources("argumentobjectroot", stage["name"])

    def test_second_rebase_formatting_maps_only_the_measured_new_source(self):
        records = self.rebase["formatted_sources"]
        entry = records[self.rebase["comparison"]]
        self.assertEqual(entry["sha256"], self.rebase["report_sha256"])
        self.assertTrue(entry["trees"])
        for repo in entry["trees"]:
            for key, message in (("formatted", "formatted"), ("recorded", "Wrong sources")):
                original = entry["trees"][repo][key]
                entry["trees"][repo][key] = "0" * 40
                with self.subTest(repo=repo, key=key), self.assertRaisesRegex(ValueError, message):
                    list(rebase_runs(rebase=self.rebase))
                entry["trees"][repo][key] = original

    def test_replay_rejects_changed_patch_before_creating_checkouts(self):
        pins = previous_pins()
        first = pins["patches"][0]
        for file in first["files"].values():
            original = (DATA / file).read_bytes()
            with patch.dict(pins["patch_sha256"], {file: "0" * 64}), \
                    patch("replay_servo.subprocess.check_output", side_effect=[b"", original]):
                with self.assertRaisesRegex(ValueError, "archived patch hash"):
                    prepare(self.directory / "out", through=first["name"], pins=pins)
                self.assertFalse((self.directory / "out").exists())

    def test_history_resolution_is_explicit_and_digest_checked(self):
        pins = previous_pins()
        file = next(iter(pins["patches"][0]["files"].values()))
        original = b"historical patch fixture\n"
        pins["patch_sha256"][file] = hashlib.sha256(original).hexdigest()
        target = self.directory / file
        target.parent.mkdir(parents=True)
        target.write_bytes(original + b" ")
        missing = subprocess.CalledProcessError(128, ["git", "cat-file"])
        with patch("replay_servo.DATA", self.directory):
            with patch("replay_servo.subprocess.check_output", side_effect=[b"", original]) as read:
                self.assertEqual(patch_bytes(pins, file), original)
                self.assertEqual(read.call_args.args[0],
                                 ["git", "show", f"{pins['patch_commit']}:servo/{file}"])
            with patch("replay_servo.subprocess.check_output", side_effect=missing), \
                    patch("replay_servo.subprocess.run") as fetch:
                with self.assertRaisesRegex(ValueError, "git fetch .*--fetch-history"):
                    patch_bytes(pins, file)
                fetch.assert_not_called()
            with patch("replay_servo.subprocess.check_output", side_effect=[missing, original]), \
                    patch("replay_servo.subprocess.run") as fetch:
                self.assertEqual(patch_bytes(pins, file, fetch_history=True), original)
                self.assertEqual(fetch.call_args.args[0][-1], pins["patch_commit"])
                self.assertTrue(fetch.call_args.kwargs["check"])
            with patch.dict(pins["patch_commits"], {file: "1" * 40}), \
                    patch("replay_servo.subprocess.check_output", side_effect=[b"", original]) as read:
                self.assertEqual(patch_bytes(pins, file), original)
                self.assertEqual(read.call_args.args[0], ["git", "show", f"{'1' * 40}:servo/{file}"])

    def test_historical_focused_hashes_cannot_be_reassigned(self):
        stage = PINS["patches"][160]
        with patch.dict(stage, focused_sha256="0" * 64):
            with self.assertRaisesRegex(ValueError, "focused provenance"):
                focused_stages()

    def test_second_rebase_separates_upstream_local_and_patched_changes(self):
        runs = dict(rebase_runs(rebase=self.rebase))
        for name, pages, expected in (("upstream104", 104, (2, 33)), ("parser132", 132, (1, 31))):
            base, patched, upstream, rebased = runs[name]
            self.assertEqual(len(base), pages)
            for result in (patched, upstream, rebased):
                self.assertEqual(base.keys(), result.keys())
            upstream_delta = list(changes(base, upstream))
            self.assertEqual(upstream_delta, list(changes(patched, rebased)))
            self.assertEqual(list(changes(base, patched)), list(changes(upstream, rebased)))
            self.assertEqual(tuple(sum(bool(occurrence) == sub and right == "PASS"
                                       for _, _, occurrence, _, right in upstream_delta)
                                   for sub in (False, True)), expected)
            self.assertFalse(any(left == "PASS" for *_, left, _ in upstream_delta))
        for before, after in (runs["upstream104"][:2], runs["upstream104"][2:]):
            delta = list(changes(before, after))
            lost = [row for row in delta if row[2] and row[3] == "PASS"]
            self.assertEqual(len(lost), 9)
            for url, name, occurrence, _, right in lost:
                self.assertEqual(right, "")
                self.assertIn((url, name.replace(":18000", ":38000"), occurrence, "", "PASS"), delta)
        self.assertEqual(set(dict(rebase_runs())),
                         {"upstreamfocus", "pincontrol", "rtcconfig", "glfocus"})

    def test_rebase_report_cannot_claim_a_different_source(self):
        raw = gzip.decompress((RESULTS / self.rebase["report"]).read_bytes())
        path = self.directory / "rebase.json.gz"
        path.write_bytes(gzip.compress(raw + b" "))
        with self.assertRaisesRegex(ValueError, "report hash"):
            list(rebase_runs(path, self.rebase))
        report = json.loads(raw)
        report["sources"][0]["servo"] = PINS["servo"]
        raw = json.dumps(report).encode()
        path.write_bytes(gzip.compress(raw))
        self.rebase["report_sha256"] = hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(ValueError, "Wrong sources"):
            list(rebase_runs(path, self.rebase))

    def test_archive_can_extend_past_fixed_comparison(self):
        # Retaining a later source checkpoint does not move the four-build cutoff.
        early = PINS["patches"][0]["name"]
        self.rebase["comparison"] = early
        pins = archived_pins(self.rebase)
        self.assertNotEqual(pins["patches"][-1]["name"], early)
        first_new = pins_for_revision(self.rebase["to"])
        report = json.loads(gzip.decompress((RESULTS / self.rebase["report"]).read_bytes()))
        report["sources"] = [source_pins(p)[stage] for p in (pins, first_new) for stage in ("base", early)]
        raw = json.dumps(report).encode()
        path = self.directory / "earlier.json.gz"
        path.write_bytes(gzip.compress(raw))
        self.rebase["report_sha256"] = hashlib.sha256(raw).hexdigest()
        self.assertEqual(len(dict(rebase_runs(path, self.rebase))), 2)

    def test_build_and_lock_use_the_selected_pins(self):
        pins = {**PINS, "stylo": "1" * 40, "patches": [{"name": "archived", "trees": {}}]}
        source = f'source = "git+https://github.com/servo/stylo?rev={pins["stylo"]}#{pins["stylo"]}"\n'
        raw = (source * len(STYLO)).encode()
        self.assertEqual(local_lock(raw, pins=pins), b"")
        engine = self.directory / "servo"
        engine.mkdir()
        lock = engine / "Cargo.lock"
        lock.write_bytes(raw)

        def stop_build(*args, **kwargs):
            self.assertEqual(lock.read_bytes(), b"")
            raise RuntimeError("stop before compilation")

        with patch("replay_servo.subprocess.run", side_effect=stop_build):
            with self.assertRaisesRegex(RuntimeError, "before compilation"):
                build(self.directory, "archived", 1, pins)
        self.assertEqual(lock.read_bytes(), raw)
