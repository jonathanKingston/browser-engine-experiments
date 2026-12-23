# Flaky results

The rate wanted is the share of WPT pages whose result changes between runs of the same build. A page's result is its status in the full runs, so `OK` means that an assertion failed.

**Status: the repeated runs of this series are not done yet.** The figures below come from wpt.fyi and from results that were already saved.

## Rates on wpt.fyi

wpt.fyi runs each browser about once a day, and often runs one version several times. [`servo_flaky.py`](../../scripts/servo_flaky.py) compares four runs of one version of each browser. The runs use different WPT revisions, so it leaves out pages in a directory where a file changed. A change to a shared file elsewhere can still count as a flip.

| Browser | Pages | Changed in four runs | 95% interval | Without test262 | Two runs differ |
|---|---:|---:|---:|---:|---:|
| Upstream Servo `e6a7c8e27` | 114,323 | 96 (0.084%) | 0.069%–0.103% | 0.156% | 0.046% |
| Chrome 159.0.8154.112 | 114,972 | 109 (0.095%) | 0.079%–0.114% | 0.125% | 0.051% |
| Safari 27.3 | 114,323 | 113 (0.099%) | 0.082%–0.119% | 0.186% | 0.052% |
| Firefox 162.0 | 111,304 | 48 (0.043%) | 0.033%–0.057% | 0.080% | 0.024% |

More runs find more pages, so compare figures only for the same number of runs. "Two runs differ" is the average over all pairs. The interval covers which pages were run, not a different day or machine. The Servo build is a nightly, not the pin.

In upstream Servo, 43 of the 96 pages are WebDriver tests, 20 are in `html` and seven in `IndexedDB`. The most common changes are `OK` and `PASS` (53 pages), `OK` and `TIMEOUT` (12) and `PASS` and `TIMEOUT` (10). Nine pages crash in some runs.

The Firefox run at WPT `5cb9e79244` has only 41,490 results, so the run at `c154e12b61` replaces it.

## What the saved results can say

No stage has two saved full runs. The [combined report](../results/combined/pending.json.xz) comes closest. It compares stage 1210 with the same stage and 63 patches, then runs the 517 changed pages twice more on both builds. Of the 458 pages that changed status, 442 were steady on both builds. The other 16 are 0.012% of 128,648 pages. That is a lower bound for one pair of runs on macOS: a page that flipped the same way each time counts as steady.

The other repeats cannot give a rate. Most reran pages because they had changed, or chose areas that a patch touches. Pooling reports by stage name is not safe either. `querytransition` seems to have 373 unstable pages, because one report was measured on different source trees, as its `recorded_sources` say.

## How large a sample

At a rate of 0.1%, a random sample needs about 15,000 pages for an error of ±50%, 61,000 for ±25% and 96,000 for ±20%. A sample of a few thousand pages finds a handful of flips and says little.

## How others track it

- **Chrome** lists several results for a flaky test in [`TestExpectations`](https://github.com/chromium/chromium/blob/main/third_party/blink/web_tests/TestExpectations). On 23 December 2026 that file had 1,031 such entries for WPT that include `Pass`. One entry can cover a directory or a single platform.
- **Firefox** lists several statuses in the [metadata beside each test](https://github.com/mozilla-firefox/firefox/blob/main/testing/web-platform/docs/index.md), and [test verification](https://github.com/mozilla-firefox/firefox/blob/main/testing/docs/test-verification/index.md) repeats changed tests.
- **Servo** retries unexpected results in CI and compares the rest with open issues labelled `I-intermittent`. Its metadata at the pin has only 31 lists of several statuses.
- **WPT** can repeat tests with `--verify`, by default 10 times in one browser and five times with restarts. The wpt.fyi API documentation describes no flakiness rate.

These are lists of known flaky tests, not rates. The wpt.fyi comparison above is the comparable figure.

## Repeat it

```sh
python3 scripts/servo_flaky.py --summary
python3 scripts/servo_flaky.py --changes
```

For another browser version, download the `raw_results_url` of each run from `https://wpt.fyi/api/runs`, list the changed files with `git diff --no-renames --name-only FIRST LAST` in a WPT checkout, and pass both:

```sh
python3 scripts/servo_flaky.py --save-peer wptfyi-chrome --changed changed.txt chrome-?.json
```

For a build of this series, run the pages that `--sample PAGES` prints several times with `servo_wpt.py`, then pass the reports to `--save STAGE`.
