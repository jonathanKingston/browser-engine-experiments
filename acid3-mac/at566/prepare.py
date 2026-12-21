"""Recreate the isolated private stage 566 Acid3 tracker without changing a working tree."""

import argparse
from hashlib import sha256
import io
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
from tempfile import TemporaryDirectory

BASE = "5117cd18ad1fe052ab57a850bff822fd4b43720e"
MANIFEST = "f99fa2dd715f0f11ec50dbd49939c4c1fd443f3b7ea680cb1b91d1a315b2bffb"
HERE = Path(__file__).resolve().parent


def assemble(repo, destination):
    if destination.exists():
        raise ValueError("Use a new tracker directory")
    manifest = (HERE / "SHA256SUMS").read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST:
        raise ValueError("Different validation manifest")
    expected = {}
    for line in manifest.decode().splitlines():
        digest, name = line.split("  ", 1)
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or name != str(path) or name in expected:
            raise ValueError(f"Unexpected validation path {name}")
        expected[name] = digest
    data = subprocess.check_output([
        "git", "-C", repo, "archive", "--format=tar", BASE, "--", "scripts", "servo/patches",
        "servo/results/browsers.json", "servo/previous.json", "blitz/results/parity/browsers.json",
        "blitz/pins.json",
    ])
    with TemporaryDirectory(dir=destination.parent) as tmp:
        root = Path(tmp) / "tracker"
        root.mkdir()
        with tarfile.open(fileobj=io.BytesIO(data)) as source:
            for name, digest in expected.items():
                local = HERE / name
                if local.is_file():
                    content = local.read_bytes()
                else:
                    member = source.getmember(name)
                    if not member.isfile():
                        raise ValueError(f"Unexpected file type for {name}")
                    content = source.extractfile(member).read()
                if sha256(content).hexdigest() != digest:
                    raise ValueError(f"Different validation input for {name}")
                target = root / name
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(content)
        (root / "SHA256SUMS").write_bytes(manifest)
        root.rename(destination)
    print(f"Verified {len(expected)} inputs for {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="Private experiment clone with #75")
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    try:
        assemble(args.repo.resolve(), args.out.resolve())
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as error:
        parser.exit(1, f"Could not assemble the private tracker. {error}\n")


if __name__ == "__main__":
    main()
