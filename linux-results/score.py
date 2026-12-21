"""Audit Acid3 wptreport.json files without modifying WPT."""
import sys
import json
import hashlib
import csv
import argparse
from pathlib import Path

NUMBERED = '/acid/acid3/numbered-tests.html'
VISUAL = '/acid/acid3/test.html'
REFERENCE = '/acid/acid3/reference.sub.html'
PIN = 'c154e12b61df783fb65da501f1b414c4a35db3bb'


def check(report, sha, run):
    info = report['run_info']
    if info['product'] != 'servo' or info['revision'] != PIN:
        raise ValueError('Servo product and pinned WPT revision required')
    if len(sha) != 64 or not all(x in '0123456789abcdef' for x in sha):
        raise ValueError('binary SHA-256 required')
    def row(path):
        found = [item for item in report['results'] if item['test'] == path]
        if len(found) != 1:
            raise ValueError(f'{path} has {len(found)} rows, expected one')
        return found[0]
    numbered = row(NUMBERED)
    visual = row(VISUAL)
    items = numbered['subtests']
    if numbered['status'] != 'OK' or len(items) != 100 or {t['name'] for t in items} != {f'Test {i}' for i in range(100)}:
        raise ValueError('expected a complete successful harness, exactly Test 0 to Test 99')
    if visual['status'] not in ('PASS', 'FAIL'):
        raise ValueError('visual test did not finish')
    failed = sorted(int(t['name'].split()[1]) for t in items if t['status'] != 'PASS')
    shots = visual.get('screenshots') or {}
    return dict(run=run, os=info['os'], stage=info['browser_version'], binary_sha256=sha,
                start=report['time_start'], end=report['time_end'],
                numbered_passed=100-len(failed), failed=' '.join(map(str,failed)), visual=visual['status'],
                actual=shots.get(VISUAL, ''), reference=shots.get(REFERENCE, ''))


def certify(rows):
    if len(rows) < 2 or any(r['numbered_passed'] != 100 for r in rows):
        raise ValueError('each of two or more invocations must pass every numbered subtest')
    if len({(r['os'],r['stage'],r['binary_sha256']) for r in rows}) != 1:
        raise ValueError('all confirmations must use the identical platform and binary')
    ordered = sorted(rows, key=lambda r:r['start'])
    if any(a['start'] >= a['end'] for a in ordered) or any(a['end'] > b['start'] for a,b in zip(ordered,ordered[1:])):
        raise ValueError('expected distinct sequential invocations')
    return 'Numbered tests confirmed on ' + rows[0]['binary_sha256']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-perfect-pair', action='store_true')
    parser.add_argument('--out', type=Path)
    parser.add_argument('inputs', nargs='+', help='WPT report with .json extension and accompanying .sha256 file')
    args = parser.parse_args()
    results = []
    for name in args.inputs:
        path=Path(name)
        report=json.loads(path.read_bytes())
        sha=path.with_suffix('.sha256').read_text().split()[0]
        r=check(report,sha,path.stem)
        results.append(r)
        print(path.stem,r['stage'],str(r['numbered_passed'])+'/100','remaining',r['failed'] or 'none','visual',r['visual'],r['actual'])
    if args.require_perfect_pair:
        print(certify(results))
    if args.out:
        with args.out.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(results[0]))
            w.writeheader()
            w.writerows(results)


if __name__ == '__main__':
    main()
