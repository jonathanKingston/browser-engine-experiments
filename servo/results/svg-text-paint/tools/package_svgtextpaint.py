#!/usr/bin/env python3.11
"""Prepare canonical pending files and audited WPT label aliases under work/.

Run only when final build/WPT evidence is ready. Original reports, repository
files, replay worktrees and active indexes remain unchanged.
"""
import argparse
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

WORK = Path(__file__).resolve().parent
REPO, REPLAY = WORK / 'repo', WORK / 'replay'
EXPECTED = {
    'servo': {'components/script/dom/svg/direct.rs', 'components/script/dom/xml/xmlserialization.rs'},
    'usvg': {'crates/usvg/src/tree/mod.rs', 'crates/usvg/tests/text_fill.rs'},
    'resvg': {'crates/resvg/tests/integration/extra.rs'},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def git(repo, *args, env=None):
    return subprocess.check_output(['git', *args], cwd=REPLAY / repo, env=env)


def identity(report_path, build_path, evidence, canonical):
    report, build = json.loads(report_path.read_text()), json.loads(build_path.read_text())
    runtime = report['run_info']['browser_version']
    if not runtime.startswith('labels-') or not runtime.endswith('-optimized') or Path(runtime).name != runtime:
        raise ValueError('Unexpected runtime WPT label')
    sidecar_path = report_path.parent / (runtime + '.identity.json')
    sidecar = json.loads(sidecar_path.read_text())
    for key, value in build.items():
        if sidecar.get(key) != value:
            raise ValueError(f'{runtime}: WPT/build identity differs at {key}')
    if sidecar['stage'] != runtime or sidecar['build_record_sha256'] != sha(build_path):
        raise ValueError('WPT sidecar does not identify these build-record bytes')
    if not build['optimized'] or sha(Path(build['binary'])) != build['sha256']:
        raise ValueError('Optimized binary does not match build identity')
    adapter = json.loads((report_path.parent / 'adapter.json').read_text())
    if sidecar['harness'] != adapter['harness']:
        raise ValueError('Harness identity differs')
    urls = report_path.parent / 'urls.txt'
    if sidecar['urls_sha256'] != sha(urls) or adapter['urls_sha256'] != sha(urls):
        raise ValueError('WPT selection identity differs')
    if {row['test'] for row in report['results']} != set(urls.read_text().split()):
        raise ValueError('Report does not cover the exact selected WPT inventory')
    if report.get('extra_args') or report['run_info'].get('extra_args'):
        raise ValueError('Nonstandard controls cannot become the focused comparison')
    raw_copy = evidence / (canonical + '-raw.json')
    shutil.copyfile(report_path, raw_copy)
    mapped = copy.deepcopy(report)
    mapped['run_info']['browser_version'] = canonical
    restored = copy.deepcopy(mapped)
    restored['run_info']['browser_version'] = runtime
    assert restored == report, 'Label mapping changed outcomes'
    derived = evidence / (canonical + '-canonical.json')
    write(derived, mapped)
    mapping = dict(runtime_label=runtime, canonical_label=canonical, changed_field='run_info.browser_version',
                   original_report=str(report_path), original_sha256=sha(report_path),
                   preserved_report=raw_copy.name, preserved_sha256=sha(raw_copy),
                   derived_report=derived.name, derived_sha256=sha(derived),
                   build_record=str(build_path), build_record_sha256=sha(build_path),
                   wpt_identity=str(sidecar_path), wpt_identity_sha256=sha(sidecar_path),
                   binary_sha256=build['sha256'], trees=build['trees'],
                   harness=sidecar['harness'], urls_sha256=sidecar['urls_sha256'])
    return build, derived, mapping


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before-build', type=Path, default=WORK / 'labels-before-build.json')
    parser.add_argument('--after-build', type=Path, default=WORK / 'labels-after-build.json')
    parser.add_argument('--before-report', type=Path, default=WORK / 'wpt-validation/before.json')
    parser.add_argument('--after-report', type=Path, default=WORK / 'wpt-validation/after.json')
    parser.add_argument('--note', type=Path, default=WORK / 'svgtextpaint-note.md')
    parser.add_argument('--out', type=Path, default=WORK / 'package-svgtextpaint')
    args = parser.parse_args()
    out = args.out.resolve()
    out.relative_to(WORK)
    for path in (args.before_build, args.after_build, args.before_report, args.after_report, args.note):
        if not path.is_file():
            raise ValueError(f'Required final artifact is missing: {path}')
    out.mkdir(parents=True, exist_ok=False)
    evidence, pending = out / 'evidence', out / 'pending/svgtextpaint'
    evidence.mkdir()
    pending.mkdir(parents=True)
    before, left, old_map = identity(args.before_report, args.before_build, evidence, 'paintonlystyles')
    after, right, new_map = identity(args.after_report, args.after_build, evidence, 'svgtextpaint')
    baseline = json.loads((WORK / 'baseline-identity.json').read_text())
    if before['trees'] != baseline['trees']:
        raise ValueError('Before build does not match measured baseline')
    for key in ('optimized', 'media', 'webrtc', 'platform', 'rustc', 'libwebrtc', 'environment'):
        if before[key] != after[key]:
            raise ValueError(f'Before/after build settings differ: {key}')
    changed = {repo for repo in before['trees'] if before['trees'][repo] != after['trees'].get(repo)}
    if set(before['trees']) != set(after['trees']) or changed != set(EXPECTED):
        raise ValueError(f'Unexpected changed source repositories: {changed}')
    patches = {}
    for repo, expected in EXPECTED.items():
        old, new = before['trees'][repo], after['trees'][repo]
        paths = set(git(repo, 'diff', '--name-only', old, new).decode().splitlines())
        if paths != expected:
            raise ValueError(f'Unexpected changed files in {repo}: {paths}')
        patch = pending / (repo + '.patch')
        patch.write_bytes(git(repo, 'diff', '--binary', '--full-index', '--no-ext-diff', old, new, '--'))
        # Read/apply/write only an isolated index, never the live replay index.
        with tempfile.TemporaryDirectory(dir=out) as directory:
            env = dict(os.environ, GIT_INDEX_FILE=str(Path(directory) / 'index'))
            git(repo, 'read-tree', old, env=env)
            git(repo, 'apply', '--cached', '--whitespace=error-all', str(patch), env=env)
            if git(repo, 'write-tree', env=env).decode().strip() != new:
                raise ValueError(f'Patch does not reproduce measured {repo} tree')
        patches[repo] = dict(sha256=sha(patch), paths=sorted(paths))

    sys.path.insert(0, str(REPO / 'scripts'))
    import servo_score
    import servo_results
    import servo_pending
    import land_servo
    from parity import changes
    original_pins = copy.deepcopy(servo_score.PINS)
    original_data = land_servo.DATA
    try:
        # Process-mode checking uses stage order. Add measured stages only to
        # this process's in-memory pins, never the on-disk project series.
        if {'paintonlystyles', 'svgtextpaint'} & {s['name'] for s in servo_score.PINS['patches']}:
            raise ValueError('Canonical stages already landed; review packaging against current main')
        servo_score.PINS['patches'].extend([
            dict(name='paintonlystyles', trees=before['trees'], files={}),
            dict(name='svgtextpaint', trees=after['trees'], files={}),
        ])
        pair = servo_results.save_pair(left, right, ['paintonlystyles', 'svgtextpaint'])
        inventory, _ = servo_score.reference()
        if pair['before'].keys() - inventory.keys():
            raise ValueError('Unknown URL in focused pair')
        raw = servo_results.encode(pair)
        (pending / 'focused.json.gz').write_bytes(gzip.compress(raw, mtime=0))
        stage = dict(after='paintonlystyles', before=before['trees'], trees=after['trees'],
                     focused_sha256=hashlib.sha256(raw).hexdigest())
        write(pending / 'stage.json', stage)
        shutil.copyfile(args.note, pending / 'note.md')
        entry = servo_pending.metadata(pending)
        old_rows, new_rows = servo_pending.pending_pair(pending, entry, inventory)
        write(evidence / 'assertion-changes.json', list(changes(old_rows, new_rows)))
        land_servo.DATA = out
        land_servo.load('svgtextpaint')
    finally:
        servo_score.PINS.clear()
        servo_score.PINS.update(original_pins)
        land_servo.DATA = original_data
    write(evidence / 'provenance.json', dict(
        before=old_map, after=new_map, patches=patches, focused_sha256=stage['focused_sha256'],
        packager_sha256=sha(Path(__file__)),
        measured_experiments_commit=baseline['experiments'],
        experiments_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
        canonical_modules={name: sha(REPO / 'scripts' / (name + '.py'))
                           for name in ('servo_results', 'servo_pending', 'servo_score', 'land_servo')},
        validation='canonical report + recognized pending files + exact isolated-index patch replay',
        remaining='current-main clean replay/formatting and correctness/performance review'))
    print(f'Prepared {pending}; source repository and original reports unchanged')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
