"""Run the service worker result callback with a local task queue and no browser.

Use a reviewed Servo checkout replayed through clientresults or later. Run both
commands on the same replay to check the regression and then the pending fix.

    python3 servo/bench/client-results.py .runs/servo/servo
    python3 servo/bench/client-results.py .runs/servo/servo --patch servo/pending/lateclientresults/servo.patch

Only the late-result test should fail before the fix. The checkout is left alone.
"""

import argparse
from pathlib import Path
import subprocess
import tempfile

CONTAINER = Path("components/script/dom/serviceworker/serviceworkercontainer.rs")


def methods(source):
    """Keep Servo's ClientResults and the complete methods that own its lifecycle."""
    start = source.index("struct ClientResults {")
    end = source.index("\n}", source.index("impl ClientResults {", start)) + 2
    yield source[start:end]
    yield "impl ServiceWorkerContainer {"
    for name in ("client_id", "set_up_client", "move_client_to_document", "discard_client_results", "create_client"):
        start = source.rindex("\n", 0, source.index(f"fn {name}(")) + 1
        end = source.index("\n    }", start) + len("\n    }")
        yield source[start:end]
    yield "}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("servo", type=Path, help="replayed Servo source directory")
    parser.add_argument("--patch", type=Path, help="apply this patch to a temporary copy of the container source")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / CONTAINER
        path.parent.mkdir(parents=True)
        original = (args.servo / CONTAINER).read_bytes()
        path.write_bytes(original)
        if args.patch:
            subprocess.run(["git", "apply", "--whitespace=error-all", f"--include={CONTAINER}", args.patch.resolve()],
                           cwd=tmp, check=True)
            if path.read_bytes() == original:
                raise SystemExit(f"{args.patch} did not change {CONTAINER}")
        fixture = Path(__file__).with_suffix(".rs").read_text()
        program = "\n".join([fixture, *methods(path.read_text())])
        tests = Path(tmp) / "tests"
        subprocess.run(["rustc", "--edition=2024", "--test", "-", "-o", tests],
                       input=program, text=True, check=True)
        raise SystemExit(subprocess.run([tests, "--test-threads=1"], timeout=10).returncode)


if __name__ == "__main__":
    main()
