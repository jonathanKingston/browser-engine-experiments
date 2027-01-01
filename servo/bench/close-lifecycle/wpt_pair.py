"""Run the same pinned close/message/COOP WPT selection on recorded builds.

Uses the repository runner with empty expectations and per-variant output. The
shared corpus and recorded binaries are read-only. Hold WPT's standard-port
lock for the entire runner lifetime and never unlink that advisory lock file.
"""
import argparse
from collections import Counter
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
SHARED = Path('/Volumes/DockDisk/browser-engine-experiments')
REVIEW = SHARED / '.runs/security-review-2026-12-26/followup/build'
WPT_REVISION = 'c154e12b61df783fb65da501f1b414c4a35db3bb'
SELECTION = [
    '/html/semantics/embedded-content/the-iframe-element/sandbox-top-close.sub.window.html',
    '/html/browsers/the-window-object/close-method.window.html',
    '/html/browsers/the-window-object/closed-attribute.window.html',
    '/html/browsers/the-window-object/open-close/script-closable.html',
    '/html/browsers/the-window-object/open-close/closed-after-close.html',
    '/html/browsers/the-window-object/open-close/close_beforeunload.html',
    '/html/browsers/the-window-object/open-close/close_noopener_beforeunload.html',
    '/html/browsers/the-window-object/open-close/close_pagehide.html',
    '/html/browsers/the-window-object/open-close/close_unload.html',
    '/html/browsers/the-window-object/window-open-noopener.html?indexed',
    '/html/browsers/the-window-object/window-open-noopener-existing-iframe.html',
    '/webmessaging/event.source.htm',
    '/webmessaging/event.source.xorigin.sub.htm',
    '/webmessaging/postMessage_crosssite.sub.htm',
    '/webmessaging/message-channels/detached-iframe.window.html',
    '/html/cross-origin-opener-policy/coop-popup-opener-navigates.https.html',
    '/html/cross-origin-opener-policy/iframe-popup-unsafe-none-to-same-origin.https.html?1-2',
    '/html/cross-origin-opener-policy/iframe-popup-unsafe-none-to-same-origin.https.html?5-6',
    '/html/cross-origin-opener-policy/popup-same-origin-with-same-origin.https.html',
    '/html/cross-origin-opener-policy/noopener-popup-cross-origin-isolation.https.html',
]


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def selected_urls(path, inventory):
    urls = list(SELECTION) if path is None else [
        line.strip() for line in path.read_text().splitlines() if line.strip()]
    if not urls:
        raise ValueError('Selection must not be empty')
    if len(set(urls)) != len(urls):
        raise ValueError('Duplicate selection names')
    missing = [url for url in urls if not url.startswith('/') or
               url[1:] not in inventory]
    if missing:
        raise ValueError(f'Selection outside pinned inventory: {missing}')
    return urls


def wait_for_ports():
    # Older jobs may predate the advisory lock. Wait for their listeners;
    # never stop an unknown owner or consume a report from mixed servers.
    ports = [8000, 8001, 8002, 8003, 8443, 8444, 8445, 8446, 8888, 8889, 9000]
    while True:
        occupied = []
        for port in ports:
            with socket.socket() as sock:
                sock.settimeout(.2)
                if sock.connect_ex(('127.0.0.1', port)) == 0:
                    occupied.append(port)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            try:
                sock.bind(('127.0.0.1', 11000))
            except OSError:
                occupied.append(11000)
        if not occupied:
            return
        print(f'Waiting for pre-existing WPT listeners: {occupied}', flush=True)
        time.sleep(15)


def summary(report):
    result = json.loads(report.read_text())
    rows = result['results']
    return {
        'pages': len(rows),
        'page_status_counts': dict(Counter(row['status'] for row in rows)),
        'subtest_status_counts': dict(Counter(test['status'] for row in rows
                                              for test in row['subtests'])),
        'nonpassing_subtests': [
            {'test': row['test'], 'name': test['name'], 'status': test['status'],
             'message': test.get('message')}
            for row in rows for test in row['subtests'] if test['status'] != 'PASS'],
        'nonpassing_pages': [{'test': row['test'], 'status': row['status'],
                             'message': row.get('message')}
                            for row in rows if row['status'] != 'OK'],
    }


def compare(out, inventory):
    selection_path = out / 'urls.txt'
    selection = selected_urls(selection_path, inventory)
    selection_sha256 = digest(selection_path)
    records = {name: json.loads((out / f'{name}-run.json').read_text())
               for name in ['before', 'candidate']}
    for name, record in records.items():
        if record.get('selection_sha256') != selection_sha256:
            raise ValueError(f'Selection hash differs from persisted urls.txt: {name}')
        if record.get('selection') != selection:
            raise ValueError(f'Recorded selection differs from persisted urls.txt: {name}')
        if not record.get('valid_comparison_input') or record.get('report_error'):
            raise ValueError(f'Invalid comparison input: {name}')
        if not record['wpt_postcheck_clean'] or not record['binary_postcheck']:
            raise ValueError(f'Failed provenance postcheck: {name}')
    for key in ['selection_sha256', 'prefs_sha256', 'wpt_revision',
                'runner_sha256', 'manifest_sha256', 'processes', 'mode', 'media', 'webrtc',
                'stage_label', 'wrapper_sha256']:
        if records['before'].get(key) != records['candidate'].get(key):
            raise ValueError(f'Comparison configurations differ: {key}')
    reports = {name: json.loads((out / f'{name}-report.json').read_text())['results']
               for name in records}
    pages = {name: {row['test']: row for row in rows} for name, rows in reports.items()}
    for name, rows in pages.items():
        if len(rows) != len(reports[name]):
            raise ValueError(f'Duplicate page results: {name}')
        if set(rows) != set(selection):
            raise ValueError(f'Selection incomplete or changed: {name}')
    page_rows, subtest_rows = [], []
    for url in selection:
        old, new = pages['before'][url], pages['candidate'][url]
        page_rows.append({'test': url, 'before': old['status'], 'after': new['status'],
                          'before_message': old.get('message'), 'after_message': new.get('message')})
        old_tests = {test['name']: test for test in old['subtests']}
        new_tests = {test['name']: test for test in new['subtests']}
        if len(old_tests) != len(old['subtests']) or len(new_tests) != len(new['subtests']):
            raise ValueError(f'Duplicate subtest names: {url}')
        for name in sorted(old_tests.keys() | new_tests.keys()):
            previous, current = old_tests.get(name), new_tests.get(name)
            subtest_rows.append({'test': url, 'name': name, 'before': previous, 'after': current})
    changed = [row for row in subtest_rows if (row['before'] or {}).get('status') !=
               (row['after'] or {}).get('status')]
    complete = None
    if set(SELECTION[:4]).issubset(selection):
        complete = all(pages['candidate'][url]['status'] == 'OK' and
                       bool(pages['candidate'][url]['subtests']) and
                       {test['name'] for test in pages['before'][url]['subtests']}.issubset(
                           {test['name'] for test in pages['candidate'][url]['subtests']}) and
                       all(test['status'] == 'PASS' for test in pages['candidate'][url]['subtests'])
                       for url in SELECTION[:4])
    result = {'scope': 'Focused pinned WPT only; page and subtest results remain separate.',
              'variants': records, 'all_original_close_pages_pass': complete,
              'page_comparison': page_rows, 'subtest_comparison': subtest_rows,
              'changed_subtest_statuses': changed,
              'limits': [f"Single-process with {records['before']['media']} media/{records['before']['webrtc']}; not sanitizer validation.",
                         'No active dashboard totals or historical reports are modified.']}
    (out / 'comparison.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'compared_pages': len(page_rows), 'compared_subtests': len(subtest_rows),
                      'changed_subtest_statuses': len(changed),
                      'all_original_close_pages_pass': complete}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('variant', choices=['before', 'candidate', 'compare'])
    parser.add_argument('--record', type=Path, help='Successful exact-source build record')
    parser.add_argument('--out', type=Path, default=ROOT / '.runs/close-lifecycle/wpt')
    parser.add_argument('--selection', type=Path,
                        help='WPT URL per line; defaults to the frozen 20-page selection')
    parser.add_argument('--wpt', type=Path, default=SHARED / f'.cache/wpt-full-{WPT_REVISION}')
    parser.add_argument('--source-repo', type=Path, help='Read-only source object store')
    parser.add_argument('--runner', type=Path, default=ROOT / 'scripts/servo_wpt.py',
                        help='Repository runner whose pins contain the requested stage')
    parser.add_argument('--stage', default='unchangedtransitions',
                        help='Stage in the selected runner pins; its prefs must match the exact build')
    parser.add_argument('--python', type=Path, default=REVIEW / 'workspace/servo/.venv/bin/python')
    parser.add_argument('--manifest', type=Path, default=REVIEW / 'wpt/remote/meta/MANIFEST.json',
                        help='Pinned WPT manifest, without expectation metadata')
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(args.runner.resolve().parent))
    from servo_score import reference, source_pins
    inventory, _ = reference()
    if args.variant == 'compare':
        if args.selection is not None:
            parser.error('compare uses the persisted --out/urls.txt; omit --selection')
        compare(args.out.resolve(), inventory)
        return
    urls = selected_urls(args.selection, inventory)
    record_path = args.record or (REVIEW / 'remote-build.json' if args.variant == 'before'
                                  else ROOT / '.runs/close-lifecycle/build/candidate-build.json')
    build = json.loads(record_path.read_text())
    if build.get('exit_code') != 0 or build.get('source_postcheck') != 'pass':
        raise ValueError('A successful source-verified build record is required')
    binary = Path(build['binary']).resolve()
    if digest(binary) != build['binary_sha256']:
        raise ValueError('Binary differs from its build record')
    source = args.source_repo or (REVIEW / 'workspace/servo' if args.variant == 'before'
                                  else ROOT / '.runs/close-lifecycle/build/workspace/servo')
    prefs = git(source, 'show', f"{build['source_trees']['servo']}:resources/wpt-prefs.json")
    stage = args.stage
    media = build.get('features', {}).get('media_stack', 'dummy')
    webrtc = build.get('features', {}).get('webrtc', 'rtc')
    if git(args.wpt, 'rev-parse', 'HEAD').decode().strip() != WPT_REVISION:
        raise ValueError('Wrong WPT revision')
    if git(args.wpt, 'status', '--porcelain'):
        raise ValueError('WPT corpus must be clean')
    from replay_servo import binary_name
    stage_tree = source_pins()[stage]['servo']
    stage_prefs = git(source, 'show', f'{stage_tree}:resources/wpt-prefs.json')
    if stage_prefs != prefs:
        raise ValueError('Exact build preferences differ from the selected stage')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    selection = out / 'urls.txt'
    selected = '\n'.join(urls) + '\n'
    if selection.exists() and selection.read_text() != selected:
        raise ValueError('Refuse to change an existing comparison selection')
    selection.write_text(selected)
    variant = out / args.variant
    engine = variant / 'servo'
    target = engine / 'target/release'
    target.mkdir(parents=True, exist_ok=True)
    named_binary = target / binary_name(stage, webrtc, media_stack=media)
    if named_binary.is_symlink() and named_binary.resolve() != binary:
        raise ValueError('Refuse to replace an existing variant binary')
    if not named_binary.exists():
        named_binary.symlink_to(binary)
    resources = engine / 'resources'
    resources.mkdir(exist_ok=True)
    prefs_path = resources / 'wpt-prefs.json'
    if prefs_path.exists() and prefs_path.read_bytes() != prefs:
        raise ValueError('Refuse to replace existing variant preferences')
    prefs_path.write_bytes(prefs)
    meta = variant / 'meta'
    meta.mkdir(exist_ok=True)
    # Only the pinned manifest is reused; no expectation metadata is copied.
    manifest = meta / 'MANIFEST.json'
    if not manifest.exists():
        shutil.copy2(args.manifest, manifest)
    report, raw = out / f'{args.variant}-report.json', out / f'{args.variant}-raw.log'
    record = {'variant': args.variant, 'build_record': str(record_path.resolve()),
              'binary': str(binary), 'binary_sha256': build['binary_sha256'],
              'source_trees': build['source_trees'], 'wpt_revision': WPT_REVISION,
              'selection': urls, 'selection_sha256': digest(selection),
              'prefs_sha256': hashlib.sha256(prefs).hexdigest(),
              'runner': str(args.runner.resolve()), 'runner_sha256': digest(args.runner),
              'wrapper_sha256': digest(Path(__file__)),
              'stage_label': stage, 'stage_tree': stage_tree,
              'prefs_mode': 'exact-build-matches-selected-stage',
              'prefs_source': f"{build['source_trees']['servo']}:resources/wpt-prefs.json",
              'manifest_sha256': digest(manifest), 'expectations': 'empty',
              'mode': 'single-process', 'processes': 2, 'media': media, 'webrtc': webrtc}
    command = [str(args.python), str(args.runner.resolve()), '--out', str(variant),
               '--wpt', str(args.wpt), '--stage', stage, '--webrtc', webrtc,
               '--media-stack', media, '--processes', '2', '--urls', str(selection),
               '--report', str(report), '--raw-log', str(raw)]
    record['command'] = command
    if args.prepare_only:
        (out / f'{args.variant}-prepared.json').write_text(json.dumps(record, indent=2) + '\n')
        print(json.dumps({'prepared': args.variant, 'pages': len(urls)}), flush=True)
        return
    if report.exists() or raw.exists():
        raise ValueError('Report already exists; use a fresh --out for another attempt')
    record_path = out / f'{args.variant}-run.json'
    with ExitStack() as stack:
        for path in ['/tmp/browser-engine-experiments-security-wpt.lock']:
            lock = stack.enter_context(open(path, 'a'))
            print(f'Waiting for {path}', flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
            print(f'Acquired {path}', flush=True)
        wait_for_ports()
        record['started_at_unix'] = time.time()
        record_path.write_text(json.dumps(record, indent=2) + '\n')
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', UV_OFFLINE='true')
        with (out / f'{args.variant}-run.log').open('w') as log:
            record['exit_code'] = subprocess.run(command, cwd=ROOT, env=env,
                                                 stdout=log, stderr=subprocess.STDOUT).returncode
        log_text = (out / f'{args.variant}-run.log').read_text()
        record['valid_comparison_input'] = not any(text in log_text for text in [
            'Address already in use', 'Failed to start HTTP server',
            'Failed to start websocket server', 'Operation not permitted'])
        record['finished_at_unix'] = time.time()
        record['wpt_postcheck_clean'] = not git(args.wpt, 'status', '--porcelain')
        record['binary_postcheck'] = digest(binary) == build['binary_sha256']
        if report.exists():
            record['report_sha256'] = digest(report)
            try:
                record['outcomes'] = summary(report)
            except (ValueError, KeyError) as error:
                record['report_error'] = str(error)
        else:
            record['report_error'] = 'Missing WPT report'
        record_path.write_text(json.dumps(record, indent=2) + '\n')
        print(json.dumps({key: record.get(key) for key in ['variant', 'exit_code',
                         'valid_comparison_input', 'wpt_postcheck_clean', 'binary_postcheck']}), flush=True)
        if 'outcomes' in record:
            print(json.dumps({key: record['outcomes'][key] for key in ['pages',
                             'page_status_counts', 'subtest_status_counts']}), flush=True)
    if not record['valid_comparison_input'] or record['exit_code'] or record.get('report_error') or not record['wpt_postcheck_clean'] or not record['binary_postcheck']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
