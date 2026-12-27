# Known crashes in Servo and Blitz

We checked reports of panics in issues and open pull requests, `CRASH` rows in the saved WPT runs and tests the Blitz runner skips. The sections below identify the cases we could run. Each panic below has a small page in [servo](servo) or [blitz](blitz). Servo stages 895 to 898 and the Blitz [panics batch](../blitz/results/parity/panics/README.md) fix four of the Servo pages and all nine Blitz pages. Stages 958, 1001 and 1002 fix three more Servo pages, and two pending stages fix the rest.

All runs here used Linux x86_64. The saved full runs used macOS arm64. Servo is stage 824, `collectionattributes`, on `875075355c` unless noted. Blitz is `vertical/text-input-min-content`. Both are the builds before those fixes. All nine Servo pages below still panic at stage 848.

## Servo panics

| Page | Reported in | Where it panics | Fix |
|---|---|---|---|
| [scroll-tree](servo/scroll-tree.html) | [Issue 96](https://github.com/jonathanKingston/browser-engine-experiments/issues/96) | `layout/display_list.rs`, index out of bounds | [unrenderedboxes](../servo/patches/unrenderedboxes.patch), stage 1001 |
| [canvas-range](servo/canvas-range.html) | [Issue 102](https://github.com/jonathanKingston/browser-engine-experiments/issues/102) | `vello_common`, `util.rs:442` | [canvasrange](../servo/patches/canvasrange.patch), stage 1002 |
| [srcdoc-attribute](servo/srcdoc-attribute.html) | [Issue 108](https://github.com/jonathanKingston/browser-engine-experiments/issues/108) | `attr.rs`, value already borrowed | [attrborrow](../servo/patches/attrborrow.patch), stage 958 |
| [anchor-length](servo/anchor-length.html) | [Issue 188](https://github.com/jonathanKingston/browser-engine-experiments/issues/188) | Stylo `length_percentage.rs` | [anchorside](../servo/patches/anchorside-stylo.patch), stage 895 |
| [keyframes-append](servo/keyframes-append.html) | [Issue 189](https://github.com/jonathanKingston/browser-engine-experiments/issues/189) | `cssstylesheet.rs`, rules already borrowed | [keyframesappend](../servo/patches/keyframesappend.patch), stage 896 |
| [font-feature-values](servo/font-feature-values.html) | [Issue 189](https://github.com/jonathanKingston/browser-engine-experiments/issues/189), under “Related” | `cssrule.rs`, not implemented | [fontfeaturerule](../servo/patches/fontfeaturerule.patch), stage 897 |
| [toggle-attribute](servo/toggle-attribute.html) | [servo#49527](https://github.com/servo/servo/issues/49527) | Stylo `attr.rs`, tokens not found | [toggleattribute](../servo/patches/toggleattribute.patch), stage 898 |
| [byte-tee-close](servo/byte-tee-close.html) | [servo#49223](https://github.com/servo/servo/issues/49223) | `readablestreambyobreader.rs`, close steps | [teeclose](../servo/notes/teed-streams-and-moved-stylesheets.md#teeclose), pending |
| [style-move](servo/style-move.html) | [servo#50379](https://github.com/servo/servo/issues/50379) | Stylo `stylesheet_set.rs`, unwrap on `None` | [stylemove](../servo/notes/teed-streams-and-moved-stylesheets.md#stylemove), pending |
| [svg-effect-region](servo/svg-effect-region.html) | Found by `servo_fuzz.py`, `svg` seed 23002 | `tiny-skia-path`, `rect.rs:691`, called by `usvg` | [svgeffectregions](../servo/notes/svg-effect-regions.md), pending |
| [hidden-foreign-object](servo/hidden-foreign-object.html) | Found by `servo_fuzz.py`, `svg` seeds 27187 and 27426 | `display_list.rs:656` in `components/shared/paint`, index out of bounds. Not in the unpatched pin | [hiddenforeignobjects](../servo/notes/hidden-foreign-objects.md), pending |

With these fixes applied together, all nine pages finish without a panic. `svg-effect-region` and `hidden-foreign-object` came later and aren't among them.

We compared 3,414 related URLs with and without the fixes. Both builds passed 38,340 assertions. Five URLs differed: `anchor-inline-box-vrl.html`, `font-feature-settings-descriptor-01.html`, `caption-orthogonal-margin-in-table-block-axis.html`, `iframe-document-preserve.window.html` and `scroll-marker-focus-scroll-crash.html`. In four more runs of each build, no loss repeated consistently. The last one is a separate panic, described next.

**WebDriver input sources.** That comparison turned up a panic that no issue here records, at `webdriver_server/actions.rs:429`. Run `css/css-overflow/scroll-markers/column-scroll-marker-hidden-event-target-crash.html` and then `scroll-marker-focus-scroll-crash.html` from the same directory in one session. At stage 824, the second test panicked with or without the proposed crash fixes. Servo keeps input sources by ID, so a keyboard source reuses the pointer source left by the first test. From [stage 890](../servo/patches/actionsource.patch), Servo rejects the conflicting type with an invalid argument error. The second test then times out unless WPT's runner [releases actions between crashtests](../servo/harness/README.md#input-state-left-by-crashtests). See the [WebDriver checks](../servo/notes/webdriver-input-sources.md).

Pages for issue 188 and the two issue 189 rows confirm panics that had only been traced through Servo's source. The `canvas-range` panic also happens in Servo without our patches.

[animation-sort](servo/animation-sort.html), from item 1 of [issue 114](https://github.com/jonathanKingston/browser-engine-experiments/issues/114), finished nine runs without a panic. The comparator now groups animations by tree before sorting.

`toggleAttribute()` panics on any attribute that Servo stores parsed. `class`, `id`, `width`, `colspan`, `rows`, `size`, `start` and `bgcolor` all fail, because it stores an unparsed string.

We tried pages based only on the titles of [46202](https://github.com/servo/servo/issues/46202), [49322](https://github.com/servo/servo/issues/49322) and [49528](https://github.com/servo/servo/issues/49528) from [pull request 218](https://github.com/jonathanKingston/browser-engine-experiments/pull/218). None panicked. We did not test [47335](https://github.com/servo/servo/issues/47335). All four remain open for investigation.

## Servo CRASH rows

wptrunner records `CRASH` whenever WebDriver stops answering, so the status alone does not show a panic. We reran the 387 URLs that crashed in any saved full run, in nightly, or in Servo's own expectations. This run used the earlier base, `d7997db411`. None panicked and four recorded `CRASH`. The other 383 gave 238 OK, 17 PASS, 5 FAIL, 51 ERROR and 72 TIMEOUT.

| Test | Repeats | Cause |
|---|---|---|
| `dom/nodes/crashtests/multiple-append-mutated-in-unload.https.html` | `CRASH` in 5 of 5 | The test reloads its iframe forever. Servo stays responsive but never fires the page's `load` event. |
| `navigation-api/navigate-event/navigate-anchor-download.html` | `CRASH` in 4 of 5, `ERROR` in 1 | `NavigateEvent.downloadRequest` is never set, so the test throws before `preventDefault()` and the page navigates away. Stage 1009, `downloadrequest`, sets it, and the test passes. |
| `content-security-policy/inheritance/blob-url-in-main-window-self-navigate-inherits.sub.html` | `CRASH` in 3 of 4, `TIMEOUT` in 1 | A blob document does not inherit the page's policy, so its `alert()` runs and blocks WebDriver. The pending `localurlpolicy` stage makes it inherit, and the test passes. |
| `html/cross-origin-opener-policy/reporting/navigation-reporting/report-only-four-reports.https.html` | OK in 4 of 4 | Did not repeat. |

The full run at `scrollsettle` has ten `CRASH` rows. The first two tests above are among them. The other eight finished in all five repeats.

## Blitz panics

| Page | Reported in | Upstream | Where it panics | Fix |
|---|---|---|---|---|
| [hidden-lazy-image](blitz/hidden-lazy-image.html) | [Issue 187](https://github.com/jonathanKingston/browser-engine-experiments/issues/187) | Passes | `writing_mode.rs:544` | [hidden-parent](../blitz/patches/panics/0001-hidden-parent.patch) |
| [hidden-focus](blitz/hidden-focus.html) | Issue 187 | Passes | `node.rs:1459` | Same patch |
| [hidden-anchor-size](blitz/hidden-anchor-size.html) | Issue 187 | Passes | `document.rs:3614` | Same patch |
| [hidden-rect](blitz/hidden-rect.html) | Issue 187 | Panics | `writing_mode.rs:544` | Same patch |
| [subnormal-shadow](blitz/subnormal-shadow.html), [subnormal-filter](blitz/subnormal-filter.html) | [Issue 191](https://github.com/jonathanKingston/browser-engine-experiments/issues/191) | Passes | `image`, `sample.rs:1199` | [subnormal-blur](../blitz/patches/panics/0003-subnormal-blur.patch) |
| [anchor-length](blitz/anchor-length.html) | [Issue 188](https://github.com/jonathanKingston/browser-engine-experiments/issues/188) | Passes | Stylo `length_percentage.rs:649` | [anchor-side](../stylo/patches/0014-anchor-side.patch) |
| [colspan-columns](blitz/colspan-columns.html), [colspan-rowspan-zero](blitz/colspan-rowspan-zero.html) | A note in [issue 197](https://github.com/jonathanKingston/browser-engine-experiments/issues/197) | Panics | `table.rs:179` | [cell-columns](../blitz/patches/panics/0002-cell-columns.patch) |

All nine pages pass with the fixes. On 3,889 related URLs, every status and subtest matched with and without them: 2,479 PASS, 1,130 FAIL, 266 SKIP and 14 TIMEOUT.

The latest full Blitz run has no `CRASH` rows. The runner also skips some tests outright:

- **Blocked tests:** `zero-or-infinity-006`, `009` and `010` and `clip-path-recursion-001.svg` no longer crash with Vello CPU, patched or not. Those entries may be stale. We did not run `flexbox-paint-ordering-002.xhtml`, which needs wgpu.
- **Quarantined tests:** 221 tests ran without a panic. `svg/embedded/image-referrerpolicy.html` hangs the runner, and `atomics-wait-async.https.any.js` gave no result.
