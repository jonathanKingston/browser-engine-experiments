"""Check adapter exit status without launching a browser or running layout."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ADAPTER = Path(__file__).with_name('run_corpus.py')
STUB = '''\
import os
from pathlib import Path
import sys

def process_flags(binary):
    return []

def run(binary, html, timeout):
    outcome = 'DIFF' if os.environ['TEST_CORPUS_MODE'] == 'diff' and html == 'case-a' else 'OK'
    return outcome, None if outcome == 'OK' else 'stale layout', ''

def main():
    paths = sys.argv[sys.argv.index('--replay') + 1:]
    mode = os.environ['TEST_CORPUS_MODE']
    if mode == 'missing':
        paths = paths[:1]
    elif mode == 'duplicate':
        paths = [paths[0], *paths]
    binary = Path(sys.argv[sys.argv.index('--binary') + 1])
    for path in paths:
        run(binary, Path(path).read_text(), 1)
'''


class AdapterExitTests(unittest.TestCase):
    def replay(self, mode):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            scripts = root / 'scripts'
            scripts.mkdir()
            stub = scripts / 'servo_fuzz.py'
            stub.write_text(STUB)
            binary = root / 'unused-servo'
            binary.write_text('The stub never executes this file.\n')
            cases = []
            for name in ('case-a', 'case-b'):
                page = root / (name + '.html')
                page.write_text(name)
                cases.append({'name': name, 'path': page.name,
                              'sha256': hashlib.sha256(page.read_bytes()).hexdigest(),
                              'category': 'generic-layout'})
            corpus = root / 'corpus.json'
            corpus.write_text(json.dumps({
                'cases': cases, 'timeout_seconds': 1,
                'preference': 'layout_css_text_wrap_style_enabled=true',
                'servo_fuzz_sha256': hashlib.sha256(stub.read_bytes()).hexdigest(),
            }))
            output = root / 'results'
            result = subprocess.run(
                [sys.executable, str(ADAPTER), '--binary', str(binary), '--label', mode,
                 '--experiment-repo', str(root), '--corpus', str(corpus), '--out', str(output)],
                env={**os.environ, 'TEST_CORPUS_MODE': mode, 'PYTHONDONTWRITEBYTECODE': '1'},
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            self.assertTrue((output / 'summary.json').is_file(), result.stderr)
            return result.returncode, json.loads((output / 'summary.json').read_text())

    def test_all_cases_ok_returns_zero(self):
        code, summary = self.replay('ok')
        self.assertEqual(code, 0)
        self.assertEqual(summary['status'], 'PASS')
        self.assertEqual(summary['coverage'], {'expected_cases': 2, 'missing': [], 'duplicates': []})

    def test_layout_difference_returns_nonzero(self):
        code, summary = self.replay('diff')
        self.assertNotEqual(code, 0)
        self.assertEqual(summary['status'], 'FAIL')
        self.assertEqual([row['name'] for row in summary['failures']], ['case-a'])

    def test_missing_case_returns_nonzero(self):
        code, summary = self.replay('missing')
        self.assertNotEqual(code, 0)
        self.assertEqual(summary['coverage']['missing'], ['case-b'])

    def test_duplicate_case_returns_nonzero(self):
        code, summary = self.replay('duplicate')
        self.assertNotEqual(code, 0)
        self.assertEqual(summary['coverage']['duplicates'], [{'name': 'case-a', 'count': 2}])


if __name__ == '__main__':
    unittest.main()
