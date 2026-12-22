"""Replay the open-PR Blitz combination without relabelling historical measurements."""
import argparse
import csv
from pathlib import Path

from replay_parity import RESULTS, apply_step, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='new work directory')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True)
    replay(out, 'panics', focused=False, full=False)
    with (RESULTS / 'followups/integration-stages.csv').open() as stream:
        for step in csv.DictReader(stream):
            apply_step(out / 'blitz', step)
            print('followups-' + step['stage'], step['tree'], flush=True)


if __name__ == '__main__':
    main()
