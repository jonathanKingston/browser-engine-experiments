# Small gaps that made pages time out

Three pending patches each fix one gap that left Web Platform Tests waiting until they timed out. A fourth gap, `@font-palette-values`, needs more work and is described below.

Each patch was built and measured alone on `opaqueorigins`, with release builds on Linux x86_64. The pages include every test in the directories around each change.

| Patch | Pages | Before | After | Gained | Lost | Timeouts |
|---|---:|---:|---:|---:|---:|---:|
| `beaconmixed` | 685 | 488 | 492 | 4 | 0 | 9 to 5 |
| `fontfaceuse` | 2,233 | 1,417 | 1,421 | 4 | 0 | 18 to 17 |
| `autostatechange` | 2,118 | 1,426 | 1,432 | 7 | 1 | 31 to 26 |

No page crashed. Fourteen of the 15 gains failed on the base and come from these patches. Each also passed five repeats. The machine has no IPv6, so both sides ran without the WebTransport server.

The other changes are noise:

* `intersection-observer/v2/animated-opacity.html` is the one lost page. It uses no `content-visibility`, and allows two seconds for part of an animation. It failed 5 of 12 more runs on the base and 4 of 12 with the patch.
* `css/css-fonts/font-feature-settings-descriptor-01.html` is a gain that is not credited to `fontfaceuse`. It passed 12 more runs on both builds.
* `beacon/beacon-basic.https.window.html` lost one assertion and gained another. It checks that two beacons in flight share a size limit, and fails if the first finishes early. In 20 more runs of each build it passed 17 times on both.
* `css/css-fonts/variations/at-font-face-font-matching.html` changes a few assertions in every run. In five more runs, both builds failed the same seven assertions every time and a different few in each run.

All three patches also build together on stage 1077, where the ten target pages they cover pass. The layout fuzzer ran 225 pages on the base, `fontfaceuse` and `autostatechange`. The one failure, `svg-24`, is the same on all three.

## `beaconmixed`

The [Beacon specification](https://w3c.github.io/beacon/#sendbeacon-method) returns `true` whenever it starts a fetch, so Servo followed the text. The Chromium, Gecko and WebKit sources all return `false` when they block a beacon as mixed content, and the tests accept either `false` or a beacon that arrives.

`sendBeacon()` now makes the same decision as the network code. It returns `false` in secure pages, including `srcdoc`, sandboxed and nested frames, and still returns `true` for loopback addresses, `upgrade-insecure-requests` and pages loaded over HTTP. The request is still passed to the network code, which reports any Content Security Policy violation.

A beacon that only `connect-src` blocks still returns `true`, as in Chromium and WebKit. One blocked by both returns `false`.

## `fontfaceuse`

Font matching now knows about faces in `document.fonts` that have not loaded. When text needs one, script loads it [as if the page had called `load()`](https://drafts.csswg.org/css-font-loading/#font-face-load). `document.fonts.ready` waits for that load. Changing a descriptor, the family or the text, or adding the face after layout, also works.

* If text names two unloaded families, both load at once. Servo already loads every `@font-face` rule it finds.
* Text in SVG images does not start a load.

## `autostatechange`

Each rendering update checks the elements that have `content-visibility: auto`. An element is relevant when it is within half a viewport of the screen, or when it contains the focus, the selection or an element in the top layer. Scrolling to something inside it also counts until the next update.

This patch adds only the event. Servo still lays out and paints the contents of these elements.

The check takes about 3 ms for each frame with 1,000 such elements, and 41 ms with 10,000. An `IntersectionObserver` on as many elements takes 2.5 ms and 19 ms. Pages without `content-visibility: auto` do not pay for it.

## What font palettes need

These four pages still time out, because `insertRule()` and `deleteRule()` throw before the page removes `reftest-wait`:

* `css/css-fonts/palette-values-rule-add.html`
* `css/css-fonts/palette-values-rule-add-2.html`
* `css/css-fonts/palette-values-rule-delete.html`
* `css/css-fonts/palette-values-rule-delete-2.html`

On Linux, Servo does not paint the font these tests use. Its `A` has no outline of its own, only colored layers in the `COLR` table, and WebRender's FreeType backend does not draw them. The page is blank.

This also means that the current results are misleading. All 31 palette reftests that expect a match pass, because they compare one blank page with another. All 16 that expect a mismatch fail. Accepting the rule alone would end the timeouts, but the pages would show nothing.

The work, in order:

1. Paint `COLR` layers in WebRender's FreeType backend. WebRender is not one of the sources this series patches yet. Expect some of the 31 passes to fail until the rest is done.
2. Enable the `font-palette` property in Stylo, where it is Gecko-only, and add `palette-mix()`, which Stylo does not parse.
3. Enable `@font-palette-values` in Stylo. It is behind a preference that is only on for Gecko. The stylist already collects the rules.
4. Add `CSSFontPaletteValuesRule`. Servo has `unimplemented!()` for this rule in `cssrule.rs`, so enabling the rule without it would panic.
5. Resolve the palette and its color overrides for each font family, and make it part of the font cache keys. Rebuild text when a rule is added, changed or removed.
6. Pass the palette to the painter. WebRender's font options have no field for it, and the macOS, Windows and canvas text code each need their own support.

An alternative for the last step is to give each palette its own copy of the font with a rewritten `CPAL` table. That would need no new WebRender option, but has not been tried.
