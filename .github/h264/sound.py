"""Temporary, for macos-h264.yml: does media::sound_arrives fail without rtch264, and with a wait?"""
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from land_servo import materialize, pending
from replay_servo import CRATES, local_sources

out = Path(".runs/webrtc").resolve()
out.mkdir(parents=True, exist_ok=True)
READ = "        let outbound = local.selected_statistics(StatisticsSelector::Sender(0));\n"
results = []
for name, wait in (("rtcrtpsources", 0), ("rtch264", 0), ("rtcrtpsources", 500), ("rtch264", 500)):
    trees = pending(out, [name])[1][-1]["trees"]
    root = materialize(out, trees, "webrtc")
    test = root / "servo/components/webrtc/tests/peer_connection.rs"
    text = test.read_text()
    assert text.count(READ) == 1
    test.write_text(text.replace(READ, f"        thread::sleep(Duration::from_millis({wait}));\n" + READ))
    env = dict(os.environ, CARGO_INCREMENTAL="0", CARGO_PROFILE_DEV_DEBUG="0",
               CARGO_TARGET_DIR=str(out / "webrtc-target"))
    with local_sources(root, [key for key in CRATES if key in trees]) as config:
        command = ["cargo", "test", "-p", "servo-webrtc", "--features", "libwebrtc", "--locked",
                   "--config", config, "--test", "peer_connection", "--", "--exact", "media::sound_arrives"]
        lines = []
        for _ in range(20):
            run = subprocess.run(command, cwd=root / "servo", env=env, capture_output=True, text=True)
            output = run.stdout + run.stderr
            lines += re.findall(r"assertion.*|1 passed", output) or [output[-2000:]]
    results.append(f"RESULT {name}, {wait} ms: " + str({line: lines.count(line) for line in lines}))
    print(results[-1], flush=True)
print(*results, sep="\n")
