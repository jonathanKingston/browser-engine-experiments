# Layout of skipped contents

[#107](https://github.com/jonathanKingston/browser-engine-experiments/issues/107) found that `content-visibility: hidden` and `auto` saved no time: the skipped contents were styled, built into boxes and laid out on every pass. `skippedlayout` stops laying out the contents of `hidden`. [`skippedauto`](#content-visibility-auto-skippedauto) does the same for the contents of `auto` that are not relevant to the user.

## What it does

A box that skips its contents has size containment, so its size never depends on them. `IndependentFormattingContext::layout_and_is_cached` now gives such a box its contained size and an empty list of fragments without calling the layout of its contents. The contents keep their boxes and styles.

Script can still ask for geometry inside skipped contents, and the answer must be the one a full layout gives. The queries in `Window` that take a node now go through `layout_reflow_for_node`:

1. Reflow as before.
2. Ask layout for the ancestors of the node whose boxes skip their contents (`query_skipped_contents_left_out`). The answer is empty unless one of them was laid out without its contents.
3. Give each of those elements relayout damage, name them to layout (`lay_out_skipped_contents`) and reflow again. Layout includes the contents of the named boxes in that one reflow.

The contents then stay laid out, in the box's cached layout, until something makes the box lay out again. A later query in the same box costs nothing more. A change inside it drops the cache, and the next layout leaves the contents out again.

For `scrollWidth`, `scrollHeight` and the other scrolling area queries the node itself counts in step 2, because the scrollable area of a box comes from its own contents.

## What is still laid out

- A scroll container. Its scroll position is kept within its scrollable area, which comes from the contents. Without them `content-visibility-081.html` loses the scroll position when the box is shown again.
- A table, a replaced element, and a box that size containment does not apply to.
- `content-visibility: auto`, until `skippedauto`.

## Stale results

These are the ways an old result could be seen, and what prevents each.

- **A cached layout without contents, used for a query.** The box records that its last layout left the contents out (`contents_left_out`). When the box is named for a query, that cached layout is not used.
- **A cached layout with contents, used when they should be left out.** It is a correct layout of the same box, and painting, hit testing and the stacking context tree leave the contents out by style as before. It goes when the box is next damaged.
- **Fragments from before the skip.** The boxes of the contents keep the fragments of their last layout, and a query without a reflow would find them: the intersection check for `content-visibility: auto` read a fragment whose scroll node no longer existed and panicked. After a layout that leaves out contents which the previous layout of that box included, `forget_fragments_left_out` clears the fragments below every such box. It walks the document once, and only after such a layout.
- **The elements named for a query.** The set is cleared after the reflow that used it.
- **Which boxes skip.** A `<button>` with `content-visibility: hidden` skips its contents although its computed `display` is `inline`, so the style alone does not say. Step 2 asks each box with its own flags.

## Checks

- [`content-visibility-check.py`](../bench/content-visibility-check.py) loads fuzzer pages with `content-visibility: hidden` forced onto many boxes in the builds before and after. Each page asks for the geometry of every element, changes the skipping boxes and their contents 6 times (text, width, `content-visibility`, `overflow`, `display`, new static and positioned children, `contain-intrinsic-size` from `0px` to `1e7px`), asks again after each change, and ends with a layout from scratch. 240 pages with 2,609 skipping boxes and 3,542 elements inside them: no crash, and the last incremental layout matches the one from scratch on every page, in both builds. 5 pages differ between two runs of the same build and are left out. On 18 others the only values that differ between the builds are `scrollWidth` or `scrollHeight` of a box that skips its contents, at the first query after a change. See below.
- `servo_fuzz.py --relayout` on 450 pages (`layout`, `mixed`, `dom`) of the build after: all pass.
- WPT, 2,198 pages (`css/css-contain`, `css/cssom-view`, `css/css-anchor-position`, `css/css-position/sticky`, `html/interaction/focus`, `intersection-observer`, `resize-observer`, the hidden attribute, `innerText`, and every page with `content-visibility` or `contain-intrinsic` in its name): 1,773 pass before and 1,775 after. Nothing is lost. `content-visibility-030.html` (an `IntersectionObserver` target inside hidden contents no longer intersects) and `content-visibility-anchor-positioning-002.html` (hidden contents never anchor) are gained. The saved comparison also has `intersection-observer/v2/animated-opacity.html` going from `OK` to `ERROR`. Alone it ends in `ERROR` in 4 of 6 repeats before the entry and in none of 6 after, and an earlier run of the same 2,198 pages did not have the row.

### The scroll size that differs

I reduced one of the 18 pages to a `hidden="until-found"` box with ten descendants. The value that differs is `scrollHeight` of that box, at the first query after script gives an element inside it `content-visibility: hidden` and then `display: inline`. A layout from scratch at that point gives 244 in both builds.

| Script changes kept | Before | After | From scratch |
|---|---:|---:|---:|
| all | 255 | 273 | 244 |
| without `content-visibility: hidden` on the inner element | 255 | 255 | 244 |
| without the `overflow` change on the inner element | 255 | 240 | 240 |

The build before the entry is already wrong here in every row, so the scrollable area of a skipping box was not reliable after incremental layout before this entry. The entry is right in one row where the old build is wrong, and wrong by a different amount in another. The rectangles of the box and of all its descendants are the same in both builds and match a layout from scratch. After the next frame both builds agree with each other and with a layout from scratch.

The fragment trees show where the number comes from. In the tree after the entry, one child of the box (a `position: sticky` `<div>` that script appended) carries a cached scrollable overflow of `[0, 236.28, 240×33]` while its own rectangle is at `y = 203.28`: 33px lower, which is one appended sibling. The tree from scratch has no cached value on that fragment and derives it from the rectangle. So a fragment that layout reused kept the scrollable overflow it had at an earlier position. That is the kind of error the build before the entry also has here; the entry reuses and rebuilds fragments at different moments, so the stale amount differs.

I did not look for where the cached overflow should be cleared when a reused fragment moves. That is open and is not specific to skipped contents. `content-visibility-check.py` does not yet compare scroll sizes with a layout from scratch at every step, which is how this went unnoticed in the build before.

## Timings

Release builds with Servo's own settings, headless at 1024×768, on a 4-core Linux x86-64 container. `head` is the series through `columnflexswitch`. [`mb-contentvis.html`](../bench/compare/pages/mb-contentvis.html) has 1,000 sections of a heading and a grid of 8 paragraphs. Medians in ms over 10 paired rounds, with the median of the per-round ratios and its 95% bootstrap interval. The rounds are in [`mb.jsonl.gz`](../bench/compare/skippedlayout/mb.jsonl.gz).

| Mode | Metric | head | skippedlayout | Ratio (95% interval) |
|---|---|---:|---:|---:|
| `hidden` | relayout after a width change | 65.2 | 1.56 | 40.9 (38.7–41.8) |
| `hidden` | text change in a hidden section | 8.54 | 1.62 | 5.25 (4.63–5.69) |
| `hidden` | build (`innerHTML` and layout) | 294 | 236 | 1.23 (1.17–1.31) |
| `hidden` | peak memory, MB | 381 | 310 | 1.23 (1.22–1.25) |
| `auto` | relayout after a width change | 66.4 | 64.2 | 1.01 (0.98–1.06) |
| `auto` | build | 262 | 268 | 0.98 (0.91–1.03) |
| `visible` | relayout after a width change | 66.4 | 67.1 | 0.98 (0.97–1.02) |
| `visible` | build | 280 | 267 | 1.05 (0.97–1.12) |

The unpatched pin has no `content-visibility`, so it lays the page out as if it were `visible`: 46.7 ms for the relayout against 63.9 ms on `head` (ratio 0.77, interval 0.71–0.82, 5 rounds in `base.jsonl.gz`, pin first in each round).

The issue measured 1.0 ms for the `hidden` relayout in Chrome and 0.8 ms in Firefox. The build is still 20 times theirs, because the hidden contents are still styled and built into boxes.

## Refit on stage 1756

`skippedlayout` was measured on the series through `columnflexswitch`. By 1756 `topanchormode` it no longer applied: three hunks had moved, and `HTMLSelectElement` had gained a caller of `resolved_style_query`, which this entry changes to take the node. The entry was refitted and measured again there, with the same pages and scripts.

- WPT, the same 2,198 pages: 1,796 pass before and 1,798 after, no page or subtest lost. The same two pages are gained.
- `content-visibility-check.py`, 300 pages with 3,166 skipping boxes: every page ends OK on both builds and none differs from its own layout from scratch. 21 pages differ between the builds, close to the rate of the 18 in 240 above. I did not sort those 21 again by what differs.
- `hidden` relayout 67.1 → 1.63 ms (40.1, interval 35–42.5), text change 10.5 → 1.73 ms, build 278 → 247 ms, peak memory 403 → 314 MB. `visible` and `auto` are unchanged. 10 paired rounds, in [`skippedauto/mb.jsonl.gz`](../bench/compare/skippedauto/mb.jsonl.gz) with builds `head` and `skippedlayout`.

## `content-visibility: auto`: `skippedauto`

An element with `content-visibility: auto` skips its contents while they are not [relevant to the user](https://drafts.csswg.org/css-contain-2/#relevant-to-the-user): not close to the viewport, not focused, not selected and not in the top layer. Script already worked that out once per rendering update, for the `contentvisibilityautostatechange` event. Layout ignored it.

### What it does

- `Document::update_content_relevancy` gives layout the set of relevant elements (`Layout::set_relevant_auto_contents`). Layout answers with the elements that changed, and script gives those relayout damage.
- Layout keeps the boxes of `auto` elements in `AutoVisibilityBoxes`. After the box tree is updated and before any layout, of the whole tree or of one layout root, it sets `FragmentFlags::CONTENTS_NOT_RELEVANT` on the boxes that are not in the set. An element that script has not checked yet is not in the set, so it starts skipped.
- `has_containment` adds size containment for a box with that flag, and `skips_contents_or_is_not_relevant` is asked where `skippedlayout` asked `skips_contents`. The rest is the path that `hidden` already takes: contained size, no contents, and a forced layout of the contents for a query.
- The fragments copy the flag, so fragmentation treats the box as monolithic and never asks about contents that are not there.
- A box whose contents are not relevant does not record a last remembered size. It keeps the one from when they were laid out.
- The relevance update moved from after the last layout of a rendering update to before the resize observers. An element is then checked in the frame in which it gets its box, and that frame paints its contents if they are close to the viewport.
- Close to the viewport is measured from the overflow clip edge, not the border box. `overflow-clip-margin-007` and `-012` in WPT show contents far outside their box, and [`auto-clip-margin.html`](../bench/auto-clip-margin.html) changes the margin from script.
- Every scroll into view (`scrollIntoView`, focus, fragment navigation) first makes the `auto` ancestors of its target relevant, checked or not, so that the scroll goes to the position that the target has with its contents laid out.

### Where it differs from the specification

[Update the rendering](https://html.spec.whatwg.org/multipage/#update-the-rendering) lays out again only for elements that are checked for the first time. An element that it has checked waits for the next update. Here one update goes on for up to 10 rounds while a round finds more contents close to the viewport, also among the elements checked before. After the first round an element can only become relevant, so two groups of elements cannot push each other in and out of view for ever. `content-visibility-intrinsic-size-001.html` has two such groups and timed out without that rule. `compat_content_relevancy_rounds_enabled=false` goes back to one round an update. It is in [the list of differences](specification-differences.md).

### Stale results

- Script changes the set: layout returns the changed elements and each gets relayout damage. The flag is set before layout, never during it.
- A box that is rebuilt has no flag. The pass before layout sets it from the set, which is keyed by node and outlives the box.
- `content-visibility` changes to or from `auto`: the style change already rebuilds or lays out the box, and the flag is only set while the style is `auto`.
- A subtree laid out from a layout root, such as a dialog in the top layer, did not pass the first place the flag was set. `content-visibility-with-top-layer-005.html` caught that. The flag is now set before both kinds of layout.
- `display: none` on the root and back: the set is kept, and elements without a box are dropped from it at the next relevance update.
- Fragmentation: a multi-column box asked the fragment whether it had size containment, the fragment did not know about relevance, and a forced layout of the contents moved the breaks. Fuzz page `layout` 83 showed it. The fragment now has the flag.

### Checks

- WPT, the 2,198 pages of the `skippedlayout` comparison, with `skippedlayout` before, on the series through 1756 `topanchormode`: 1,798 pass before and 1,806 after, no page or subtest lost. Gained: `content-visibility-048`, `-072`, `-size-containment-001`, `-vs-scrollIntoView-002`, `-with-top-layer-006`, `-with-popover-top-layer-006`, `contain-intrinsic-size/auto-003` and `auto-012`, and `css-view-transitions/content-visibility-auto-shared-element.html`.
- [`content-visibility-check.py --auto`](../bench/content-visibility-check.py) on 300 fuzz pages (`layout`, `mixed` and `dom`, seeds 20 to 119): 3,069 `auto` boxes over 12,564 steps. Every page ends OK on both builds, and no page differs from its own layout from scratch. 202 pages differ between the builds, which they must: boxes that are far from the viewport now have their contained size.
- The same script without `--auto` on 90 pages, on the builds through `timerclear`: 5 pages differ between the builds, each one a page whose own styles use `auto`. One page differs from its own fresh layout on both builds alike (`dom` 218, a MathML element).
- `scripts/servo_fuzz.py --relayout`, 450 pages: 449 OK. `dom` 100 reports a stale layout in 2 of 5 runs, as it does on `skippedlayout` and in 1 of 4 runs on the series without either entry, so it is not from these entries. The fuzzer and the check script waited a frame while the root had `display: none`. That frame drops every element from the set, so the layout from scratch started with everything skipped while the layout before it had relevant boxes. Both now leave that frame out on a page with an `auto` element. With the frame the fuzzer reported a stale layout on at least 11 of the 450 pages on this build.

### Timings

Same machine and page as above, on the series through 1756 `topanchormode`. Medians in ms over 10 paired rounds of the three builds, from [`skippedauto/mb.jsonl.gz`](../bench/compare/skippedauto/mb.jsonl.gz).

| Mode | Metric | skippedlayout | skippedauto | Ratio (95% interval) |
|---|---|---:|---:|---:|
| `auto` | relayout after a width change | 71.1 | 2.03 | 33.2 (30.1–41.2) |
| `auto` | text change in a section off screen | 11.2 | 2.03 | 5.45 (4.66–6.16) |
| `auto` | build (`innerHTML` and layout) | 311 | 254 | 1.18 (1.09–1.35) |
| `auto` | peak memory, MB | 478 | 338 | 1.42 (1.4–1.43) |
| `auto` | scroll frame, median | 14.6 | 14.1 | 1 (0.93–1.23) |
| `hidden` | relayout after a width change | 1.63 | 1.6 | 1.03 (0.97–1.15) |
| `hidden` | build | 247 | 252 | 0.94 (0.89–1.05) |
| `visible` | relayout after a width change | 70.8 | 68.2 | 1.01 (0.97–1.08) |
| `visible` | build | 297 | 307 | 0.99 (0.91–1.09) |

On the series through `timerclear`, where the entry was first measured, the `auto` relayout went from 67.2 to 1.71 ms (38.7, interval 36.7–41.7).

### Limits

- Each relevance update asks for the bounding box of every `auto` element. That is one query an element in each rendering update, as before this entry.
- A grid or flex container sizes a skipped `auto` item through the same contained size as a `hidden` one. No fuzz page with explicit grid tracks differed, but the fuzzer makes few of them.
- What `skippedlayout` still lays out, such as a scroll container, is laid out for `auto` too.
- The queries that view transitions and anchor positioning make (`view_transition_elements_query`, `anchored_style_query`) reflow without forcing skipped contents. They arrived with stages 1700 to 1756 and no page in these checks reaches them inside skipped contents.

## Still open in #107

- The style traversal still enters skipped contents, and box construction still builds them. That is the remaining cost of the build, which is still about 20 times that of Chrome and Firefox for both `hidden` and `auto`. Stopping the traversal needs a change in Stylo, and every forced query then has to style and build the contents first.
- A scroll container that skips its contents still lays them out.
- Done in `checkvisibilityauto`: `checkVisibility({contentVisibilityAuto: true})` returns false under an `auto` ancestor whose contents the last rendering update did not find relevant, or has not checked yet. It reads `Document::content_relevancy`, the same state that layout is given, and does not run a relevance update of its own. WPT, the same 2,198 pages with `skippedauto` before: 1,806 → 1,811, nothing lost; `cssom-view/checkVisibility.html` gains 2 subtests and 8 more come from pages that use the method to see whether contents are skipped.
