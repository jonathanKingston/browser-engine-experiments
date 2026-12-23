# Patches adapted from open Servo pull requests

These stages adapt upstream pull requests which had not merged at the current pin. Each focused pair ran on Linux x86_64, with URLs and 60 controls chosen before measuring. Every page whose result changed ran twice more on both builds. Drop a stage once its upstream change reaches the pin.

[`smallcaps`](../results/focused/smallcaps.json.gz) covers 428 URLs. Nine pages gained a pass, seven of them passed by both Chrome and Safari, with no page or assertion losses. All nine repeated.

[`mutationorder`](../results/focused/mutationorder.json.gz) covers 748 URLs. Three pages gained a pass, two of them passed by both Chrome and Safari, with no page or assertion losses. All three repeated. `iframe-document-preserve.window.html` varies between runs. In ten more runs it passed seven times without the patch and six with it, with the failures spread over four assertions.

[`locationvalueof`](../results/focused/locationvalueof.json.gz) covers 297 URLs. Three pages gained a pass, all passed by both Chrome and Safari, with no page or assertion losses in that selection. All three repeated. A later run over more pages found two lost assertions in `cross-origin-objects.html`, which already failed. The new `valueOf` is correctly marked as not enumerable, but `for…in` on `location` lists it anyway, and the test then calls it on a cross-origin object.

[`audiocompressor`](../results/focused/audiocompressor.json.gz) covers 423 URLs. Five pages gained a pass, four of them passed by both Chrome and Safari, with no page or assertion losses. Assertions gained 115, including those on three pages which still fail. All changes repeated. The runs use the dummy media backend, so they cover the interface and offline rendering, not audible output. The node only delays its input. Like the upstream change, it does not calculate any gain reduction yet, so it does not compress the sound.

[`backdroproot`](../results/focused/backdroproot.json.gz) covers 667 URLs. Eight pages gained a pass, six of them passed by both Chrome and Safari, and one lost it. All nine changes repeated. The lost page, `backdrop-filter-backdrop-root-animation-in-effect.html`, passed before because Servo drew a white box in the reference, which should be black. The reference now renders correctly. The test still fails because a finished animation with a forwards fill does not act like the matching `will-change` value.

[`touchactions`](../results/focused/touchactions.json.gz) covers 788 URLs. Six pages gained a pass, all passed by both Chrome and Safari, and one lost it. All seven changes repeated. The lost page, `pointerevent_touch-action-span-none-test_touch.html`, sets `touch-action: none` on inline text, where the property should not apply. Upstream records the same failure. Two pages which already failed, `pointerevent_touch-action-table-none-test_touch.html` and `pointerevent_pointercapture_in_frame.html?pen`, lost one assertion each.

[`opaqueorigins`](../results/focused/opaqueorigins.json.gz) covers 549 URLs. Eight pages gained a pass, seven of them passed by both Chrome and Safari, with no page or assertion losses. All eight repeated.
