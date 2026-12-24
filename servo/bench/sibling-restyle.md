# Sibling selector restyling

Compare two or three prebuilt Servo executables offline with Python 3.9 or newer.
From the repository root, give each run a fresh output directory. Bare names
resolve under `.runs/servo-current/servo/target/release/`. Here the names refer
to locally saved builds before the subtree fix, with the fix, and with the
optimization. The script does not build or download Servo.

```sh
python3 servo/bench/sibling-restyle.py --out .runs/sibling-1 --reps 36 nthof siblingsubtree siblingmatch
python3 servo/bench/sibling-restyle.py --replay .runs/sibling-1 --reveal
```

To use another checkout, set Servo's working directory and give executable
paths relative to your shell or absolute paths.

```sh
python3 servo/bench/sibling-restyle.py --cwd /path/to/servo --out .runs/sibling-2 ./before ./after
```

The first report uses random build letters. `--reveal` shows names in argument
order. Keep the recorded HTML, plan, build identities and compressed logs
together. Replaying checks the bundled HTML digest and reads the logs without
starting Servo.

## What the numbers mean

The [page](sibling-restyle.html) starts with 80 siblings. Each timed block
normally inserts and removes one sibling eight times, reading all 80 original
targets' computed colors after each change. The runner checks each target in
order, including initial and warm-up reads. A shifted set of green targets can
have the same count. Any wrong color excludes that build's comparisons for
the case.

- `all-desc` prepends before `div:nth-child(n) i`. `:nth-child(n)` matches
  every index, so every target stays green whatever is inserted. From stage
  491 `siblingmatch`, such a selector matches without recording a dependency,
  so the time for this case shows the cost of skipping a selector that cannot
  change. It does not measure the narrower restyle. Use `quarter-desc` for
  that.
- `quarter-direct` and `quarter-desc` prepend before `div:nth-child(4n+1)`
  and read the affected divs or their i descendants.
- Controls cover bare children, a plain selector, appending, text insertion,
  reads without mutation, reverse indices and adjacent siblings.

Use a quiet machine. Each matched round starts a fresh headless process per
build with one layout thread and one Rayon thread. The builds share case order
within a round. Case positions rotate across rounds, and every six rounds
cover all six build orders for three builds. Two builds alternate in reversed
pairs. The default 36 rounds use seed 5401.

Each process discards two warm-up blocks per case and reports the median of
three measured blocks. The table shows the median milliseconds for each
build, then the median of `100 × (second / first − 1)` across matched rounds.
A positive value means slower. The 95% percentile intervals resample whole
pairs 10,000 times. They are exploratory and unadjusted for multiple cases.
Fewer than eight rounds give a smoke check without intervals.
