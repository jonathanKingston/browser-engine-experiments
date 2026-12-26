"""Run the frozen balance relayout and preference-on WPT controls on saved builds."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path('/Volumes/DockDisk/browser-engine-experiments/.runs/security-fixes/integration')
SOURCE = ROOT.parent / 'integration-review/combined-index'
FROZEN = ROOT.parent / 'integration-review/frozen-v5'
BUILD = Path('/Volumes/DockDisk/browser-engine-experiments/.runs/remote-close-fix/build')
OUT = Path(__file__).resolve().parent / 'balance-controls'
PYTHON = '/Users/jonathankingston/.local/bin/python3.11'
WPT = Path('/Volumes/DockDisk/browser-engine-experiments/.cache/wpt-full-c154e12b61df783fb65da501f1b414c4a35db3bb')
WPT_PYTHON = '/Users/jonathankingston/.codex/worktrees/fef6/browser-engine-experiments/.runs/remote-close/build/workspace/servo/.venv/bin/python'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def require(value, message):
    if not value:
        raise ValueError(message)


def wpt_launch():
    # The unchanged balance adapter acquires the lock exactly once. This hook
    # checks listeners only after that acquisition and before its normal main.
    sys.path.insert(0, str(ROOT / 'scripts'))
    import servo_wpt
    lifecycle = module('lifecycle_ports', ROOT / 'servo/bench/close-lifecycle/wpt_pair.py')
    original = servo_wpt.main
    def checked_main():
        lifecycle.wait_for_ports()
        return original()
    servo_wpt.main = checked_main
    adapter = ROOT / 'servo/bench/balancework/wpt.py'
    sys.argv = [str(adapter), *sys.argv[2:]]
    runpy.run_path(str(adapter), run_name='__main__')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['csp-reporting', 'balance'])
    parser.add_argument('kind', choices=['relayout', 'wpt'])
    args = parser.parse_args()
    run = module('security_custom', ROOT / 'servo/bench/security-fixes/run.py')
    record_path = BUILD / (args.stage + '-build.json')
    build, binary, resources = run.verify_build(SimpleNamespace(record=record_path, source_repo=SOURCE, resources=None))
    require(build['source_trees'] == read(FROZEN / ('trees-' + args.stage + '.json')), 'Source differs from frozen stage')
    directory = OUT / args.stage / 'wpt-supported'
    require(not directory.exists(), 'Output must be fresh')
    directory.mkdir(parents=True)
    shutil.copyfile(record_path, directory / 'build-record.json')
    write(directory / 'resources-verification.json', resources)
    inputs = [Path(__file__), ROOT / 'servo/bench/security-fixes/run.py']
    if args.kind == 'relayout':
        runner = ROOT / 'servo/bench/balancework/relayout/run_corpus.py'
        corpus_path = runner.with_name('corpus.json')
        corpus = read(corpus_path)
        require(len(corpus['cases']) == 16, 'Wrong relayout selection')
        inputs += [runner, corpus_path, ROOT / 'scripts/servo_fuzz.py']
        for case in corpus['cases']:
            path = corpus_path.parent / case['path']
            require(digest(path) == case['sha256'], 'Changed corpus case: ' + case['name'])
            inputs.append(path)
        command = [PYTHON, str(runner), '--binary', str(binary), '--label', args.stage,
                   '--experiment-repo', str(ROOT), '--corpus', str(corpus_path), '--out', str(directory / 'run')]
    else:
        runner = ROOT / 'servo/bench/balancework/wpt.py'
        lifecycle = ROOT / 'servo/bench/close-lifecycle/wpt_pair.py'
        selection = ROOT / 'servo/bench/balancework/wpt-supported-urls.txt'
        urls = [line.strip() for line in selection.read_text().splitlines() if line.strip()]
        require(len(urls) == 42 and len(set(urls)) == 42, 'Wrong balance WPT selection')
        inputs += [runner, lifecycle, ROOT / 'scripts/servo_wpt.py', selection]
        command = [PYTHON, str(lifecycle), 'before', '--record', str(record_path), '--out', str(directory / 'prepared'),
                   '--selection', str(selection), '--source-repo', str(SOURCE), '--stage', 'quietprocessexit',
                   '--python', WPT_PYTHON, '--prepare-only']
        subprocess.run(command, cwd=ROOT, check=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        prepared = read(directory / 'prepared/before-prepared.json')
        command = [WPT_PYTHON, str(Path(__file__)), 'wpt-launch', *prepared['command'][2:]]
    provenance = {'stage': args.stage, 'kind': args.kind, 'scope': 'Supplemental balance-enabled control; excluded from default focused metadata',
                  'build_record': str(record_path), 'build_record_sha256': digest(record_path),
                  'binary': str(binary), 'binary_sha256': build['binary_sha256'], 'source_trees': build['source_trees'],
                  'preference': {'layout_css_text_wrap_style_enabled': True}, 'command': command,
                  'inputs_sha256': {str(path): digest(path) for path in inputs}, 'started_at_unix': time.time()}
    if args.kind == 'wpt':
        provenance['wpt_preparation'] = prepared
        provenance['lock'] = 'Original balancework/wpt.py holds /tmp/browser-engine-experiments-security-wpt.lock; listener check inside main after acquisition'
        provenance['wpt_tree_before'] = subprocess.check_output(['git', '-C', str(WPT), 'write-tree'], text=True).strip()
    write(directory / 'provenance.json', provenance)
    with (directory / 'runner.log').open('wb') as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'UV_OFFLINE': 'true'})
    provenance['exit_code'] = result.returncode
    provenance['finished_at_unix'] = time.time()
    provenance['binary_postcheck'] = digest(binary) == build['binary_sha256']
    provenance['inputs_postcheck'] = all(digest(Path(p)) == value for p, value in provenance['inputs_sha256'].items())
    provenance['resources_postcheck'] = run.verify_build(SimpleNamespace(record=record_path, source_repo=SOURCE, resources=None))[2]['files'] == resources['files']
    if args.kind == 'relayout':
        summary = read(directory / 'run/summary.json')
        provenance['summary_sha256'] = digest(directory / 'run/summary.json')
        provenance['complete'] = summary['completed_cases'] == 16 and not summary['coverage']['missing'] and not summary['coverage']['duplicates']
        provenance['status'] = summary['status']
    else:
        report = directory / 'prepared/before-report.json'
        data = read(report)
        require({row['test'] for row in data['results']} == set(urls) and len(data['results']) == 42, 'Incomplete WPT results')
        prefs_path = directory / 'prepared/before/servo/resources/wpt-prefs.json'
        actual_prefs = read(prefs_path)
        original_prefs = json.loads(subprocess.check_output(['git', '-C', str(SOURCE), 'show', build['source_trees']['servo'] + ':resources/wpt-prefs.json']))
        require(actual_prefs == {**original_prefs, 'layout_css_text_wrap_style_enabled': True}, 'Unexpected preference change')
        provenance['actual_prefs_sha256'] = digest(prefs_path)
        provenance['report_sha256'] = digest(report)
        provenance['wpt_tree_after'] = subprocess.check_output(['git', '-C', str(WPT), 'write-tree'], text=True).strip()
        provenance['wpt_postcheck_clean'] = not subprocess.check_output(['git', '-C', str(WPT), 'status', '--porcelain'])
        log_text = (directory / 'runner.log').read_text(errors='replace')
        provenance['complete'] = not any(text in log_text for text in ['Address already in use', 'Failed to start HTTP server', 'Failed to start websocket server', 'Operation not permitted'])
        provenance['status'] = 'completed with raw outcomes'
    write(directory / 'provenance.json', provenance)
    require(provenance['complete'] and provenance['binary_postcheck'] and provenance['inputs_postcheck'] and provenance['resources_postcheck'], 'Incomplete or changed run inputs')
    if args.kind == 'wpt':
        require(provenance['wpt_postcheck_clean'] and provenance['wpt_tree_before'] == provenance['wpt_tree_after'], 'WPT corpus changed')
    print(json.dumps({key: provenance[key] for key in ['stage', 'kind', 'exit_code', 'status', 'complete']}))
    return result.returncode


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'wpt-launch':
        wpt_launch()
    else:
        raise SystemExit(main())
