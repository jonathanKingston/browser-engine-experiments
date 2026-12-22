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

The series already fixed one crash the fuzzer found on the unpatched pin, a message port closed while it is being transferred.

## After the fixes

On 1,000 layout and MathML pages with new seeds, the fixes cut stale layouts from 12 to three. This compared stage 566 with and without the eight patches, on Servo `d7997db411`. All three also failed without them. Two reduce to the same bug, which is in upstream Servo as well: a `replaceWith()` call on a page with nothing visible leaves the root element at 0 by 0 pixels. The third did not reproduce when reduced.

## Repeat

```sh
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/iframeinsert" --out .runs/fuzz --count 100
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/iframeinsert" --out .runs/fuzz --kinds layout mathml --relayout
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/iframeinsert" --out .runs/fuzz --replay servo/results/fuzz/*.html
```

Pass `--reduce KIND-SEED` to minimize a failure. A replay reports `DIFF` for a stale layout or, in `base-document-open`, the missing document.
