# Servo fuzzing

[`scripts/servo_fuzz.py`](../../../scripts/servo_fuzz.py) ran 9,880 generated pages in headless servoshell on 21 December 2026. The binary was the full series through `nthof`, built for Linux x86-64. We replayed the failures on the unpatched pin. The harness starts a new browser for each page and enables Servo's experimental web platform features.

The last 2,500 pages also compared the final layout with one rebuilt from nothing. A box that moves was left stale by incremental layout. This needs no reference browser, but it cannot tell which of the two layouts is right.

## Only with our patches

| Page | Result | Notes |
|---|---|---|
| [ours-motion-hang](ours-motion-hang.html) | Script thread never returns | `sample` in `motion.rs` (`motionpath`) passes a fixed accuracy of 0.001 to kurbo's `inv_arclen`. On a long enough curve the solver's tolerance falls below what an f64 can represent, and its loop has no iteration limit. A coordinate of 1e16 finished and 1e18 did not. |
| [ours-scroll-tree-panic](ours-scroll-tree-panic.html) | Panic in `display_list.rs:547` | A fragment refers to a scroll tree node that no longer exists. It needs `:has()`, MathML and `offset-path` together. The cause is not known. |
| [ours-table-unset](ours-table-unset.html) | Stale layout | Removing `all: unset` from a table leaves its row group with an empty box. |
| [ours-insert-rule](ours-insert-rule.html) | Stale layout | Inserting a rule leaves the page one line short. |
| [ours-vertical-remove](ours-vertical-remove.html) | Stale layout | Removing an element from vertical text leaves the page one line short. |
| [ours-table-column](ours-table-column.html) | Stale layout | A child keeps its position after its parent becomes a table column. |
| [ours-mathml-append](ours-mathml-append.html), [ours-mathml-insert](ours-mathml-insert.html) | Stale layout | Moving MathML elements leaves the old height. The unpatched pin has no MathML layout, so this is a gap in new code, not a regression. |

## Also on the unpatched pin

Chromium handles the last four of these as expected. The canvas page was not compared.

| Page | Result |
|---|---|
| [base-canvas-panic](base-canvas-panic.html) | `fillRect` with a huge coordinate and `copy` compositing panics in Vello 0.4 (`strip_bbox` overflows u16). |
| [base-document-open](base-document-open.html) | A second `document.open()` and `write()` leaves the document empty. |
| [base-inline-cell-rect](base-inline-cell-rect.html) | `getBoundingClientRect()` returns zeros for a table cell in an inline after its `order` changes. |
| [base-iframe-move](base-iframe-move.html) | Moving a container with two iframes shrinks the second to 4 by 23 pixels. |
| [base-caption-remove](base-caption-remove.html) | Removing the contents of an inline table caption keeps the old width. |

The series already fixes one crash the fuzzer found on the unpatched pin, a message port closed while it is being transferred.

## Repeat

```sh
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/nthof" --out .runs/fuzz --count 100
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/nthof" --out .runs/fuzz --kinds layout mathml --relayout
python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/nthof" --out .runs/fuzz --replay servo/results/fuzz/*.html
```

Pass `--reduce KIND-SEED` to minimize a failure. A replay reports `DIFF` for a stale layout or, in `base-document-open`, the missing document.
