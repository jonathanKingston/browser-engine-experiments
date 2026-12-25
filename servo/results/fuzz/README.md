# Servo fuzzing

[`scripts/servo_fuzz.py`](../../../scripts/servo_fuzz.py) ran 9,880 generated pages in headless servoshell on 21 December 2026. The binary was the full series through `nthof`, built for Linux x86-64. We replayed the failures on the unpatched pin. The harness starts a new browser for each page and enables Servo's experimental web platform features.

The last 2,500 pages also compared the final layout with one rebuilt from nothing. A box that moves was left stale by incremental layout. This needs no reference browser, but it cannot tell which of the two layouts is right.

The first run used stage 393, `nthof`, on Servo `d7997db411`. The eight stages from `motionscale` to `iframeinsert` fix what was still failing at `webcodecsaudiodecoder`. All 13 original pages, and two smaller ones written while finding the causes, now finish with the same layout as a fresh one. The [measurement notes](../../notes/fuzzing.md) have the WPT comparison.

## Causes and fixes

The file names record the first result. Pages named `ours` passed on the unpatched pin, but three of them have a cause that is in upstream Servo as well. The table page shares it with two of the `base` pages. For `ours-vertical-remove` and `ours-table-column`, the smaller [base-contents-size](base-contents-size.html) and [base-column-boxes](base-column-boxes.html) also fail on the pin.

| Page | Problem | Cause | Fixed by |
|---|---|---|---|
| [ours-motion-hang](ours-motion-hang.html) | Script thread never returns | The motion path code asks kurbo for a fixed accuracy of 0.001. On a path 1e18 long that is less than an f64 can represent, and the solver has no iteration limit. | `motionscale` |
| [ours-table-unset](ours-table-unset.html), [base-inline-cell-rect](base-inline-cell-rect.html), [base-caption-remove](base-caption-remove.html) | Stale layout | Layout did not record the box of an anonymous table inside an inline, so changes to its contents never cleared its caches. In upstream Servo too. | `inlinetableslot` |
| [ours-vertical-remove](ours-vertical-remove.html) | Stale layout | An element with `display: contents` dropped the content size change coming from its children. In upstream Servo too. | `contentssize` |
| [ours-mathml-append](ours-mathml-append.html), [ours-mathml-insert](ours-mathml-insert.html) | Stale layout | A table cell rebuilt in place lost its table cell formatting context. Multicolumn and MathML styles then applied to the cell. The insert page already passed at stage 566. | `cellrebuild` |
| [ours-scroll-tree-panic](ours-scroll-tree-panic.html), [ours-table-column](ours-table-column.html) | Panic in `display_list.rs`, stale layout | An `mspace` or table column stops rendering its contents, but their boxes still referred to the previous fragment tree. The column case is in upstream Servo too. | `unrenderedboxes` |
| [base-canvas-panic](base-canvas-panic.html) | Panic in Vello 0.4 | A finite f64 coordinate became infinite as an f32. | `canvasrange` |
| [base-document-open](base-document-open.html) | Document left empty | Reopening a script-created document marked its parser as aborted, so later writes returned early. | `reopendocument` |
| [base-iframe-move](base-iframe-move.html) | Second iframe shrinks to 4 by 23 pixels | Layout ran before the second iframe had a browsing context, and nothing marked it for layout afterwards. | `iframeinsert` |
| [ours-insert-rule](ours-insert-rule.html) | Stale layout | A change to `line-break` did not rebuild text. | `linechange`, stage 463 |
| [ours-column-static](ours-column-static.html) | Stale layout | A box without insets lost its move to a later column when a cached layout was used again. [More about it](../../notes/column-static-positions.md#the-same-bug-in-mathml). | `columnstatic` |

The series already fixed one crash the fuzzer found on the unpatched pin, a message port closed while it is being transferred.

## After the fixes

On 1,000 layout and MathML pages with new seeds, the fixes cut stale layouts from 12 to three. This compared stage 566 with and without the eight patches, on Servo `d7997db411`. All three also failed without them. Two reduce to the same bug, which is in upstream Servo as well: a `replaceWith()` call on a page with nothing visible leaves the root element at 0 by 0 pixels. The third did not reproduce when reduced.

## Second round

The seven page types missing from the check above ran next: 2,800 new pages, 400 of each, at the end of the first eight fixes. There were no crashes. Nine pages failed, and all nine also failed on the unpatched `d7997db411` pin, one of them in only one of three replays.

| Page | Problem | Cause | Fixed by |
|---|---|---|---|
| [base-hidden-children](base-hidden-children.html) | Root element 0 by 0 pixels, seven of the nine pages | Changing the children of a `display: none` element rebuilt the root box but skipped layout. | `hiddenchildren` |
| [base-absolute-padding](base-absolute-padding.html) | Stale percentage padding | An absolutely positioned box reused its old fragment when only the content size matched. | `absolutesides` |
| [base-removeformat-host](base-removeformat-host.html) | `removeFormat` hangs or removes the editing host | The candidate check did not require the element to be editable, as the specification does. | `removeformathost` |

The first of these is also the `replaceWith()` bug above.

A third run covered all nine page types with 250 new pages each. It used all 11 fixes on stage 824, still on `d7997db411`. Of the 2,250 pages, two had stale layouts and none hung or crashed. Both also fail without `hiddenchildren`, `absolutesides` and `removeformathost`, and neither is fixed.

- `mixed-700183`, saved unreduced as [base-image-height](base-image-height.html): removing an image next to an emoji leaves the old page height. It also fails on the unpatched pin.
- `layout-700183`: a nested table with padding of 10 million pixels changes size. The unpatched pin passes, so an earlier stage probably causes it.

## How it works

Each page comes from a page type and a seed, so the same pair always gives the same page. The generator writes random CSS rules, then a tree of up to about 60 elements, then a list of script steps that change them. Three quarters of the CSS declarations on a page come from 14 properties picked for that page, which makes features meet more often than an even spread would. Values include ordinary, empty, huge and invalid ones.

A page fails if the browser panics, exits or hangs. With `--relayout` it also fails if any box moves by more than a pixel once the root element has been hidden and shown again. A page's `ResizeObserver` stops changing sizes before this comparison, because hiding the root can call it for the first time. `--reduce` deletes lines while the page still fails in the same way. It reads the page saved in `--out` when there is one, and makes it from the seed otherwise.

Failures are grouped by a signature: the place and message of a panic with its numbers removed, the first frame below the crash handler for a signal, or the name of the first element that moved for a stale layout. A reduced page keeps the signature of the page it started from.

SVG and MathML trees start with an `svg` or `math` element, so that the HTML parser puts them in their namespace. Before that change about a fifth of the elements on `svg` and `mathml` pages were in it, and now about nine in ten are; the others are HTML inside `foreignObject`, `mtext` and `annotation-xml`. The seeds named in these results and in the notes came first. A `layout`, `typed`, `edit`, `canvas` or `idb` seed still gives the same page. An `svg`, `mathml`, `mixed` or `dom` seed gives a different one, so replay those from a saved page.

To cover a new feature, add its properties to `PROPS`, or its elements and attributes to the matching lists. For a new page type, add its name to `KINDS` and its steps to `Gen`.

The comparison only finds layouts that change. If the first and the fresh layout are wrong in the same way, the page passes. Comparing with another browser would find some of these.

## Repeat

```sh
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/iframeinsert" --out .runs/fuzz --count 100
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/iframeinsert" --out .runs/fuzz --kinds layout mathml --relayout
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/iframeinsert" --out .runs/fuzz --replay servo/results/fuzz/*.html
```

Pass `--reduce KIND-SEED` to minimize a failure. A replay reports `DIFF` for a stale layout or, in `base-document-open`, the missing document.
