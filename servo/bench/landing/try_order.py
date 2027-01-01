"""Find an order in which the pending entries apply to the end of the series: try_order.py OUT

OUT is a replay_servo.py directory that holds the last stage. Prints the batches that fit, in
order, then the ones that don't with the files in the way. Nothing in the repository changes.
"""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import land_servo as land
from servo_score import PINS


def main():
    out = Path(sys.argv[1]).resolve()
    landed = [stage["name"] for stage in PINS["patches"]]
    entries = land.ordered([land.load(path.name) for path in (land.DATA / land.PENDING).iterdir()], landed)
    batch = {entry["name"]: entry.get("batch", entry["name"]) for entry in entries}
    groups = {}
    for entry in entries:
        groups.setdefault(batch[entry["name"]], []).append(entry)
    trees = PINS["patches"][-1]["trees"]
    pins, order, failed = dict(PINS), [], {}
    with tempfile.TemporaryDirectory() as scratch:
        progress = True
        while progress:
            progress = False
            for name, group in groups.items():
                if name in order:
                    continue
                needs = {batch[key] for entry in group for key in (entry["after"], entry.get("lands_after"))
                         if key in batch and batch[key] != name} - set(order)
                if needs:
                    failed[name] = "waits for " + ", ".join(sorted(needs))
                    continue
                after = trees
                try:
                    for entry in group:
                        after = land.apply(out, entry, land.add_sources(out, entry, after, pins, None), Path(scratch))
                except ValueError as error:
                    failed[name] = " ".join(line for line in str(error).split("\n") if "patch failed" in line) or str(error)
                    continue
                trees, progress = after, True
                order.append(name)
                failed.pop(name, None)
    for name in order:
        print("ok", name, len(groups[name]))
    for name, reason in failed.items():
        print("no", name, len(groups[name]), reason[:300])
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
