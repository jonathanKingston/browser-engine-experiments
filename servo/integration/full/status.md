# Checked Linux shards

Integrated coverage is **128,648 / 128,648** URLs. The matching Linux baseline covers **64,232** URLs.
See the [run plan](README.md), [hashes and counts](checked.json), [provisional priorities](priority.tsv) and [repeat selection](repeats.txt).
Only finished, inventory-checked reports appear here.

| Stage | Shard | URLs | Pass | Fail | OK with incomplete or failing assertions | Error | Timeout | Skip | Crash | Failed precondition | Panic lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| zerometrics | 1 | 21,385 | 16,545 | 1,346 | 2,719 | 419 | 290 | 63 | 3 | 0 | 0 |
| clampbutton | 1 | 21,385 | 16,528 | 1,357 | 2,714 | 419 | 301 | 63 | 3 | 0 | 0 |
| zerometrics | 2 | 21,334 | 16,520 | 1,354 | 2,699 | 406 | 305 | 50 | 0 | 0 | 0 |
| clampbutton | 2 | 21,334 | 16,491 | 1,372 | 2,697 | 406 | 316 | 50 | 2 | 0 | 1 |
| zerometrics | 3 | 21,513 | 16,715 | 1,329 | 2,656 | 439 | 320 | 49 | 5 | 0 | 1 |
| clampbutton | 3 | 21,513 | 16,693 | 1,343 | 2,655 | 440 | 330 | 49 | 3 | 0 | 0 |
| zerometrics | 4 | 21,619 | 16,812 | 1,317 | 2,668 | 438 | 325 | 56 | 2 | 1 | 0 |
| zerometrics | 5 | 21,582 | 16,728 | 1,336 | 2,731 | 443 | 288 | 53 | 3 | 0 | 0 |
| zerometrics | 6 | 21,215 | 16,353 | 1,344 | 2,703 | 451 | 313 | 48 | 3 | 0 | 0 |

**zerometrics** passed 99,673 of 128,648 URLs (77.48%). Skips are included in the denominator. See the [normalized report](zerometrics.json.xz) and [checksums](zerometrics.json).

## Matched 12-worker comparisons

Across 64,232 paired URLs there were 79 gains and 11 losses, net +68.
Assertions gained 566 passes and lost 200. 230 were missing.
See the [matched ledger](regressions.tsv) for each loss and severe change.

## Early warnings

The earlier focused baseline used four workers. These figures screen for losses before the matching 12-worker results arrive. They do not enter the full comparison.

| Shard | Overlap | URL gains | URL losses | Assertion gains | Assertion losses | Missing assertions |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 557 | 15 | 0 | 37 | 0 | 0 |
| 2 | 508 | 17 | 0 | 75 | 3 | 0 |
| 3 | 534 | 16 | 0 | 47 | 10 | 12 |
| 4 | 512 | 9 | 1 | 16 | 1 | 0 |
| 5 | 542 | 18 | 1 | 62 | 22 | 22 |
| 6 | 514 | 8 | 0 | 23 | 0 | 0 |

The local observations ledger retains every unpaired severe result. Integration owns the priority list. Three fresh paired attempts are queued behind the full runs. Per-shard history stays intact when a matched result arrives.
