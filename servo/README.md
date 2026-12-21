# Servo WPT experiments

[Running support table](results/progress.md) · [Scores by area](results/areas.csv) · [Source pins](pins.json) · [Browser runs](results/browsers.json)

The target is one more passing URL than Ladybird on the full shared WPT inventory. Start with the URLs that Chrome Stable and Safari Stable both pass. Within this group, try the ones Firefox Stable also passes first. The work queue uses the same ordering and scoring as Blitz.

## What counts

The pin includes all 128,648 URLs selected by the Servo WPT runner for testharness, reftest, crashtest, wdspec and test262. The public Servo and Ladybird reports contain exactly that set. Safari has the same URLs. Chrome and Firefox each have 762 more, which do not enter the comparison. Query variants count separately.

A passing URL requires a standalone `PASS`, or `OK` with at least one subtest and every subtest passing. Timeouts, errors, crashes, missing implementations and skips remain in the denominator. A focused pair never updates the full score. A lead in a single area or priority column does not meet the overall target.

The public nightly is a comparison point. The [Servo revision](https://github.com/servo/servo/tree/eeea6a92549526fd70a8550caf68e0695ec1256f) for local changes matches the Servo source used in the Blitz experiments. Compare local patches to an unpatched build of that same revision on the same machine.

## Reproduce the comparison

From the repository root, run these commands with Python 3.9 or newer.

```sh
python3 scripts/servo_score.py --check
python3 -m unittest discover -s tests
mkdir -p .runs
python3 scripts/servo_score.py --queue > .runs/servo-queue.txt
```

The [compressed reference](results/reference.tsv.gz) keeps the nightly status and each comparison browser’s pass flag per URL. The script verifies its SHA-256 and the sorted URL inventory before generating the tables. The inventory hash covers one URL including its leading slash and trailing newline per line. The queue omits tests that no stable browser passes. The full run retains them.

To rebuild the reference, download each `raw_results_url` in [browsers.json](results/browsers.json) to a directory as `servo.json`, `ladybird.json`, `chrome.json`, `safari.json` and `firefox.json`. The script accepts compressed or uncompressed reports, checks each uncompressed hash, browser version and WPT revision, and rejects duplicate or missing URLs.

```sh
python3 scripts/servo_score.py --import-reports .runs/servo-reports
python3 scripts/servo_score.py --check
```
