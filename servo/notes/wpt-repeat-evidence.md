# What changed between WPT runs

Every row uses WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. The target is a page pass, including every assertion. In the saved scores `OK` means the harness completed without a full pass. Counts below include the first visit. A difference between builds or process modes alone says nothing about repeatability.

## Saved cases

The Linux reports below used Ubuntu 24.04 x86_64, one browser process per worker, dummy media, `rtc` and [h2flow](../harness/h2flow.json). Stage 2978 used macOS 27.00 arm64, GStreamer, libwebrtc, patched SpiderMonkey and the stock runner. Its two modes are shown separately.

| Case | Build and mode | Visits | Outcomes | Interpretation |
| --- | --- | ---: | --- | --- |
| `event-timing/buffered-and-duration-threshold.html` | Linux 1504 | 3 | PASS, OK, PASS | Same build varies. Cause open. |
| `html/semantics/forms/the-select-element/multiple-pickers-crash.html` | Linux unpatched, then 1504 | 3 each | PASS, CRASH, PASS on the pin. PASS, TIMEOUT, PASS at 1504 | The [crashtest controls](webdriver-input-sources.md#reused-ids-between-crashtests) demonstrate input leaking between pages. The sample does not identify each predecessor. |
| `beacon/beacon-basic.https.window.html` | Linux 2030 and 2961 | 2 each | PASS → OK on the first pair. The loss did not repeat. | The blob assertion varied across the pairs. The comparison log does not say which side changed. |
| `css/css-anchor-position/anchor-scroll-010.html` | Linux 2030 and 2961 | 2 each | PASS → OK. The scrollHeight assertion lost its pass again. | [Repeatable layout error](round-seven-landing.md#losses-that-stay) involving a sticky anchor. |
| `clear-site-data/navigation.https.html` | Mac 2978, single / per site | 1 saved each | PASS / CRASH | Clearing site data could block the browser. Individual repeat outcomes were not saved. |
| `clipboard-apis/dataTransfer-clearData.html` | Mac 2978, single / per site | 1 saved each | PASS / CRASH | Possible downstream failure. The saved delta has no worker order to prove the cause for this page. |
| `beacon/beacon-basic.https.window.html` | Linux 3032 and 3044 | 1 each | OK → OK | The blob check failed in both. The string and ArrayBuffer checks failed only at 3044. |
| `select-appearance-button-after-span.html` | Linux 3032 and 3044 | 1 each | FAIL → FAIL | The wider comparison reports variability on both builds without counts. The saved pair alone shows no flip. |
| `css/css-flexbox/flexbox-align-self-baseline-horiz-001a.xhtml` | Linux 3032 and 3044 | 1 each | PASS → FAIL | [#775](https://github.com/jonathanKingston/browser-engine-experiments/pull/775) reports three subsequent passes. The repeat reports are absent. |
| `iframe-loading-lazy-nav-location-replace-set-src.html` | Linux 3032 and 3044 | 1 each | PASS → OK | The same PR reports three subsequent passes. The original assertion failure still counts. |

* The [unpatched](../results/flaky/base.json) and [1504](../results/flaky/svgcsstransform.json) samples each measured 15,000 pages three times, with four workers. The Servo revision was `875075355c13ed501ee9018ed0ba992d526addb6`. The patched Servo tree was `5adabd2e0ec5a7622020790de860f4393ed7e702`.
* [#743](https://github.com/jonathanKingston/browser-engine-experiments/pull/743) ran [2030 against 2961](https://github.com/jonathanKingston/browser-engine-experiments/actions/runs/51804825731/job/160210100789) at PR revision `fbb556b2a8cf53c1f92fd56a3710693b8cf1210d`. The [saved changes](../results/focused/navigationcanceling.json.gz) preserve the original pair. The job lists a repeat flag per URL or assertion occurrence, without the second pair of statuses.
* [#769](https://github.com/jonathanKingston/browser-engine-experiments/pull/769) at `ce78130bf0239bea47950daae674d39229bf159c` saved [one process](../results/full/avifsignature.json.xz) and [one per site](../results/full/avifsignature-multiprocess.json.xz) on 128,648 pages each. The [account of three more visits per mode](../README.md#stage-2978-in-one-process-and-in-several) covers 178 selected pages. Of 75 losses with several processes, 27 always differed and 48 varied or converged. Of 46 CRASH results, 31 belonged to the site-data stalls and their aftermath and 14 to response header decoding. Those group counts cannot assign individual causes.
* In a [separate Linux pair from #779](https://github.com/jonathanKingston/browser-engine-experiments/blob/7d2fe3be734bbf3e6122492d39698f1233167289/servo/pending/quietprocessexit/focused.json.gz), `clear-site-data/navigation.https.html` went from CRASH to PASS. One visit each on `avifsignature` and `quietprocessexit` used one process per site, Ubuntu 24.04 x86_64, `rtc`, dummy media and h2flow. The clipboard page was absent.
* The [5,702-page artifact](https://github.com/jonathanKingston/browser-engine-experiments/blob/aacca6d785e6e01ebb9a126a5fa031e0b0f6590e/servo/results/focused/stacklimitrace.json.gz) in #775 measures the last 12 entries. The PR describes 5,647 common pages across 50 entries and intermittent beacon failures on both builds without counts. Keep those comparisons separate. The Servo revision for #743, #769 and #775 was `158dd1a9887feeb86dae5d533e8e57273a1ee848`.

## A button held across screenshots

The two select pages are in `html/semantics/forms/the-select-element/customizable-select/`. In a single worker, `select-appearance-active.html` sends a down action on mouse source `1` and takes a screenshot with the button held. Its reference sends no actions. `select-appearance-button-after-span.html` also uses mouse `1`. WebDriver ignores a second down on the already pressed button, so a fresh click can go missing. This differs from the [previously observed reuse across input types](webdriver-frame-painting.md#dialogs-opened-by-input).

[reftestactions](../harness/README.md#input-state-between-reftests) releases the previous document's actions before the next navigation. It leaves the button down through the screenshot that needs it.

Local controls ran headless, single-process on Debian 13 x86_64 with dummy media and `rtc`. These cached binaries use the [archived pin](../history/d7997db411/pins.json) `d7997db4110b8e2e0470c4d8ee2c73c67105bad5`. The stage 265 Servo tree is `50f1f440d05e44692584a5977276ed642be1298d`.

| Build | Binary SHA-256 |
| --- | --- |
| Unpatched | `afc287576d2a0e6a336b7c9326b6a674f5ed34b04477654cfc278741429cd03c` |
| 265, `gridaxes` | `72d345d26c5308d0daf4a267e6f92ac02eb73692fe9bd83e1764811d5856d91f` |

Each sequence started in a fresh browser. Counts are per binary and per runner. The [local check](../harness/check_reftest_actions.py) drives the actual Servo reftest executor and compares pixels with a solid green reference.

| Sequence or control | Builds | Visits | Expected | Original | reftestactions |
| --- | --- | ---: | --- | --- | --- |
| Click first | Both | 1 | PASS | PASS | PASS |
| Hold through screenshot, then click in a new document | Both | 1 pair | PASS, PASS | PASS, FAIL | PASS, PASS |
| Red against green after each sequence | Both | 2 | FAIL twice | FAIL twice | FAIL twice |
| Actual active select followed by the local click | Unpatched | 1 pair | PASS, PASS | FAIL, FAIL | FAIL, PASS |
| Actual button-after-span alone | Unpatched | 1 | PASS | FAIL | FAIL |
| Actual active select followed by button-after-span | Unpatched | 1 pair per driver | PASS, PASS | FAIL, FAIL | FAIL, FAIL |

The last pair ran once with the local executor and once with `scripts/servo_wpt.py --stage base --processes 1 --urls select-pair.txt` on exactly those two URLs. The disposable WPT server used HTTP ports 18000 and 18001 to avoid a port in use. Both test and reference image hashes stayed identical across runners. The direct executor probes used local copies of the pinned pages and WPT preferences. An earlier version of the local check with those preferences gave the same first three rows once more on each binary and runner.

The lost click is reproducible. The select images already differ from their references on this older binary. There is no demonstrated page gain for #775, no retained worker order for its loss and no measurement here on the newer series or on macOS.
