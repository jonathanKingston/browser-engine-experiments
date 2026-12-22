# Stale layout found by fuzzing

The eight stages from `motionscale` to `iframeinsert` fix bugs that the [fuzzer](../results/fuzz/README.md) found by comparing the layout after script changes with a fresh one. They were first built one at a time on stage 566. The 13 reduced pages and seven smaller ones went from three passing after the first patch to all 20 after the last, and no page that passed at one stage failed at a later one. Since then only `iframeinsert` has changed. Its line moved with the code that `objectchild` now shares between iframes and objects. On `webcodecsaudiodecoder`, 13 of the 15 saved pages still fail. All 15 pass at `iframeinsert`.

On 4,173 WPT pages for tables, sizing, columns, MathML, canvas, iframes, objects and other areas the patches touch, `webcodecsaudiodecoder` passes 3,409 and `iframeinsert` passes 3,409. This pair was measured on Linux x86-64. We also repeated pages that changed, eight times on each of several nearby stages. `contain-intrinsic-size/auto-007` is a real gain: it passed none of 32 runs without the patches and all 32 with them. Four other pages change between runs with or without the patches: `caption-orthogonal-margin-in-table-block-axis`, `form-control-in-inline-content-intrinsic-size-001`, `mo-lspace-rspace-with-positive-scriptlevel` and `document-write/iframe_005`.

## Second round

A second round led to `hiddenchildren`, `absolutesides` and `removeformathost`. Each was built separately on the eight stages above, before the move to Servo `875075355c`. Every stage fixed only its own reduced pages. `absolutesides` has since been adapted to the visibility check that `nooverflow` adds to the same condition.

On 2,026 WPT pages for positioning, display, CSSOM View, anchor positioning, popovers and editing, `iframeinsert` and `removeformathost` each pass 1,392, with the same result for every assertion. This pair was also measured on Linux x86-64.
