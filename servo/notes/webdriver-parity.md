# WebDriver parity and frame selection

**Start with frame selection and navigation.** A client can get a successful switch to the wrong iframe after a script prepends a sibling. A legacy `<frame>` reference instead gets `no such frame`. The [pending change](../pending/wdframeids/servo.patch) addresses both in Classic Switch To Frame. In the matched check, **10 of 12 files passed, up from 9**, and the client selected the expected child in every frame check.

## What the saved runs measure

The [last full multiprocess report](../results/full/avifsignature-multiprocess.json.xz) is stage 2978, `avifsignature`, on macOS 27.00 arm64 with GStreamer, libwebrtc and experimental WPT settings. Servo is pinned to `158dd1a9887feeb86dae5d533e8e57273a1ee848`, with patched tree `9fc49a898f45b1507f5980629912d4de4af36398`. All comparisons here use [WPT c154e12b61df783fb65da501f1b414c4a35db3bb](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests).

The 18 saved focused comparisons for stages 2979–3044 contain no `webdriver/tests/` URLs. Stage 2978 is therefore the most recent complete inventory for this directory.

A URL passes only when the whole file passes. All 499 misses here have harness status `OK`. The assertion outcomes explain the difference. The peer columns count files that at least two of the [three stable browsers](../results/browsers.json) pass on that WPT pin, on their own hosts.

| Under `webdriver/tests/` | Servo passes / URLs | Passing subtests | FAIL | ERROR | Two peers pass | Servo misses of those |
|---|---:|---:|---:|---:|---:|---:|
| Classic | 215 / 256 | 3,784 | 144 | 0 | 181 | 18 |
| BiDi | 0 / 449 | 0 | 0 | 6,754 | 282 | 282 |
| Classic and BiDi interop | 0 / 9 | 1 | 0 | 26 | 6 | 6 |
| Total | 215 / 714 | 3,785 | 144 | 6,780 | 469 | 306 |

Of the [306 two-peer misses](../results/peers/gaps.csv), 305 are Chrome and Firefox passes. The remaining one is `classic/element_click/iframe.py`, a Chrome and Safari pass. Servo passes all 26 files passed by all three. Safari passes only 28 of these 714 URLs, so the three-way overlap covers little of the protocol. The separate `infrastructure/webdriver/tests/test_load_file.py` passes and is outside this count.

The [single-process run](../results/full/avifsignature.json.xz) at the same stage has identical URL outcomes. Two assertions that pass there fail in multiprocess mode, both named `both_scrolled-same_origin` in the click and perform-actions iframe files. Both files already miss `scrolled_frame-same_origin` in each mode. A pair of reports alone cannot distinguish timing from a process-specific failure.

## Classic work queue

Start with commands an ordinary Classic session can issue. After separating the three virtual WebAuthn files and one WebSocket upgrade file, **37 Classic files have 113 failing assertions**. Four of those files account for 43 failures on one command, Print Page. The table assigns every file to one row, including tentative and platform-dependent tests. A failure alone does not establish the cause.

After frame selection, prioritize navigation waits and element references across document changes, then clicks and pointer origins in scrolled children. Next check element screenshots and script serialization. Keep session creation, deletion and tab switching as controls throughout. Counts below are from stage 2978, before the pending change.

| Area | Servo passes / URLs | Failed subtests | Two-peer misses | Next check |
|---|---:|---:|---:|---|
| Frame and parent switching | 5 / 7 | 3 | 1 | The patch fixes `switch_webelement.py`. Investigate lookup in the loading child in `switch.py` separately. Keep the stale, removed and nested-frame controls. |
| Back, forward, navigate, refresh and current URL | 9 / 16 | 16 | 3 | Check old element and shadow root references after navigation, waiting for a child on traversal, same-URL history replacement, pushState on refresh and a removed context. |
| Click, clear and send keys | 23 / 27 | 6 | 1 | Check clicks after scrolling the iframe, overflow clipping, clearing editable documents and typing into the root. |
| Perform and release actions | 23 / 33 | 25 | 4 | Compare pointer origins to click coordinates. Separate the macOS Control-click expectations, fractional dimensions, drag, pen, touch and tentative double-click reset. |
| Screenshots | 5 / 7 | 6 | 1 | All three viewport files pass. Check inner-frame crop pixels, empty-element errors and clipping in the two element files. |
| Execute script and execute async script | 19 / 21 | 2 | 2 | Both misses are `collections.py::test_file_list`. Check the returned names and order after two local file selections. |
| Element lookup and state | 51 / 54 | 8 | 0 | Check slotted text and XPath from shadow roots. Verify expectations where none of the three peers pass. |
| Window geometry and state | 14 / 16 | 3 | 1 | Servo advertises `setWindowRect`. Check restore from maximized, available size and negative coordinates on the same window system. |
| Cookies | 9 / 10 | 1 | 0 | Isolate `get_named_cookie/get.py::test_get_named_cookie`. |
| Print Page | 0 / 4 | 43 | 4 | The HTTP route exists in the driver crate. Servo falls through to unsupported operation. Treat PDF generation as one separate feature. |
| Session, status and timeouts except WebSocket upgrade | 16 / 16 | 0 | 0 | Keep deletion, readiness and fresh-session controls. Check actual navigation waits as well as the returned capabilities. |
| Window handles, opening, closing and switching | 14 / 14 | 0 | 0 | Keep a multi-tab client smoke covering the selected frame when switching tabs. |
| Alerts, title, source and interfaces | 11 / 11 | 0 | 0 | Keep as controls. |
| External extensions | 16 / 19 | 30 | 0 | All three misses are virtual WebAuthn files. Servo advertises virtual authenticators. Check extension-specific support separately and keep existing permission checks. |
| WebSocket upgrade | 0 / 1 | 1 | 1 | Only the positive request in `new_session/websocket_url.py` fails. |

### BiDi and test coverage

The pinned [BiDi fixture](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/support/bidi/fixtures.py) requests `webSocketUrl: true`. In the replay, `ServoCapabilities::web_socket_url` returns `UnsupportedOperation`. The saved reports have statuses without error traces for individual failures. Count those 6,780 errors as blocked coverage until the session can start and individual commands can be exercised. The only passing interop assertion is `test_classic_after_bidi_session`.

For a separate BiDi project, first verify negotiation, connection and orderly shutdown. Then test context IDs, navigation, scripts and element references shared with Classic. Keep optional emulation and external extensions behind their own support checks.

## Frame selection on stage 2994

The unpatched Servo source at this pin looks up an element as an iframe only and enumerates the frame collection in tree order for numbers. The series added `framenavigable` for legacy frames and `shadowframes` for Window indices. `wdframeids` reuses the same `at_insertion_index` call as Window. The element path keeps the existing known-element checks, accepts only frame and iframe elements and looks up their current child context. It leaves session creation, focus, permissions and parent tracking alone.

The [client check](../bench/webdriver-frames.py) compares the selected child with the indices reported by the page after prepending an iframe, adding a frame in an open shadow tree and removing the first iframe. It also checks a non-frame and two legacy frame elements. The pinned [numeric tests](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/classic/switch_to_frame/switch_number.py) cover static and nested indices, with no change of order.

Run `python3 servo/bench/webdriver-frames.py PATH_TO_SERVO` from the repository root.

### Matched client and WPT checks

The runtime pair uses experiments `742eb481f386f5e39918a57ce28527e71aff661b` at `unchangedtransitions`, the Servo and WPT pins above and the [recorded source trees](../pending/wdframeids/stage.json). Both builds use the same quick release profile with Rust 1.99.1, Debian 13 x86_64, dummy media and `rtc`. Both run headless with content processes. A single WPT worker ran the same 12 Classic files once per build using `scripts/servo_wpt.py --multiprocess --webrtc rtc --processes 1`. All 60 baseline subtest names and outcomes match that subset in the stage 2978 multiprocess archive.

The [saved comparison](../pending/wdframeids/focused.json.gz) covers all seven switching files, plus `get_window_handles/iframe.py`, `status/status.py`, `delete_session/delete.py`, `new_session/websocket_url.py` and `new_session/page_load_strategy.py`. Both runs saw up to two content processes.

| Check | Stage 2994 | With `wdframeids` |
|---|---:|---:|
| Passing files | 9 / 12 | 10 / 12 |
| Passing subtests | 56 / 60 | 58 / 60 |
| Frame client checks | 3 / 9 | 9 / 9 |

Both `test_frame_id_webelement_frame` cases began passing. No passing subtest was lost. The client previously selected the opposite sibling twice, reached a shadow-tree iframe at two out-of-range indices and rejected both legacy frames. Both builds passed the non-frame control.

Two failures remain. `test_bidi_upgrade` returned `session not created` on both builds. In `test_find_element_while_frame_is_still_loading`, the switch succeeded. Finding `#delete` in the delayed child returned `no such window` before and `no such element` after. One run per build cannot establish why the error varied.

A second WebDriver client used the same binaries and a loopback HTTP page. Both passed session creation, navigation, iframe and parent switching, typing and clicking, synchronous and asynchronous scripts, a 1024 × 768 PNG viewport check, opening and switching tabs, closing the new tab, deleting the session, readiness and a fresh session. The PNG check covers the signature and dimensions only.

The series advanced during the build. On stage 3044 (`stacklimitrace`, experiments `f8d8d8e821173a2bf168b0660a930dd43765f47c`, #775), `scripts/land_servo.py --check` verified application and Rust formatting. It warned that the recorded measurements use the earlier sources. There was no runtime measurement on 3044 and no change to full scores.

### Navigation at stage 2994

The [stage 3054 follow-up](webdriver-navigation.md) measures all three strategies with delayed document and subresource responses.

The pinned [session test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/classic/new_session/page_load_strategy.py) checks that Servo echoes `eager`. In a fresh session, request `pageLoadStrategy=none` with `timeouts.pageLoad=600` ms, then navigate to a loopback page that holds the response until the command returns or two seconds elapse. On both builds the server saw the request. Servo reported `none` and returned `timeout` on navigation.

In `components/webdriver_server/session.rs`, the strategy match compares the JSON representation from `to_string()`, including quotes, with unquoted strings. The wait in `lib.rs` has an immediate return for `None` and leaves the readiness targets for `eager` and `normal` unfinished. Check all three strategies with separately controlled document and subresource responses. This patch leaves them unchanged.

## Reproducing the inventory

Reading just the last compressed report omits unchanged rows. From the repository root, reconstruct the verified parent chain and join to the peer inventory by exact URL. This reads saved data only.

```sh
PYTHONPATH=scripts python3 - <<'PY'
from collections import Counter
from servo_peers import peer_sets
from servo_score import local_runs, reference, run_name

agreed, _ = peer_sets(reference()[1])
for entry, _, rows in local_runs():
    if run_name(entry) != "avifsignature-multiprocess":
        continue
    for group in ("classic", "bidi", "interop"):
        urls = {k for k in rows if k.startswith(f"webdriver/tests/{group}/")}
        passed = {k for k in urls if rows[k][0] == "PASS"}
        subtests = Counter(s for k in urls for _, s in rows[k][1])
        print(group, len(passed), len(urls), subtests, len(urls & agreed), len((urls & agreed) - passed))
    break
PY
```
