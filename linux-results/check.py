"""Confirm the Linux reports and image hashes without launching Servo."""
import csv
import gzip
import hashlib
import json
from pathlib import Path

from score import check, certify, PIN

root = Path(__file__).resolve().parent

def read(name):
    return json.loads((root / name).read_bytes())

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def main():
    for line in (root / 'SHA256SUMS').read_text().splitlines():
        expected, name = line.split('  ', 1)
        assert sha256((root / name).read_bytes()) == expected, name
    identity = read('identities/acid566.json')
    summary = read('pair/summary.json')
    digest = identity['binary_sha256']
    assert summary['sources'] == identity['stages'][-1]['trees']
    assert digest == summary['binary_sha256']
    assert identity['wpt'] == summary['wpt'] == PIN
    rows = []
    for i, name in enumerate(['first', 'second']):
        path = root / 'pair' / (name + '.json')
        assert path.with_suffix('.sha256').read_text().split()[0] == digest
        assert sha256(path.read_bytes()) == summary['runs'][i]['report_sha256']
        report = read(path)
        assert len(report['results']) == 2
        row = check(report, digest, name)
        assert row['os'] == 'linux'
        for item, fname in [('actual','acid3.png'), ('reference','acid3-ref.png')]:
            data = (root / 'wpt' / fname).read_bytes()
            assert 'sha1:' + hashlib.sha1(data).hexdigest() == row[item]
        rows.append(row)
    print(certify(rows))
    inventories = []
    for tag, count, points in [('acid566base',429,92), ('acid566child',21,96),
                               ('acid566docs',21,98), ('acid566',429,100)]:
        stage = read('identities/' + tag + '.json')
        assert stage['wpt'] == PIN and stage['resources'] == identity['resources']
        assert identity['stages'][:len(stage['stages'])] == stage['stages']
        data = json.loads(gzip.decompress((root / 'controls' / (tag + '.json.gz')).read_bytes()))
        row = check(data, stage['binary_sha256'], tag)
        assert row['numbered_passed'] == points and row['stage'] == stage['stage']
        inv = [t['test'].lstrip('/') for t in data['results']]
        assert len(set(inv)) == count == len(inv)
        inventories.append(set(inv))
    assert inventories[0] == inventories[-1] and inventories[1] == inventories[2]
    with (root / 'coverage.csv').open() as fp:
        pages = list(csv.DictReader(fp))
    assert {r['url'] for r in pages} == inventories[0] and len(pages) == 429
    gains = [r for r in pages if r['historyobjects'] != 'PASS' and r['zerometrics'] == 'PASS']
    losses = [r for r in pages if r['historyobjects'] == 'PASS' and r['zerometrics'] != 'PASS']
    assert len(gains) == 19 and not losses
    assert all(r['peer group'] in {'CSF', 'CF'} for r in gains)
    assert sum(r['peer group'] == 'CSF' for r in gains) == 13
    print('Matched 429 pages with 19 gains and no losses.')
    try:
        from PIL import Image
    except ImportError:
        print('Install Pillow to recount image differences.')
        return
    for folder, count in [('wpt',635), ('default',1021)]:
        a, b = [Image.open(root / folder / name).convert('RGBA') for name in ('acid3.png','acid3-ref.png')]
        assert a.size == b.size == (800,600)
        delta = sum(a.getpixel((x,y)) != b.getpixel((x,y)) for x in range(800) for y in range(600))
        assert read(folder + '/comparison.json')['different_pixels'] == delta == count
        print(folder, delta, 'differing pixels')

if __name__ == '__main__':
    main()
