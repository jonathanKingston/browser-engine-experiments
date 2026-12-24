# Flaky results

The rate wanted is the share of WPT pages whose result changes between runs of the same build. A page's result is its status in the full runs, so `OK` means that an assertion failed.

## This series and unpatched Servo

A random sample of 15,000 pages ran three times on one build of each on 24 December 2026:

| Build | Two runs differ | Changed in three runs | 95% interval of changed | Without test262 | Only an assertion changed |
|---|---:|---:|---:|---:|---:|
| Unpatched pin | 0.018% | 4 (0.027%) | 0.010%–0.069% | 0.045% | 5 |
| Stage 1504, `svgcsstransform` | 0.027% | 6 (0.040%) | 0.018%–0.087% | 0.068% | 2 |

"Two runs differ" is the average over the three pairs. Single pairs gave one, three and four pages on the pin, and three, four and five at stage 1504.

The difference is within the error, so this doesn't show that the patches make results more or less stable. On wpt.fyi, 0.046% of pages differ between two runs of upstream Servo. The error is too large to say that either build here is steadier than that.

| Page | Unpatched pin | Stage 1504 |
|---|---|---|
| `html/semantics/forms/the-select-element/multiple-pickers-crash.html` | `PASS`, `CRASH`, `PASS` | `PASS`, `TIMEOUT`, `PASS` |
| `html/browsers/browsing-the-web/navigating-across-documents/navigation-unload-same-origin-fragment.html` | `PASS`, `OK`, `PASS` | steady |
| `html/user-activation/navigation-state-reset-sameorigin.html` | `OK`, `OK`, `TIMEOUT` | steady |
| `webdriver/tests/classic/element_click/navigate.py` | `OK`, `TIMEOUT`, `OK` | steady |
| `event-timing/buffered-and-duration-threshold.html` | steady | `PASS`, `OK`, `PASS` |
| `html/browsers/browsing-the-web/scroll-to-fragid/embedded-svg-document-fragment-does-not-scroll-parent.tentative.html` | steady | `PASS`, `OK`, `OK` |
| `html/browsers/browsing-the-web/unloading-documents/005.html` | steady | `TIMEOUT`, `OK`, `TIMEOUT` |
| `html/syntax/speculative-parsing/expect-no-linked-resources/no-speculative-fetch.tentative.optional.html` | steady | `OK`, `OK`, `PASS` |
| `pointerevents/compat/pointerevent_touch-action_two-finger_interaction.html` | steady | `TIMEOUT`, `OK`, `OK` |

Nine pages are too few to say which directories flip most. The wpt.fyi runs below show that better.

A second check ran 111 pages six times on each build. They had flipped in upstream Servo on wpt.fyi or in the saved macOS results, so this is not a rate. On the pin 19 changed status, and at stage 1504 17 did, 12 of them the same pages. Examples are `beacon/beacon-basic.https.window.html`, both `fetch/stale-while-revalidate` pages, `download-referrerpolicy.html` and `RTCRtpSender-maxFramerate.https.html`. Most of the 111 pages stayed steady here.

Limits:

- The runs used one Linux x86_64 machine with four processes, the dummy media backend and the h2 flow-control harness. More load may cause more timeouts.
- `main` has added stages since stage 1504. They were not run.
- The proxy refused `download.servo.org`, so the nightly that wpt.fyi ran could not be repeated here.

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

The rarer the flips, the more pages a rate needs:

| Rate | Pages for ±50% | Pages for ±25% |
|---:|---:|---:|
| 0.03% | 51,000 | 205,000 |
| 0.05% | 31,000 | 123,000 |
| 0.1% | 15,000 | 61,000 |

The suite has 128,648 pages. At about 0.03% for two runs, 15,000 pages give an order of magnitude. Two full runs would find about 40 pages, for an error near ±30%. More runs of the same sample help less. The third run added one page on each build.

The sample took 29 minutes a run at stage 1504 and 43 minutes on the pin, with four processes on four cores. At that speed a full run takes about four and six hours. A repeatable figure for the dashboard needs two full runs of one build on one machine, and four to compare with the wpt.fyi table.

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

For a build of this series, make it with `replay_servo.py --build`, run the sample several times, and save the reports. `--save` does not replace a saved file, so delete the old one first. The figures above used:

```sh
python3 scripts/servo_flaky.py --sample 15000 > sample.txt
# For each run, with --stage base for the unpatched pin
.runs/servo-pair/servo/.venv/bin/python scripts/servo_wpt.py --out .runs/servo-pair --wpt .runs/servo-wpt-tests \
  --harness h2flow --stage svgcsstransform --urls sample.txt --report top-1.json --processes 4
python3 scripts/servo_flaky.py --save svgcsstransform top-1.json top-2.json top-3.json
```
