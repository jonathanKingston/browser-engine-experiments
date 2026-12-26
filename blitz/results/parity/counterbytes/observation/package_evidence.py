#!/usr/bin/env python3
"""Package the completed fresh pair; never run an engine or alter original evidence."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path('/private/tmp/servo-security-counter-fresh')
PAIR = ROOT / 'pair-1'
REPO = ROOT / 'validation-repo'
RESULT = Path('blitz/results/parity/counterbytes')
PATCH = Path('blitz/patches/counterbytes/0001-representation-bytes.patch')
UPSTREAM = 'f2062883f201ee434245fd75564cfbe7f25a4a79'
WPT = 'c154e12b61df783fb65da501f1b414c4a35db3bb'
BASE = 'a64656b7069d7145af8f53fd4f54a2bb93d12b78'
BEFORE = 'fbe0e9be84deb4301bebf69c98d1a927353c47d7'
AFTER = '4804b27416a867c544d0bab35a6cbc9d80fe770e'
PRODUCTION = '45a24ba33df90bcbdcda494f32379f7287539f5d'
STYLO = 'fd81a01dc3cfe989119789628e4f1dfa24c39cbe'
TAFFY = 'd3dfe786c4bfdc987f84bfff21893d998a435b2b'
PATCH_SHA = 'fcd354c9c4d355bf9d00491d012cf093a52376cc8afd9ed69b7e2a2ce14200f1'
FIXTURE_SHA = '8c09adb11dfaf7f250c9ae666de525baf416b0070e53748fe8cff03384eef543'
LOCK_SHA = '949e2db319963f34a9e22d10a86ef94d5f9ee4eb1a47c82792b355cda1f575e4'
SELECTION_SHA = '80ec64302bce6ce8ab7da108de0cc7c4627c2689624d1bab455f61a3dec9f12d'
DEPENDENCIES_SHA = '402d58d5eb0c41bbe1a083a5edd721ab8cbc61f4a158862840191601dc958fd0'
LAUNCHER_SHA = '836284557d0afdca31b4a5bfb86e4885ccd571536bfea1d014fc6425ae85ce14'
RUNNERS = {
    'blitz/bench/counter_bytes.py': '405fd4d71168190f55d4776cfd4723c102d93093d6651a25d6e754498fcd66e5',
    'blitz/bench/counter_bytes_active.py': '363ae2d15ff1778a7ef44307e11a092dd5a72333a7a45733138f7791676c5c95',
}
PHASES = [f'{side}-{phase}' for side in ('before', 'after')
          for phase in ('integration', 'wpt-build', 'wpt')]
PROOFS = [
    'preparation-inputs.json', 'preflight-source.json', 'cargo-cache-provenance.json',
    'cache-verification.json', 'cache-origin-isolation.json',
    'offline-owned-metadata-status.json', 'owned-resolution-comparison.json',
    'wpt-source-precheck.json', 'READY.json', 'launcher-selfcheck.json',
    'postcheck.json', 'archive-integrity.json', 'verified-binaries.json',
    'final-independent-review.json', 'expected-tests.json', 'cleanup.json',
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_file(path, root=ROOT):
    """Reject indirection before opening; archived source fields are never followed."""
    path = Path(path)
    require(path.is_absolute() and path.is_relative_to(root), f'Outside owned root: {path}')
    require('..' not in path.parts, f'Parent traversal: {path}')
    for item in (path, *path.parents):
        require(not item.is_symlink(), f'Symlink: {item}')
    require(path.is_file(), f'Missing file: {path}')
    return path


def sha(path):
    digest = hashlib.sha256()
    with safe_file(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def load(path):
    return json.loads(safe_file(path).read_text())


def verify(path, expected):
    require(sha(path) == expected, f'Hash mismatch: {path}')


def file_record(path):
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(safe_file(source), destination)


def write_csv(path, header, rows):
    with path.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def compress(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('wb') as output:
        with gzip.GzipFile(filename='', mode='wb', fileobj=output, mtime=0) as compressed:
            with safe_file(source).open('rb') as raw:
                shutil.copyfileobj(raw, compressed)
    return {'raw': file_record(source), 'gzip_sha256': sha(destination),
            'gzip_bytes': destination.stat().st_size, 'gzip_mtime': 0}


def verify_archive_record(record):
    path = safe_file(record['path'])
    require(path.is_relative_to(ROOT / 'artifacts'), 'Archive outside artifacts')
    verify(path, record['sha256'])
    require(path.stat().st_size == record['bytes'], f'Archive size mismatch: {path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--completed-pair-confirmed', action='store_true', required=True,
                        help='Coordinator reviewed this packager and released packaging')
    parser.parse_args()
    destination = ROOT / 'evidence-packet'
    require(not destination.exists() and not destination.is_symlink(), 'Packet already exists')
    launcher = load(ROOT / 'artifacts/launcher.json')
    require(launcher['status'] == 'completed' and launcher.get('ended'), 'Pair incomplete')
    require(load(ROOT / 'artifacts/current-child.json')['active'] is False, 'Child active')
    verify(ROOT / 'launch_pair.py', LAUNCHER_SHA)
    require(launcher['launcher_sha256'] == LAUNCHER_SHA, 'Launcher identity changed')
    require(launcher['expected_selection_sha256'] == SELECTION_SHA, 'Launcher selection differs')
    require([run['label'] for run in launcher['runs']] == PHASES, 'Phase inventory differs')
    exits = {label: (101 if label == 'before-integration' else 0) for label in PHASES}
    require({run['label']: run['returncode'] for run in launcher['runs']} == exits,
            'Unexpected phase exit code')
    require(set(launcher['archives']) == set(PHASES), 'Archive inventory differs')
    for relative, expected in RUNNERS.items():
        verify(REPO / relative, expected)
        require(launcher['unchanged_runners'][str(REPO / relative)] == expected, 'Driver changed')
    inputs = load(ROOT / 'preparation-inputs.json')
    for relative, record in inputs['inputs'].items():
        verify(REPO / relative, record['sha256'])
    verify(REPO / PATCH, PATCH_SHA)
    verify(REPO / RESULT / 'dependency-files.json', DEPENDENCIES_SHA)
    verify(ROOT / 'workspace/blitz/tests/blitz-tests/tests/counter_bytes.rs', FIXTURE_SHA)
    verify(ROOT / 'workspace/blitz/Cargo.lock', LOCK_SHA)
    verify(PAIR / 'urls.txt', SELECTION_SHA)
    verify(ROOT / 'expected-urls.txt', SELECTION_SHA)
    expected = load(ROOT / 'expected-tests.json')
    names = expected['test_names']
    require(expected['fixture_sha256'] == FIXTURE_SHA and len(set(names)) == len(names) == 23,
            'Integration fixture inventory differs')
    urls = (PAIR / 'urls.txt').read_text().splitlines()
    require(len(urls) == len(set(urls)) == 727, 'WPT selection differs')
    record = load(PAIR / 'validation.json')
    require(record['source_trees'] == {'blitz': BASE, 'stylo': STYLO, 'taffy': TAFFY}, 'Base differs')
    for field, value in [('patch_sha256', PATCH_SHA), ('test_source_sha256', FIXTURE_SHA),
                         ('cargo_lock_sha256', LOCK_SHA), ('baseline_tree_with_tests', BEFORE),
                         ('candidate_tree', AFTER)]:
        require(record[field] == value, f'Validation identity differs: {field}')
    post = load(ROOT / 'postcheck.json')
    require(post['status'] == 'postcheck passes' and post['complete_dependency_files'] == 396,
            'Postcheck failed')
    require(post['source'] == {name: {'tree': tree, 'unstaged': ''}
                              for name, tree in [('blitz', AFTER), ('stylo', STYLO), ('taffy', TAFFY)]},
            'Source postcheck differs')
    require(post['wpt_head'] == WPT and post['tracked_wpt_changes'] is False, 'WPT changed')
    final_review = load(ROOT / 'final-independent-review.json')
    require(final_review['status'] == 'accepted: fresh adjacent active-series pair independently verified',
            'Independent review not accepted')
    require(final_review['run_exit_codes'] == exits and final_review['runners_unchanged'] is True,
            'Independent review disagrees with execution')
    require(final_review['patch_sha256'] == PATCH_SHA and final_review['fixture_sha256'] == FIXTURE_SHA,
            'Independent review source mismatch')
    require(load(ROOT / 'archive-integrity.json')['status'] == 'all phase archives verified',
            'Archive review incomplete')
    cleanup = load(ROOT / 'cleanup.json')
    require(cleanup['status'] == 'completed; only owned disposable target removed' and
            cleanup['removed_path'] == str(ROOT / 'target') and cleanup['target_exists'] is False and
            cleanup['shared_cache_cleanup'] is False, 'Cleanup evidence differs')
    verify(ROOT / 'archive-integrity.json', cleanup['archive_integrity_sha256'])
    verify(ROOT / 'final-independent-review.json', cleanup['independent_review_sha256'])
    # These are unchanged project parsers, imported only after completed-run guards.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(REPO / 'scripts'))
    from compare import checks, losses, read_report
    from replay_interop import status_digest
    reports, stats = {}, {}
    for side in ('before', 'after'):
        entries = re.findall(r'^test (\S+) \.\.\. (ok|FAILED|ignored)$',
                             (PAIR / f'{side}-integration.log').read_text(), re.M)
        require(len(entries) == len(dict(entries)) == 23 and set(dict(entries)) == set(names),
                f'{side} integration inventory mismatch')
        require(dict(entries) == record['integration'][side], f'{side} parsed statuses disagree')
        require(all(status in ('ok', 'FAILED') for _, status in entries), 'Ignored integration test')
        report = read_report(PAIR / f'{side}-wpt.json', UPSTREAM, WPT)
        require(set(report) == set(urls), f'{side} WPT inventory mismatch')
        reports[side] = report
        stats[side] = {
            'integration': dict(Counter(dict(entries).values())),
            'pages': dict(Counter(row[0] for row in report.values())),
            'named_assertions': dict(Counter(status for row in report.values() for _, status in row[1])),
            'checks_including_reftest_pages': dict(Counter(status for row in report.values() for status in checks(row))),
            'digest': status_digest(report),
        }
        require(record['wpt'][side] == {'urls': 727, 'digest': stats[side]['digest']}, 'WPT digest differs')
        review_wpt = final_review['wpt'][side]
        verify(PAIR / f'{side}-wpt.json', review_wpt['raw_report_sha256'])
        require(review_wpt['page_statuses'] == stats[side]['pages'] and
                review_wpt['named_assertion_statuses'] == stats[side]['named_assertions'] and
                review_wpt['checks_including_reftest_pages'] == stats[side]['checks_including_reftest_pages'],
                'Independent WPT counts differ')
    require(stats['after']['integration'] == {'ok': 23}, 'Candidate tests failed')
    integration_changes = {name: [record['integration']['before'][name], record['integration']['after'][name]]
                           for name in names if record['integration']['before'][name] != record['integration']['after'][name]}
    require(record['integration_changes'] == integration_changes, 'Integration changes differ')
    before, after = reports['before'], reports['after']
    changes = {url: [before[url], after[url]] for url in urls if before[url] != after[url]}
    regressions = [issue for url in urls for issue in losses('counter-bytes', url, before[url], after[url])]
    require(not regressions and not record['wpt_regressions'], 'WPT regressions')
    # This evidence packet describes the reviewed, unchanged WPT focus.
    require(not changes and not record['wpt_changes'], 'WPT change requires a new individual review')
    parsed = load(PAIR / 'parsed-summary.json')
    require(parsed['stats'] == stats and not parsed['wpt_changes'] and not parsed['wpt_regressions'],
            'Fresh parsed summary differs from raw data')
    failed = {name for name, status in record['integration']['before'].items() if status == 'FAILED'}
    review = load(ROOT / 'baseline-failure-review.json')
    verify(PAIR / 'before-integration.log', review['log']['sha256'])
    require(review['outcomes'] == record['integration']['before'] and
            {row['name'] for row in review['failure_reviews']} == failed and
            len(review['failure_reviews']) == len(failed) and not review['unexpected_failures'] and
            not review['build_or_harness_errors'], 'Baseline failure review incomplete')
    require(set(parsed['baseline_failure_names']) == failed, 'Parsed failure inventory differs')
    require(set(load(PAIR / 'baseline-failure-sections.json')) == failed, 'Failure sections differ')
    verify(ROOT / 'baseline-failure-review.json', final_review['integration']['baseline_failure_review']['sha256'])
    metadata, binaries = {}, {}
    verified_binaries = load(ROOT / 'verified-binaries.json')
    for label in PHASES:
        ref = launcher['archives'][label]
        path = safe_file(ref['metadata'])
        require(path == ROOT / 'artifacts' / label / 'metadata.json', 'Unexpected metadata path')
        verify(path, ref['metadata_sha256'])
        item = load(path)
        side = label.split('-')[0]
        require(item['indexed_tree'] == (BEFORE if side == 'before' else AFTER) and
                item['fixture_sha256'] == FIXTURE_SHA and item['cargo_lock_sha256'] == LOCK_SHA,
                'Archived source identity differs')
        verify_archive_record(item['log'])
        verify(PAIR / f'{label}.log', item['log']['sha256'])
        if 'binary' in item:
            verify_archive_record(item['binary'])
            require(verified_binaries[label]['binary'] == item['binary'], 'Binary postcheck differs')
            require(final_review['archived_binaries'][label]['sha256'] == item['binary']['sha256'],
                    'Independent binary review differs')
            binaries[label] = item
        if label.endswith('-wpt-build'):
            verify(path.parent / 'runtime-overlay.patch', item['runtime_overlay_patch_sha256'])
            require(item['binary']['sha256'] == record[f'{side}_wpt_binary_sha256'], 'Executed WPT differs')
        for archived in item.get('output_files', {}).values():
            verify_archive_record(archived)
        if label.endswith('-wpt'):
            verify(PAIR / f'{side}-wpt.json', item['output_files']['wptreport.json']['sha256'])
        metadata[label] = item
    require(metadata['before-wpt-build']['runtime_overlay_patch_sha256'] ==
            metadata['after-wpt-build']['runtime_overlay_patch_sha256'], 'Runtime overlays differ')
    require(metadata['before-wpt-build']['runtime_overlay_files'] ==
            metadata['after-wpt-build']['runtime_overlay_files'], 'Runtime source hashes differ')
    with tempfile.TemporaryDirectory(prefix='.counter-evidence-', dir=ROOT) as temporary:
        packet = Path(temporary) / 'evidence-packet'
        out = packet / RESULT
        out.mkdir(parents=True)
        for name in PROOFS:
            copy(ROOT / name, out / 'proof' / name)
        for name in ['launcher.json', 'current-child.json', 'disk-guardian.json']:
            copy(ROOT / 'artifacts' / name, out / 'proof' / name)
        for name in ['validation.json', 'parsed-summary.json', 'baseline-failure-sections.json']:
            copy(PAIR / name, out / name)
        copy(ROOT / 'baseline-failure-review.json', out / 'baseline-failure-review.json')
        copy(REPO / RESULT / 'dependency-files.json', out / 'dependency-files.json')
        for relative in RUNNERS:
            copy(REPO / relative, packet / relative)
        copy(REPO / PATCH, packet / PATCH)
        copy(ROOT / 'workspace/blitz/tests/blitz-tests/tests/counter_bytes.rs', out / 'fixture/counter_bytes.rs')
        for name in ['launch_pair.py', 'summarize_pair.py', 'package_evidence.py']:
            copy(ROOT / name, out / 'observation' / name)
        for relative in ['scripts/setup.py', 'scripts/run.py', 'scripts/compare.py',
                         'scripts/replay_interop.py', 'blitz/pins.json']:
            copy(REPO / relative, out / 'driver-support' / relative)
        raw = {}
        for name in [f'{side}-wpt.json' for side in ('before', 'after')] + [f'{label}.log' for label in PHASES]:
            raw[name] = compress(PAIR / name, out / f'{name}.gz')
        focus = compress(ROOT / 'expected-urls.txt', packet / 'blitz/results/parity/focus/counterbytes.txt.gz')
        copy(ROOT / 'expected-urls.txt', out / 'urls.txt')
        for label, item in metadata.items():
            copy(ROOT / 'artifacts' / label / 'metadata.json', out / 'archives' / label / 'metadata.json')
            if label.endswith('-wpt-build'):
                copy(ROOT / 'artifacts' / label / 'runtime-overlay.patch', out / 'archives' / label / 'runtime-overlay.patch')
        write_json(out / 'binaries.json', {
            'origin': 'Fresh internal pair-1; hashes reverified from retained archives',
            'binaries': binaries, 'platform': launcher['platform'], 'cpu': launcher['cpu'],
            'physical_memory_bytes': launcher['physical_memory_bytes'], 'rustc': launcher['rustc'],
            'environment': record['environment'], 'archive_root': str(ROOT / 'artifacts'),
            'resources': {'workspace': str(ROOT / 'workspace'), 'wpt': '/private/tmp/servo-security-wpt-pristine'},
            'portability': 'WPT binary embeds private workspace paths; retain source/resources and output archives',
            'runtime_overlays': 'Indexed trees identify production plus tests; WPT selection/quarantine overlays are separate',
        })
        identities = {'upstream': UPSTREAM, 'wpt': WPT, 'baseline': BASE,
                      'baseline_with_tests': BEFORE, 'production_only_candidate': PRODUCTION,
                      'candidate_with_tests': AFTER, 'stylo': STYLO, 'taffy': TAFFY,
                      'patch_sha256': PATCH_SHA, 'fixture_sha256': FIXTURE_SHA,
                      'cargo_lock_sha256': LOCK_SHA, 'selection_sha256': SELECTION_SHA}
        summary = {
            'status': 'Fresh internal adjacent pair validated; ready for integration review',
            'merged': False, 'dashboard_resolution': 'No dashboard state changed; unlanded finding remains open',
            'origin': 'New internal pair-1 raw data only; historical evidence remains separate and unchanged',
            'sources': identities, 'stats': stats,
            'integration_changes': record['integration_changes'], 'wpt_changes': changes, 'wpt_regressions': regressions,
            'individual_baseline_failures_reviewed': len(failed),
            'dependency_inventory': {'sha256': DEPENDENCIES_SHA, 'files': 396,
                                     'origin': 'New archive-and-overlay verified inventory, not original historical bytes'},
            'execution': {'started': launcher['started'], 'ended': launcher['ended'], 'runs': launcher['runs'],
                          'launcher_sha256': LAUNCHER_SHA, 'unchanged_driver_sha256': RUNNERS},
            'raw': raw, 'focus': focus,
            'scope': '23 identical DOM/CPU-renderer integration tests and 727 frozen WPT URLs; no full suite or sanitizer claim',
            'budget': '64 KiB per counter representation. Author affixes and aggregate generated content remain outside this budget.',
            'limits': final_review['limits'],
        }
        write_json(out / 'summary.json', summary)
        write_json(out / 'checkpoint.json', {
            'stage': 'counterbytes', 'sources': identities,
            'status': 'Fresh internal adjacent pair validated; ready for integration review; unmerged',
            'source_tree': record['source_trees']['blitz'],
            'baseline_tree_with_tests': record['baseline_tree_with_tests'],
            'production_candidate_tree': PRODUCTION, 'candidate_tree': record['candidate_tree'],
            'stylo_tree': record['source_trees']['stylo'], 'taffy_tree': record['source_trees']['taffy'],
            'patch': str(PATCH), 'patch_sha256': record['patch_sha256'],
            'test_source_sha256': record['test_source_sha256'], 'integration_tests': len(names),
            'validation': 'validation.json', 'summary': 'summary.json',
            'evidence': 'Fresh internal pair-1; summary.json and raw reports/logs in this directory',
            'dependency_files_sha256': DEPENDENCIES_SHA,
            'dependency_origin': 'New independently verified recovered source inventory',
            'activation': 'Add only counterbytes,4804b27416a867c544d0bab35a6cbc9d80fe770e to pending.csv; preserve other rows',
            'merged': False, 'dashboard_resolved': False,
        })
        write_csv(out / 'integration.csv', ['test', 'before', 'after'],
                  [[name, record['integration']['before'][name], record['integration']['after'][name]] for name in names])
        write_csv(out / 'changes.csv', ['stage', 'test', 'subtest', 'instance', 'before', 'after'], [])
        pages = stats['after']['pages']
        write_csv(out / 'stages.csv',
                  ['stage', 'patches', 'tree', 'stylo', 'taffy', 'focus', 'urls', 'passed', 'gained', 'lost',
                   'checks_gained', 'checks_lost', 'timeout', 'crash', 'skip', 'before', 'after'],
                  [['counter-bytes', 'counterbytes/0001-representation-bytes.patch', AFTER, STYLO, TAFFY,
                    'counterbytes', len(urls), pages.get('PASS', 0), 0, 0, 0, 0,
                    pages.get('TIMEOUT', 0), pages.get('CRASH', 0), pages.get('SKIP', 0),
                    stats['before']['digest'], stats['after']['digest']]])
        write_csv(out / 'pending-row.csv', ['stage', 'tree'], [['counterbytes', AFTER]])
        (out / 'README.md').write_text(
            '# Counter representation bytes: fresh internal evidence\n\n'
            f'Fresh paired run completed {launcher["ended"]}. The identical 23 integration tests changed '
            f'from {stats["before"]["integration"].get("ok", 0)} passing and {len(failed)} expected failures '
            'to 23 passing. Each baseline failure is reviewed in baseline-failure-review.json. '
            'All five DOM mutation/fresh-layout/CPU-paint cases completed on the candidate.\n\n'
            f'The identical 727-URL WPT focus has {pages.get("PASS", 0)} passing and '
            f'{pages.get("FAIL", 0)} failing pages on both sides. Named assertions: '
            f'{stats["after"]["named_assertions"].get("PASS", 0)} passing and '
            f'{stats["after"]["named_assertions"].get("FAIL", 0)} failing on each side. '
            'There are no status changes or regressions; existing failures remain failures. '
            'This covers the recorded active baseline, not a newer-main composition, full suite or sanitizer run.\n\n'
            'The 64 KiB limit applies to each representation. Authored prefixes/suffixes and aggregate '
            'generated content are outside it. Built-in configured fallback and ordinary marker affixes '
            'are exercised. Baseline named tests stop at their first assertion failure; all candidate tests complete.\n\n'
            'summary.json/checkpoint.json identify the patch, fixture and indexed trees. '
            'WPT run_info contains the upstream pin; archived binary hashes and separate runtime overlay patches '
            'identify these patched builds. The unchanged common/active drivers are included; observation/ '
            'contains the separate launcher and postprocessing scripts. No historical runtime outcome was imported. '
            'dependency-files.json is a newly verified 396-file archive/overlay inventory, not the original historical manifest.\n\n'
            'Two raw reports and six logs are gzip-compressed with mtime 0. Raw originals, four exact binaries, '
            'full rendered output trees, workspace sources, dependencies and WPT resources remain in the paths '
            'listed by binaries.json and archives/*/metadata.json. These large artifacts are referenced, not copied '
            'into this packet. WPT binaries embed private workspace paths; this is not a portable binary bundle.\n\n'
            'For integration, preserve existing pending.csv rows and add only pending-row.csv\'s counterbytes row. '
            'The packet includes the matching focus/counterbytes.txt.gz and normal stages/changes CSVs. '
            'No shared repository was edited and no dashboard finding was marked resolved. The fix remains unmerged.\n')
        write_json(out / 'artifacts.json', {
            'origin': 'Fresh internal pair-1 package; original raw evidence and archives preserved',
            'self_manifest_excluded': str(RESULT / 'artifacts.json'),
            'files': {str(path.relative_to(packet)): {'sha256': sha(path), 'bytes': path.stat().st_size}
                      for path in sorted(packet.rglob('*')) if path.is_file()},
            'retained_archive_manifest': launcher['archives'],
            'raw_originals': raw,
        })
        require(not destination.exists(), 'Packet destination appeared during verification')
        os.rename(packet, destination)
    print(json.dumps({'packet': str(destination), 'summary_sha256': sha(destination / RESULT / 'summary.json'),
                      'artifacts_sha256': sha(destination / RESULT / 'artifacts.json')}))


if __name__ == '__main__':
    main()
