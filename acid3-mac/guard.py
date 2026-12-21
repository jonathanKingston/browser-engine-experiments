"""Run the pinned #67 guard over the proposed additions in private repositories."""

import argparse
import ast
import difflib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from prepare_acid3 import (
    BASES,
    HTML_PIN,
    HTML_TREE,
    HTML_POP,
    apply_patch,
    private_repository,
    git,
    sha,
    show,
)


def main():
    if not __debug__:
        raise RuntimeError("Use Python without optimization for the formatting checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracker", type=Path, default=Path.cwd())
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--html5ever-source", type=Path)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument(
        "--rustfmt-bin",
        type=Path,
        help="Optional directory containing the pinned rustfmt executable",
    )
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    work = bundle.parent
    html = args.html5ever_source or args.sources / "html5ever"
    pins = json.loads((bundle / "servo/pins.json").read_bytes())
    base = json.loads((bundle / "source.json").read_bytes())["canonical_count"]
    stages = pins["patches"]
    guard = show(args.tracker, BASES["pr67"], "scripts/check_patch_format.py")
    if sha(guard) != "bdaf68e7d21e5ee2be044985103cdd7be55403b1aa88b8216899c4d0267ea96c":
        raise ValueError("Review the updated guard script")
    src = guard.decode()
    items = ast.parse(
        src[src.index("SERVO_CONFIG =") : src.index("def parity_patches(")]
    )
    assert [f.name for f in items.body if isinstance(f, ast.FunctionDef)] == [
        "edits",
        "introduced",
        "format_source",
        "check_series",
    ]
    for key in (
        "INDEX_FILE",
        "DIR",
        "OBJECT_DIRECTORY",
        "WORK_TREE",
        "COMMON_DIR",
        "ALTERNATE_OBJECT_DIRECTORIES",
    ):
        os.environ.pop("GIT_" + key, None)
    if args.rustfmt_bin:
        tool = args.rustfmt_bin.resolve(strict=True)
        if not (tool / "rustfmt").is_file():
            raise ValueError("No rustfmt in the supplied directory")
        os.environ["PATH"] = str(tool) + os.pathsep + os.environ["PATH"]
    os.environ.update(
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="file",
        GIT_TERMINAL_PROMPT="0",
        TMPDIR=str(work),
    )
    tempfile.tempdir = str(work)
    scope = dict(
        os=os,
        Path=Path,
        subprocess=subprocess,
        difflib=difflib,
        re=re,
        tempfile=tempfile,
    )
    exec(compile(items, "check_patch_format.py", "exec"), scope)
    print("Guard SHA256", sha(guard), flush=True)
    version = subprocess.check_output(["rustfmt", "--version"], text=True).strip()
    print(version, flush=True)
    if "1.10.0-stable (58cf8f9c35" not in version:
        raise ValueError(
            "Use the rustfmt bundled with the pinned Servo 1.99.1 toolchain"
        )
    errors = 0
    for name in ("servo", "stylo", "html5ever"):
        pairs = [
            (bundle / "servo" / s["files"][name], s["trees"][name])
            for s in stages[base:]
            if name in s["files"]
        ]
        if not pairs:
            continue
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            db = Path(tmp) / name
            if name != "html5ever":
                private_repository(db, args.sources / name)
                errors += scope["check_series"](
                    db, stages[base - 1]["trees"][name], pairs, name == "servo"
                )
            else:
                private_repository(db, html)
                assert len(pairs) == 1
                path, expected = pairs[0]
                git(db, "read-tree", HTML_TREE)
                after = apply_patch(db, path.read_bytes(), HTML_TREE)
                assert after == expected == HTML_POP
                (Path(tmp) / "rustfmt.toml").write_bytes(
                    show(db, HTML_PIN, "rustfmt.toml")
                )
                rust = (
                    git(db, "diff", "--name-only", HTML_TREE, after, "--", "*.rs")
                    .decode()
                    .splitlines()
                )
                assert rust == ["html5ever/src/tree_builder/mod.rs"]
                for source in rust:
                    code = show(db, after, source)
                    formatted = subprocess.check_output(
                        [
                            "rustfmt",
                            "--edition",
                            "2021",
                            "--config",
                            "skip_children=true",
                            "--emit",
                            "stdout",
                        ],
                        cwd=tmp,
                        input=code,
                    )
                    if code != formatted:
                        raise ValueError("Formatting changed the parser")
                print("html5ever: 1 Rust file change, 0 failures (pinned edition 2021)")
    if errors:
        raise SystemExit(errors)


if __name__ == "__main__":
    main()
