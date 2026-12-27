"""Apply the whole series in seconds: fast_replay.py OUT

replay_servo.py applies one stage at a time and rescans the checkout for each. This applies all
patches of a source with one command, and compares the last trees with pins.json. It skips the
trees in between. Start replay_servo.py --out OUT once and stop it when its checkouts exist.

A source with changes is reset, so only use an output directory of your own.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from replay_servo import git
from servo_score import DATA, PINS


def replay(out, source, patches):
    checkout = out / source
    if not (checkout / ".git").exists():
        return f"{source}: no checkout yet"
    want = PINS["patches"][-1]["trees"][source]
    if git(checkout, "write-tree") != want:
        subprocess.run(["git", "reset", "-q", "--hard"], cwd=checkout, check=True)
        subprocess.run(["git", "clean", "-fdq"], cwd=checkout, check=True)
        subprocess.run(["git", "apply", "--index", "--whitespace=nowarn", *patches], cwd=checkout, check=True)
    return f"{source}: {'ok' if git(checkout, 'write-tree') == want else 'WRONG TREE'}"


def main():
    out = Path(sys.argv[1]).resolve()
    patches = {}
    for stage in PINS["patches"]:
        for source, name in stage["files"].items():
            patches.setdefault(source, []).append(str((DATA / name).resolve()))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda item: replay(out, *item), patches.items()))
    print("\n".join(results))
    return any(not line.endswith(": ok") for line in results)


if __name__ == "__main__":
    sys.exit(main())
