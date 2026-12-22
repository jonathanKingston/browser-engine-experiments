# Stale layout found by fuzzing

Stages 849–856 fix bugs that the [fuzzer](../results/fuzz/README.md) found by comparing the layout after script changes with a fresh one. They were first built one at a time on stage 566. The 13 reduced pages and seven smaller ones went from three passing after the first patch to all 20 after the last, and no page that passed at one stage failed at a later one. The patches are unchanged since. On stage 848, 13 of the 15 saved pages still fail. All 15 pass at stage 856.

On 4,130 WPT pages for tables, sizing, columns, MathML, canvas, iframes and other areas the patches touch, stage 848 passes 3,371 and stage 856 passes 3,372. This pair was measured on Linux x86-64. We also repeated pages that changed, eight times on each of several nearby stages. `contain-intrinsic-size/auto-007` is a real gain: it passed none of 32 runs without the patches and all 32 with them. Four other pages change between runs with or without the patches: `caption-orthogonal-margin-in-table-block-axis`, `form-control-in-inline-content-intrinsic-size-001`, `mo-lspace-rspace-with-positive-scriptlevel` and `document-write/iframe_005`.

A second round led to stages 857–859. Each was built separately on the eight stages above, before the move to `875075355c`. Every stage fixed only its own reduced pages.

On 2,026 WPT pages for positioning, display, CSSOM View, anchor positioning, popovers and editing, stages 856 and 859 each pass 1,375, with the same result for every assertion. This pair was also measured on Linux x86-64.
