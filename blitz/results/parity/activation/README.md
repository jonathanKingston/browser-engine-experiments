# Scripted activation and the top layer

Blitz passed **26,914 of 68,026** reported URLs (39.56%). The [full comparison](../progress.md) gained 97 URLs and lost two. On the 45,540 Chrome and Safari passes, Blitz gained 92 and lost one, reaching **23,764 (52.18%)**. Among URLs passed by at least one of Chrome, Safari and Firefox, Blitz reached **26,427 of 61,387 (43.05%)**.

## What changed

The first three rows overlap. Each URL counts once in the overall score.

| Area | URLs | Before | After | Ladybird |
|---|---:|---:|---:|---:|
| Anchor positioning | 564 | 377 (66.84%) | 395 (70.04%) | 388 (68.79%) |
| Anchors passing in Chrome and Safari | 487 | 353 (72.48%) | 371 (76.18%) | 370 (75.98%) |
| Anchors passing in all three stable browsers | 434 | 327 (75.35%) | 344 (79.26%) | 359 (82.72%) |
| Popovers | 130 | 21 (16.15%) | 37 (28.46%) | 101 (77.69%) |
| Dialog | 152 | 36 (23.68%) | 63 (41.45%) | 139 (91.45%) |
| Details | 22 | 11 (50.00%) | 14 (63.64%) | 17 (77.27%) |

All 18 new anchor passes also pass in Chrome and Safari. The one-test lead on this subset includes 60 passes unique to Blitz and 59 unique to Ladybird. In the broader anchor directory, 68 Ladybird passes still fail in Blitz.

## Why keep the patches

Apply the [Blitz patches](../../../patches/activation/) and [Taffy change](../../../../taffy/patches/0010-nested-order.patch) in [manifest order](stages.csv). Recheck the [individual changes](changes.csv) when updating either pin.

* Blitz 1–3 share listener dispatch with the script runtime and implement [scripted clicks](https://html.spec.whatwg.org/multipage/interaction.html#dom-click). Suppress recursive activation and keep untrusted clicks out of file pickers, external navigation and native widget input. Drop these once the native and script paths enforce the same boundaries.
* Blitz 4–11 and 22 support the [popover API](https://html.spec.whatwg.org/multipage/popover.html), attribute reflection, top-layer styles, cancellation and queued toggle events. Listeners can change or detach a target. The code releases borrows before running script and checks state again afterwards. Keep the mode-change fix until attribute mutation also delivers the closing notification upstream.
* Blitz 12–17 and 21 add [dialog](https://html.spec.whatwg.org/multipage/interactive-elements.html#the-dialog-element) state, modal hit testing and focus restrictions, event ordering and the return value. The scripted submit-button path handles [method=dialog](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#form-submission-algorithm) locally. It checks the owner and method again after submit listeners run. External form submission, general navigation and the full focus and dismissal algorithms remain incomplete.
* Blitz 18–20 implement [details toggle and exclusive groups](https://html.spec.whatwg.org/multipage/interactive-elements.html#the-details-element). A nonempty name has one open member in the document. Removing or renaming a member releases its entry. Opening a member closes its peer, while inserting an already-open member gives the existing member precedence. Detached elements search their own tree.
* Blitz 23 lets a nonempty position area use the implicit anchor with [position-anchor normal](https://drafts.csswg.org/css-anchor-position-1/#position-anchor). Taffy 10 handles nested out-of-flow candidates before later siblings that may depend on their geometry. It uses an iterator and a stack for descendants, avoiding a copy of the original candidate list. Drop each change once the corresponding implicit or nested cases pass upstream.
* Blitz 24 checks reentrant clicks and listener mutations across the JavaScript and native event paths. Keep these tests with the scripted activation code.

## Individual losses

Of the 97 gains, 47 were harness URLs and 50 were [visual tests](images.csv). Of the latter, 48 matched pixel for pixel. Each implicit-scroll image differed in four pixels. Three reference images changed alongside the test images.

* In [top-layer-dialog-backdrop.html](https://wpt.live/css/css-conditional/container-queries/top-layer-dialog-backdrop.html) the modal now opens. Hiding it on resize needs container queries. Chrome, Safari and Firefox all pass this one.
* In [overlay-transition-dialog.html](https://wpt.live/css/css-position/overlay/overlay-transition-dialog.html) closing the dialog removes it immediately. The reference now opens a dialog and keeps it visible. Previously both sides were empty. Only Chrome passes it among the three stable browsers.

The [loss list](../losses.csv) also covers changes in harness completion. There were 1,512 failing assertions that became passes. Two passing assertions disappeared when `user-invalid.html` and `popover-focus.html` reached unsupported testdriver input. In the focused replay, `popover-attribute-basic.html` temporarily passed 84 assertions before reaching the same runner limitation. All 249 assertions in that file had failed before this batch. The runner drops the complete assertion list when it skips a file.

The full run had 3,246 timeouts, 2,208 skips and no crashes. Scripted clicks now reach 136 new waits, including 69 referrer-policy tests, 19 content-security-policy tests and 18 download tests. Three previous timeouts cleared. The [optional quarantine](timeout-quarantine.patch) follows Blitz's timeout convention for local iteration. The recorded runs keep the same quarantine as the previous batch so the change is visible. Applying this extra patch after the series changed exactly 136 timeouts to skips in a 192-URL comparison. All 56 neighboring variants retained their results. Remove an entry as soon as its event can complete.

## Checks

The locked workspace passed 1,007 tests with three ignored. Formatting, Clippy, rustdoc, 184 Taffy tests, 39 experiment tests and a clean replay passed.

All [300 unrelated URLs](../canvaspaths/timing.txt.gz) passed in each timing run. In 20 alternating pairs during other builds, median wall time moved from 3.355 s to 3.505 s. The median difference within a pair was +0.010 s. With the builds idle, 16 more pairs measured 3.185 s and 3.270 s, with a median paired difference of +0.075 s. A separate check of 80 scripted documents per run in 20 alternating pairs moved from 26.99 to 27.31 ms per document. These measurements are noisy and leave open a small slowdown. Watch script initialization as more DOM interfaces are added.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory.

```sh
python3 scripts/replay_parity.py --out .runs/activation --through activation --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
