"""Run the same bounded IPC cases against a materialized Servo stage.

Each case runs in a fresh process, including a real relay for broadcasts. The
only edits to the loaded module remove Servo's allocation accounting derives
and unit tests. The adapters below expose the two versions of the registry.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
MODULE = "components/shared/constellation/structured_data/process_local.rs"
CASES = ("delivery", "batch", "postcard", "codec", "panic", "nested", "send_failure", "queue_discard",
         "opaque", "decode_error", "zero", "partial", "broadcast", "discard_copy",
         "disconnect", "shutdown")

MANIFEST = """[package]
name = "process-local-delivery"
version = "0.1.0"
edition = "2024"

[dependencies]
parking_lot = "=0.12.5"
rustc-hash = "=2.1.4"
serde = { version = "=1.0.230", features = ["derive"] }
uuid = { version = "=1.29.3", features = ["v4", "serde"] }
postcard = { version = "=1.2.0", default-features = false, features = ["use-std"] }
ipc-channel = "=0.23.2"
"""

OLD = """
fn registered() -> usize { SENT_VALUES.lock().values.len() }
fn broadcast(mut data: ProcessLocal, recipients: usize) -> ProcessLocal {
    data.set_copies(recipients);
    data
}
fn shutdown() {}
"""
NEW = """
fn registered() -> usize { VALUES.lock().as_ref().map_or(0, |values| values.len()) }
fn broadcast(data: ProcessLocal, _recipients: usize) -> ProcessLocal { data }
fn shutdown() { ProcessLocal::shutdown() }
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servo", required=True, type=Path)
    parser.add_argument("--ipc", type=Path, help="Patched ipc-channel checkout. Omit for the original.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--inprocess", action="store_true", help="Use ipc-channel's force-inprocess backend.")
    parser.add_argument("--target", help="Explicit host target for a sanitizer build.")
    args = parser.parse_args()
    out = args.out.resolve()
    (out / "src").mkdir(parents=True, exist_ok=True)
    original = (args.servo / MODULE).read_bytes()
    source = original.decode().split("#[cfg(test)]", 1)[0]
    source = source.replace("use malloc_size_of_derive::MallocSizeOf;", "")
    source = source.replace("#[derive(Clone, MallocSizeOf)]", "#[derive(Clone)]")
    source = source.replace('#[ignore_malloc_size_of = "Shared with the engine"] ', "")
    adapter = OLD if "static SENT_VALUES:" in source else NEW
    suite = (HERE / "delivery.rs").read_text()
    (out / "src/main.rs").write_text(source + adapter + suite)
    manifest = MANIFEST
    if args.inprocess:
        manifest = manifest.replace('ipc-channel = "=0.23.2"',
                                    'ipc-channel = { version = "=0.23.2", features = ["force-inprocess"] }')
    if args.ipc:
        manifest += '\n[patch.crates-io]\nipc-channel = { path = ' + json.dumps(str(args.ipc.resolve())) + ' }\n'
    (out / "Cargo.toml").write_text(manifest)
    command = ["cargo", "build"]
    target = out / "target"
    if args.target:
        command.extend(["--target", args.target])
        target /= args.target
    if args.offline:
        command.append("--offline")
    subprocess.run(command, check=True, cwd=out)
    results = {
        "module_sha256": hashlib.sha256(original).hexdigest(),
        "suite_sha256": hashlib.sha256(suite.encode()).hexdigest(),
        "backend": "force-inprocess" if args.inprocess else "native",
        "cases": {},
    }
    for case in CASES:
        if args.inprocess and case in ("zero", "partial", "broadcast", "discard_copy", "disconnect"):
            continue  # This backend has no cross-process channels.
        try:
            proc = subprocess.run([target / "debug/process-local-delivery", case],
                                  capture_output=True, text=True, timeout=15)
            message = (proc.stdout + proc.stderr).strip().replace(str(out), "<work>")
            status = "pass" if proc.returncode == 0 else "fail"
        except subprocess.TimeoutExpired:
            status, message = "timeout", "exceeded 15 seconds"
        print(case, status, message.splitlines()[:2], flush=True)
        results["cases"][case] = {"status": status, "output": message}
        (out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return int(any(case["status"] != "pass" for case in results["cases"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
