"""Run identical bounded layout fixtures against explicit baseline/candidate binaries."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
from servo_browser import Browser


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--disable-balance', action='store_true',
                        help='Check the feature preference disables balancing')
    args = parser.parse_args()
    fixture = Path(__file__).with_name('integration.html')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    enabled = not args.disable_balance
    record = {'binary_sha256': digest(args.binary), 'fixture_sha256': digest(fixture),
              'preference': {'layout_css_text_wrap_style_enabled': enabled},
              'scope': 'Geometry/invalidation; no performance assertions.'}
    with Browser(args.binary.resolve(),
                 args=['--pref=layout_css_text_wrap_style_enabled=' + str(enabled).lower()],
                 log=args.output.with_suffix('.log')) as browser:
        browser.call('POST', '/url', {'url': fixture.as_uri()}, timeout=60)
        record['result'] = browser.run('return window.__result', timeout=60)
    result = record['result']
    valid = (result and result['supported'] == enabled and
                        len(result['results']) == 31 and
                        all(row['matches'] for row in result['results']))
    if valid and enabled:
        valid = all(row.get('improves', True) for row in result['results'])
    elif valid:
        valid = all(row['changed']['style']['wrap'] != 'balance'
                    for row in result['results'])
    record['status'] = 'PASS' if valid else 'FAIL'
    args.output.write_text(json.dumps(record, indent=2) + '\n')
    rows = (result or {}).get('results', [])
    print(json.dumps({'status': record['status'], 'case_count': len(rows),
                      'failed_cases': [row['name'] for row in rows if not row['matches'] or
                                       (enabled and not row.get('improves', True))]}))
    return record['status'] != 'PASS'


if __name__ == '__main__':
    sys.exit(main())
