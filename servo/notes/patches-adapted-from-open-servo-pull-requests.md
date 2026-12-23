# Patches adapted from open Servo pull requests

These stages adapt upstream pull requests which had not merged at the current pin. Each focused pair ran on Linux x86_64, with URLs and 60 controls chosen before measuring. Every page whose result changed ran twice more on both builds. Drop a stage once its upstream change reaches the pin.

[`smallcaps`](../results/focused/smallcaps.json.gz) covers 428 URLs. Nine pages gained a pass, seven of them passed by both Chrome and Safari, with no page or assertion losses. All nine repeated.

[`mutationorder`](../results/focused/mutationorder.json.gz) covers 748 URLs. Three pages gained a pass, two of them passed by both Chrome and Safari, with no page or assertion losses. All three repeated. `iframe-document-preserve.window.html` varies between runs. In ten more runs it passed seven times without the patch and six with it, with the failures spread over four assertions.

[`locationvalueof`](../results/focused/locationvalueof.json.gz) covers 297 URLs. Three pages gained a pass, all passed by both Chrome and Safari, with no page or assertion losses in that selection. All three repeated. A later run over more pages found two lost assertions in `cross-origin-objects.html`, which already failed. The new `valueOf` is correctly marked as not enumerable, but `for…in` on `location` lists it anyway, and the test then calls it on a cross-origin object.

[`audiocompressor`](../results/focused/audiocompressor.json.gz) covers 423 URLs. Five pages gained a pass, four of them passed by both Chrome and Safari, with no page or assertion losses. Assertions gained 115, including those on three pages which still fail. All changes repeated. The runs use the dummy media backend, so they cover the interface and offline rendering, not audible output.

[`backdroproot`](../results/focused/backdroproot.json.gz) covers 667 URLs. Eight pages gained a pass, six of them passed by both Chrome and Safari, and one lost it. All nine changes repeated. The lost page, `backdrop-filter-backdrop-root-animation-in-effect.html`, passed before because Servo drew a white box in the reference, which should be black. The reference now renders correctly. The test still fails because a finished animation with a forwards fill does not act like the matching `will-change` value. The pending `animationwillchange` stage fixes it. See [Backdrop root triggers](backdrop-root-triggers.md).

[`touchactions`](../results/focused/touchactions.json.gz) covers 788 URLs. Six pages gained a pass, all passed by both Chrome and Safari, and one lost it. All seven changes repeated. The lost page, `pointerevent_touch-action-span-none-test_touch.html`, sets `touch-action: none` on inline text, where the property should not apply. Upstream records the same failure. Two pages which already failed, `pointerevent_touch-action-table-none-test_touch.html` and `pointerevent_pointercapture_in_frame.html?pen`, lost one assertion each.

`touchactionboxes` corrects `touchactions` and has its own entry. The [upstream change](https://github.com/servo/servo/pull/50937) merged on 22 December 2026 with the same calculation, so `touchactions` can go at the next rebase and this correction stays until upstream has it. The property does not apply to non-replaced inline boxes, table rows, row groups, columns or column groups, but the calculation counted all boxes. Its pair covers 2,297 URLs. The span and table pages gained a pass in both runs, and the table page now passes both its assertions. A separate probe of 31 cases, 10 of them changing styles from script, went from 12 wrong scroll results to none.

The saved pair also lists `scroll-marker-focus-scroll-crash.html` as lost. It went the other way in the second run and passed 12 more times on both builds.

`pointerevent_pointercapture_in_frame.html?pen` still times out, and `touchactions` does cause that. Without it the page finished in 9 of 10 runs. With it, it timed out in all 10, and in all 10 with `touchactionboxes` too. The touch variant went the other way, from 7 timeouts in 10 runs to none. The page sets `touch-action: none`, which Servo used to ignore. It panned the frame, and a pan happens to keep later events on the frame where the touch started. Now nothing pans, so the events move to the outer document and the test waits past its limit. Servo has no pointer capture across frames without that accident: the mouse variant times out on all three builds, and a captured touch that leaves a frame loses its `pointerup` before `touchactions` as well. Fixing it means keeping the pointer on its first frame in the compositor and accepting points outside that frame in script.

[`opaqueorigins`](../results/focused/opaqueorigins.json.gz) covers 549 URLs. Eight pages gained a pass, seven of them passed by both Chrome and Safari, with no page or assertion losses. All eight repeated.

[`fieldsizing`](../pending/fieldsizing/focused.json.gz) lets `<input>` and `<textarea>` size to their text. Its changed lines match [servo/servo#51042](https://github.com/servo/servo/pull/51042) and [servo/stylo#579](https://github.com/servo/stylo/pull/579). Its pair covers 1,946 URLs. Both `field-sizing` parsing pages gained a pass and `field-sizing-placeholder-stretch.html` lost it. Chrome and Safari pass all three. The changes repeated in two more runs of both builds, and upstream expects the same results.

The lost page now shows the whole placeholder, as it should. Its reference is an ordinary `<input>`, which Servo makes too narrow for the text: it takes 0.5em as the average character width instead of asking the font. Before, both sides were cut off at the same place, so they matched.

`field-sizing-input-number.html`, `field-sizing-input-text.html` and `field-sizing-textarea.html` pass 48 more assertions between them. They still fail because the text caret is taller than the placeholder. The saved pair also lists `show-picker-does-not-focus.html` and `show-picker-disabled-readonly.html` as gained. They failed to run once without the patch and passed in the other two runs, so they are not gains.

Changing `field-sizing` or the text from script gives the same sizes as a fresh page.
