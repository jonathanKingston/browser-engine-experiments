# Browser engine experiments

We test small patches to [Servo](servo/patches) and [Blitz](blitz/patches) against the [Web Platform Tests (WPT)](https://github.com/web-platform-tests/wpt). The results show which tests gained or lost a pass and help us decide when to drop a patch.

## Results

| What to compare | Servo | Blitz |
|---|---|---|
| Full WPT runs | [128,648 URLs](servo/results/progress.md) | [68,026 reported URLs](blitz/results/parity/progress.md) |
| Support by feature | [Servo by area](servo/results/areas.csv) | [Blitz by area](blitz/results/parity/areas.csv) |
| Patches and regressions | [Patch notes](servo/README.md#patch-series) · [Focused comparisons](servo/results/focused.md) | [Patch batches](blitz/results/parity/README.md#patch-batches) · [Individual losses](blitz/results/parity/losses.csv) |

Servo and Blitz run different sets of tests. Each full run scores one engine on a fixed set of URLs and highlights the ones Chrome and Safari both pass. Chrome, Safari, Firefox and Ladybird results on the same URLs appear alongside. Focused runs track individual assertions and leave the full scores unchanged.

The [shared comparison](blitz/results/servo.md) tracks Servo’s progress on 2,267 URLs that Blitz, Chrome and Safari passed and Servo nightly missed.

## Explore the patches

* Compare **CSS anchor positioning** in [Servo](servo/README.md#positioning-regression-checks) and [Blitz](blitz/results/parity/positioning/README.md), or see how Servo measures [the cost of resizing a grid](servo/README.md#grid-measurement-cost).
* Blitz’s **Canvas 2D** patches gained 1,538 passing URLs and lost 379 [visual matches](blitz/results/parity/canvaspaths/README.md#visual-changes). In 236 of those losses, only the reference image changed.
* Follow **crash fixes** in [Servo’s documents and workers](servo/README.md#document-and-worker-lifetimes) and [Blitz’s event handling and image loading](blitz/results/crashes/README.md). Some tests passed once they stopped crashing. Others exposed failing assertions.

## Reproduce a result

From the repository root, use Python 3.9 or newer to check the saved results offline.

```sh
python3 -m unittest discover -s tests
python3 scripts/servo_score.py --check
python3 scripts/parity.py --check
```

To build and test a change, follow the [Servo replay](servo/README.md#replay-a-patch) or the [combined Blitz replay](blitz/results/parity/README.md#reproduce). Servo’s [patch order](servo/pins.json) includes its Stylo and Taffy changes. Blitz keeps [Stylo](stylo/patches) and [Taffy](taffy/patches) patches separately.

By default, `python3 scripts/run.py` tests the [Blitz table series](blitz/results/tables/README.md) on affected files and regression controls.

Run the same tests before and after each patch. Check for lost assertions even in files that still fail. Shrink or drop a patch when upstream covers its behavior.

## License

The scripts, documentation and results in this repository use the [MIT License](LICENSE). Each patch keeps the license of the files it changes. A notice inside a patch takes precedence.

* Patches to Servo and [Stylo](stylo/patches), including the `*-stylo.patch` files in the [Servo series](servo/patches), change files under the [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/).
* Patches to [Taffy](taffy/patches), including the `*-taffy.patch` files in the Servo series, use Taffy’s MIT License.
* [Blitz patches](blitz/patches) use MIT OR Apache-2.0, like Blitz itself. The table patches `0001-servo-columns`, `0002-collapsed-borders`, `0003-servo-rows` and `0004-anonymous-tables` add files derived from Servo. Those files keep their MPL 2.0 notices.
