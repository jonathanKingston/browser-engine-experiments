from pathlib import Path
import hashlib
import json
import os
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'repo/scripts'))
from replay_servo import build, verify, local_sources, CRATES
from setup import git

name = sys.argv[1]
pins = json.loads((ROOT / 'baseline-pins.json').read_text())
trees = {repo: git(ROOT / 'replay' / repo, 'write-tree') for repo in pins['patches'][-1]['trees']}
pins['patches'].append(dict(name=name, trees=trees, files={}))
for repo, tree in trees.items():
    verify(ROOT / 'replay' / repo, pins[repo], tree)
with local_sources(ROOT / 'replay', [key for key in CRATES if key in trees], pins) as config:
    metadata = json.loads(subprocess.check_output([
        'cargo', 'metadata', '--offline', '--locked', '--format-version', '1',
        '--filter-platform', 'aarch64-apple-darwin',
        '--manifest-path', str(ROOT / 'replay/servo/Cargo.toml'), '--config', str(config)]))
selected = {p['name']: p['manifest_path'] for p in metadata['packages'] if p['name'] in ('usvg', 'resvg')}
for crate in ('usvg', 'resvg'):
    assert Path(selected[crate]).resolve() == ROOT / f'replay/{crate}/crates/{crate}/Cargo.toml'
binary = build(ROOT / 'replay', name, 4, pins=pins, media_stack='dummy',
               webrtc='libwebrtc', optimized=True, target=ROOT / 'target')
for repo, tree in trees.items():
    verify(ROOT / 'replay' / repo, pins[repo], tree)
record = dict(binary=str(binary), sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
              trees=trees, optimized=True, media='dummy', webrtc='libwebrtc',
              selected=selected, platform=platform.platform(),
              rustc=subprocess.check_output(['rustc', '-Vv'], text=True),
              libwebrtc=json.loads((ROOT / 'libwebrtc-identity.json').read_text()),
              environment={k: os.environ.get(k) for k in ('CARGO_HOME', 'RUSTUP_TOOLCHAIN', 'LIBWEBRTC_DIR',
                  'CARGO_INCREMENTAL', 'CARGO_PROFILE_RELEASE_OPT_LEVEL', 'CARGO_PROFILE_RELEASE_CODEGEN_UNITS',
                  'CARGO_PROFILE_RELEASE_LTO', 'CARGO_PROFILE_RELEASE_DEBUG')})
(ROOT / f'{name}-build.json').write_text(json.dumps(record, indent=2) + '\n')
