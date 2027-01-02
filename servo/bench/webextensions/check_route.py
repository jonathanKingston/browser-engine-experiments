"""Compile and run only the pinned, offline host routing experiment."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_worker import HERE, pinned_script


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-echo-fixture", required=True, action="store_true")
    parser.parse_args()
    pinned_script()
    with TemporaryDirectory() as directory:
        binary = Path(directory) / "route"
        subprocess.run(["rustc", "--edition=2024", "--test", "-Dwarnings",
                        HERE / "route.rs", "-o", binary], check=True, timeout=60)
        subprocess.run([binary], check=True, timeout=10)


if __name__ == "__main__":
    main()
