"""Synthetic runner checks only: these fixtures are not browser/WPT results."""
from contextlib import redirect_stdout
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import wpt_pair


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.out = Path(self.temporary.name)
        self.inventory = {url[1:]: {} for url in wpt_pair.SELECTION}

    def write_json(self, name, value):
        (self.out / name).write_text(json.dumps(value))

    def read_json(self, name):
        return json.loads((self.out / name).read_text())

    def write_pair(self, urls):
        selected = '\n'.join(urls) + '\n'
        (self.out / 'urls.txt').write_text(selected)
        record = {
            'selection': urls,
            'selection_sha256': hashlib.sha256(selected.encode()).hexdigest(),
            'valid_comparison_input': True,
            'wpt_postcheck_clean': True,
            'binary_postcheck': True,
            'media': 'dummy',
            'webrtc': 'rtc',
        }
        rows = [{'test': url, 'status': 'OK', 'subtests': [
            {'name': 'synthetic check', 'status': 'PASS', 'message': None}]} for url in urls]
        for variant in ['before', 'candidate']:
            self.write_json(f'{variant}-run.json', record)
            self.write_json(f'{variant}-report.json', {'results': rows})

    def compare(self):
        with redirect_stdout(io.StringIO()):
            wpt_pair.compare(self.out, self.inventory)
        return self.read_json('comparison.json')

    def test_default_selection_matches_frozen_before_bytes(self):
        urls = wpt_pair.selected_urls(None, self.inventory)
        selected = ('\n'.join(urls) + '\n').encode()
        frozen = wpt_pair.ROOT / 'servo/results/close-lifecycle/wpt/urls.txt'
        self.assertEqual(selected, frozen.read_bytes())
        self.assertEqual(len(urls), 20)
        self.assertEqual(hashlib.sha256(selected).hexdigest(),
                         '9c146661f726644e0f879ffe53add39ea491f57fe0fd396a9e4fff7813c00ca6')

    def test_custom_selection_preserves_order_and_every_named_subtest(self):
        urls = [wpt_pair.SELECTION[11], wpt_pair.SELECTION[4]]
        self.write_pair(urls)
        self.assertEqual(wpt_pair.selected_urls(self.out / 'urls.txt', self.inventory), urls)
        before = self.read_json('before-report.json')
        before['results'][0]['subtests'].append(
            {'name': 'removed named case', 'status': 'TIMEOUT', 'message': 'before detail'})
        candidate = self.read_json('candidate-report.json')
        candidate['results'][0]['subtests'].append(
            {'name': 'new named case', 'status': 'FAIL', 'message': 'after detail'})
        self.write_json('before-report.json', before)
        self.write_json('candidate-report.json', candidate)
        result = self.compare()
        self.assertEqual([row['test'] for row in result['page_comparison']], urls)
        self.assertIsNone(result['all_original_close_pages_pass'])
        cases = {row['name']: row for row in result['subtest_comparison']
                 if row['test'] == urls[0]}
        self.assertEqual(set(cases), {'synthetic check', 'removed named case', 'new named case'})
        self.assertEqual(cases['removed named case']['before']['message'], 'before detail')
        self.assertIsNone(cases['removed named case']['after'])
        self.assertIsNone(cases['new named case']['before'])
        self.assertEqual(cases['new named case']['after']['message'], 'after detail')

    def test_original_close_summary_requires_all_four_selected_pages(self):
        self.write_pair(wpt_pair.SELECTION[:4])
        self.assertTrue(self.compare()['all_original_close_pages_pass'])
        candidate = self.read_json('candidate-report.json')
        candidate['results'][-1]['subtests'][0]['status'] = 'NOTRUN'
        self.write_json('candidate-report.json', candidate)
        self.assertFalse(self.compare()['all_original_close_pages_pass'])
        self.write_pair(wpt_pair.SELECTION[:4])
        before = self.read_json('before-report.json')
        before['results'][0]['subtests'].append(
            {'name': 'missing named case', 'status': 'NOTRUN'})
        self.write_json('before-report.json', before)
        self.assertFalse(self.compare()['all_original_close_pages_pass'])

    def test_empty_duplicate_and_outside_inventory_selections_are_rejected(self):
        cases = [([], 'empty'),
                 ([wpt_pair.SELECTION[0]] * 2, 'Duplicate'),
                 (['/not-in-the-pinned-inventory.html'], 'outside pinned inventory'),
                 ([wpt_pair.SELECTION[0][1:]], 'outside pinned inventory')]
        for urls, error in cases:
            with self.subTest(urls=urls):
                path = self.out / 'urls.txt'
                path.write_text('\n'.join(urls))
                with self.assertRaisesRegex(ValueError, error):
                    wpt_pair.selected_urls(path, self.inventory)

    def test_both_record_hashes_are_checked_against_persisted_selection(self):
        for changed in [('before',), ('candidate',), ('before', 'candidate')]:
            with self.subTest(changed=changed):
                self.write_pair(wpt_pair.SELECTION[:1])
                for variant in changed:
                    record = self.read_json(f'{variant}-run.json')
                    record['selection_sha256'] = '0' * 64
                    self.write_json(f'{variant}-run.json', record)
                with self.assertRaisesRegex(ValueError, 'Selection hash differs'):
                    self.compare()
        self.write_pair(wpt_pair.SELECTION[:1])
        (self.out / 'urls.txt').write_text(wpt_pair.SELECTION[1] + '\n')
        with self.assertRaisesRegex(ValueError, 'Selection hash differs'):
            self.compare()

    def test_recorded_selection_must_match_even_when_hash_matches(self):
        self.write_pair(wpt_pair.SELECTION[:1])
        record = self.read_json('candidate-run.json')
        record['selection'] = wpt_pair.SELECTION[1:2]
        self.write_json('candidate-run.json', record)
        with self.assertRaisesRegex(ValueError, 'Recorded selection differs'):
            self.compare()

    def test_missing_extra_and_duplicate_pages_are_rejected_on_either_side(self):
        for variant in ['before', 'candidate']:
            for change in ['missing', 'extra', 'duplicate']:
                with self.subTest(variant=variant, change=change):
                    self.write_pair(wpt_pair.SELECTION[:2])
                    report = self.read_json(f'{variant}-report.json')
                    if change == 'missing':
                        report['results'].pop()
                    else:
                        extra = copy.deepcopy(report['results'][0])
                        if change == 'extra':
                            extra['test'] = wpt_pair.SELECTION[2]
                        report['results'].append(extra)
                    self.write_json(f'{variant}-report.json', report)
                    with self.assertRaisesRegex(ValueError, 'Selection incomplete|Duplicate page'):
                        self.compare()

    def test_duplicate_subtest_names_are_rejected(self):
        self.write_pair(wpt_pair.SELECTION[:1])
        report = self.read_json('candidate-report.json')
        report['results'][0]['subtests'] *= 2
        self.write_json('candidate-report.json', report)
        with self.assertRaisesRegex(ValueError, 'Duplicate subtest names'):
            self.compare()


if __name__ == '__main__':
    unittest.main()
