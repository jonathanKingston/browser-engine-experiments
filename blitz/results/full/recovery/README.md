# Scroll and image regressions after 0020

[Overall scores](../../../../README.md#wpt-burndown) · [Full report](../recovered.json.gz) · [Changed results](changes.csv) · [Patch series](../../../patches/recovery)

**All four [regressed URLs](../README.md#lost-passes-outside-css-and-svg) and all 38 previously lost assertions pass again.** Three more image tests pass as well. They cover changing the source of a lazy image, moving it before scrolling and removing it before scrolling.

The full score rose from 23,600 to **23,607 passing URLs**. The fixes gained 120 passing named assertions and one passing image comparison. No URL or named assertion lost a pass. All 38,113 CSS and SVG results matched 0020, including subtests.

The [0020 baseline](../0020-sizing.json.gz) and this run use the same Blitz and WPT revisions, renderer, eight Rayon threads and [one additional Web IDL skip](../README.md#one-extra-skip). Both selected 68,140 URLs, ran 65,912 and reported 68,026. The 114 [omitted skips](../omitted.txt) are the same. URL variants and repeated assertion names count separately.

We also ran the full suite on the [original 0020 tree](../0020.json.gz) with these fixes. Both comparisons produced the same [235 changed outcomes](changes.csv) across 15 URLs. The burndown uses the newer tree with the sizing prerequisites. It retains all 344 additional passing checks from those prerequisites.

## What changed

| Patch | Effect | When to retire it |
|---|---|---|
| [1. Root alignment](../../../patches/recovery/0001-root-scroll-alignment.patch) | The root uses its own box for end alignment. The smooth scroll now reaches the maximum offset and fires `scrollend`. | Upstream handles both root alignments and the three nested variants. |
| [2. Event forwarding](../../../patches/recovery/0002-event-target-layout.patch) | A focus listener can remove a button and its layout ancestors. Only forwarded events need the target position. This keeps both `css/selectors/focus-within.html` assertions passing when focus forces layout. | Event dispatch no longer reads stale layout after a listener detaches the target. |
| [3. Focus scrolling](../../../patches/recovery/0003-focus-scroll.patch) | `focus()` centers offscreen controls in nested scroll containers. It honors `preventScroll` and leaves visible portions and viewport scrolling alone. | Native focus handles nested scrolling, including partially visible controls. |
| [4. Image properties](../../../patches/recovery/0004-image-source-properties.patch) | Only HTML images and sources expose the new responsive image properties. All 34 lost `sizes` assertions return. The DOMTokenList file still fails other assertions. | The element interfaces expose the properties on the correct prototypes. |
| [5. Image buttons](../../../patches/recovery/0005-image-input-source.patch) | `input[type=image]` loads its source as a replaced image. The reference now draws the same red dot as CSS `content`. | Image buttons load, paint and invalidate their own source when it changes. |
| [6. Lazy loading](../../../patches/recovery/0006-lazy-images.patch) | A hidden lazy image can select a source without fetching it or firing a load event. All eight `src-then-lazy-load.html` assertions pass. | The native image loader handles deferred selection, cache hits, visibility and changes to eager loading. |

The lazy loader checks pending image boxes after layout with one viewport of lead time. It does not model clipping by every intermediate ancestor. The focus change is limited to nested scroll containers. Blitz’s pinned Stylo build does not expose scroll snapping or content visibility.

## Evidence

The [original mismatch](../README.md#lost-passes-outside-css-and-svg) showed a red dot in the [0020 test](../input-image-content/0020-test.png) and a blank [reference](../input-image-content/0020-ref.png). Both new renders match the [corrected reference](input-image-content-ref.png) byte for byte.

The event forwarding change stops four crashes. Two files still fail, with 71 of 113 assertions passing in `relevant-mutations.html` and 3 of 14 in `selection-value-interactions.html`. The harness times out in `selection-start-end.html` after reporting 3 passes and 44 failures. The fourth file, `remove-element-and-scroll.html`, passes with the lazy loading change.

Four image button tests now finish with failures. The width and height properties are still `undefined` in `image-width-height.html`. The JPEG XL image fails to load in `jpegxl/html-input-image.html`, and both `fetch/metadata` variants fail to parse the response. None of these four tests passed any assertions in either run.

[Stage counts and Git trees](stages.csv) · [63 test URLs](paths.txt) · [Changes by patch](replay.csv)

The same 63 URLs ran on a clean checkout at 0020 and after each patch. The sample includes the original failures, all seven crashes, the [seven sizing tests](../../calc-size.csv) and nearby controls. Passing URLs rose from 26 to 33. No patch lost a passing URL or assertion. The [full comparison](changes.csv) includes every URL or named assertion whose status changed since 0020. Instance zero denotes the URL. Positive numbers identify repeated names. An empty cell means the test did not report that assertion. The samples add nothing to the full counts.

## Reproduce

Use `python3 scripts/replay_recovery.py` for the per-patch checks or `python3 scripts/replay_recovery.py --full` to add the final full run. The script prints the output directory under `.runs/`. It checks each staged tree, compares each changed outcome with the saved evidence and verifies the final report against the saved statuses and subtests. Rendering can vary by platform and fonts.

The [replay script](../../../../scripts/replay_recovery.py) uses the [pinned table patches](../../../pins.json), the [candidate series](../../candidates/stages.csv) through 0020 and both Stylo patches for sizing and counter styles. It applies the [six follow-ups](../../../patches/recovery) in filename order.
