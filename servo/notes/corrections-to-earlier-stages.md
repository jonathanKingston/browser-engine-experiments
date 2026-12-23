# Corrections to earlier stages

`pseudosibling` was dropped on 23 December 2026. The landed `pseudosiblings` sets the same flag wherever it did, and also for lazily resolved pseudo-elements. The other 17 stages now follow `masktransform`. Only the context of `parserregistry`, `objectloaddelay` and `querytransition` changed. `motioncoordbox` also passes the containing boxes to the mask bounds that `maskgeometry` added. The Mac and original Linux comparisons below include `pseudosibling`.

## Linux comparison after the mask fix

The batch was measured again on 23 December 2026, over the same 13,596 pages, against a build with `masktransform`. Each build ran twice on Linux x86-64 with dummy media. On the 13,592 pages that gave one result per build, 50 pages and 72 assertions were gained, none were lost, and three timeouts went away. The saved pair is the first run of each build. It counts 51 pages, because `focus-reset/autofocus.html?delayed-checkpoint` failed in one of the two runs without the batch. The measured build differs from the patches only in the line breaks of two statements in `motioncoordbox`.

Four pages changed result between runs of one build. None is worse with the batch:

* `mo-lspace-rspace-with-positive-scriptlevel.html` measures its text without waiting for the web font. In 60 repeats per build it failed 48 times before and 45 after. A copy that waits for the font passed all 20 runs on each build.
* `intercept-cross-origin-focus-without-user-activation.html` clicks a frame and then moves the focus away. Its second assertion failed in 7 of 60 repeats before, including four timeouts, and in 1 of 60 after.
* `focus-reset/autofocus.html?delayed-checkpoint` and `dynamic-available-size-iframe.html` each failed once in ten repeats on both builds.

WPT shows no change for `masktransform` in two runs over 864 pages that use masks or motion paths. [PR 317](https://github.com/jonathanKingston/browser-engine-experiments/pull/317) describes the local pages that fail without it.

## Mac comparison after column layout

The [paired run](../results/batches/columnedges-querytransition-macos.json.gz) covers 18 pending stages from `georgiandigit` through `querytransition` after `columnedges`. Both macOS arm64 builds used experimental features, dummy media and the original 13,596 URLs. Passes went from 10,856 to 10,905. The batch gained 51 pages and lost two, with 73 assertion gains and one loss. On pages both Firefox and Safari pass, it gained 44 and lost one. These are endpoint measurements for the batch.

* The [first repeat](../results/batches/columnedges-querytransition-control-1.json.gz) and [second repeat](../results/batches/columnedges-querytransition-control-2.json.gz) cover both lost pages and the one crash. Both builds still crashed on `navigate-anchor-download.html` in the original run and both repeats.
* `execution-timing/077.html` passed both repeats on both builds. In ten further paired runs, it passed seven times before and nine after.
* `disclosure-styles.html` failed again on the updated build in the second repeat. In the ten further pairs it passed nine times per build. In a separate series of 72 fresh starts per build, it failed 18 times before and 17 after. The test image had the same hash in every failure. The reference produced two different images on both builds. The disclosure triangles and text in the horizontal paragraphs shifted slightly. The failure is intermittent on both builds.

The [unequal-height cases](../bench/column-line-height.html) passed 2 of 9 before column layout and 9 of 9 after it. They still passed 9 of 9 after all 18 pending patches. The [relayout cases](../bench/column-rebalance.html) matched a fresh layout on all 16 checks for each build, including height and column-count changes, insertion and removal. The [earlier line-balancing patch](https://github.com/jonathanKingston/browser-engine-experiments/blob/4d6545a91b8847f67be2746b3b1a5829f971bea2/servo/patches/0858-unevenlines.patch) is no longer needed. Only the import context in `motioncoordbox` changed in the remaining patch files. The active series already includes the HTML parser source.

## Original Linux comparison

The stages from `georgiandigit` to `querytransition` correct earlier ones, or the base engine, where they differ from a specification. The [13,596-page comparison](../results/batches/iteratorremoval-querytransition-linux.json.gz) covers the affected CSS areas, HTML parsing, embedded content, the navigation API, custom elements, MathML and SVG. It gained 49 pages and 72 assertions, and lost three pages with one assertion each. Both builds ran on Linux x86-64. Intermediate stages were not built, so use the replay to isolate one. `anchorcontainer` and `anchorcalcscroll` were later rebased on main's anchor visibility changes, and were measured again in the Mac comparison above.

* `shape-outside-016.html` measures its text before the web font arrives. It failed 9 of 50 repeats before the patches and 8 of 50 after. `execution-timing/077.html` failed 4 of 50 before and 5 of 50 after.
* `content-visibility-web-animation-in-auto-subtree.html` failed once and then passed all 53 repeats on each build, including three reruns of its original group. It expects an animation 1 ms from its end to finish within two frames.
* `back-forward-multiple-frames.html` times out now and then on both builds.
* WPT shows no change for `gradientcontentbox`, `unevenlines`, `svgrootpercentages`, `navdisposeorder`, `pseudosibling`, `startingpseudoparent`, `objectloaddelay` and `querytransition`. Local pages reproduced each of these problems before the patches and passed after them. Chromium 158 agrees with all of them except the dispose order in `navdisposeorder`.
* `querytransition` has a cost. Restyling 20,000 elements in 100 size containers took 80 ms instead of 74 ms, using medians of 12 alternating launches just before main's stages 826–848 were added.
