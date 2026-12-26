"""Validate the counter byte cap on the active series immediately after panics.

Use a disposable replay through panics with the recorded Stylo and Taffy trees.
The historical optional-followup runner supplies the same paired test workflow.
"""
import argparse
import json
from pathlib import Path

import counter_bytes as paired

paired.TREES = {
    "blitz": "a64656b7069d7145af8f53fd4f54a2bb93d12b78",
    "stylo": "fd81a01dc3cfe989119789628e4f1dfa24c39cbe",
    "taffy": "d3dfe786c4bfdc987f84bfff21893d998a435b2b",
}
paired.PATCH = paired.ROOT / "blitz/patches/counterbytes/0001-representation-bytes.patch"
paired.__doc__ = __doc__

def verify_crate_bases(workspace):
    # These dependency trees store patch overlays, not complete crate sources.
    # Verify the remaining locked crate files as well as the overlay Git trees.
    evidence = paired.ROOT / "blitz/results/parity/counterbytes/dependency-files.json"
    for crate, files in json.loads(evidence.read_text()).items():
        source = workspace / crate
        marker = "style/.cargo-ok" if crate == "stylo" else ".cargo-ok"
        actual = {
            str(path.relative_to(source))
            for path in source.rglob("*")
            if path.is_file() and ".git" not in path.relative_to(source).parts
            and str(path.relative_to(source)) != marker
        }
        if actual != files.keys():
            raise ValueError(f"Active dependency inventory differs: {source}")
        for relative, expected in files.items():
            path = workspace / crate / relative
            if paired.sha(path) != expected:
                raise ValueError(f"Active dependency source differs: {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--workspace", type=Path)
    args, _ = parser.parse_known_args()
    if args.workspace:
        verify_crate_bases(args.workspace.resolve())
    paired.main()
    if args.workspace:
        verify_crate_bases(args.workspace.resolve())
