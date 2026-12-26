# Bounded balancing component checks

Run from the experiments repository root:

```sh
cargo run --offline --release --manifest-path servo/bench/balancework/component/Cargo.toml
```

`before.rs` and `after.rs` extract `MeasuredSegment`, `Paragraph`, and the paragraph
algorithm from `components/layout/flow/inline/balance.rs`. The before tree is
`56ea2576f83b542ecae75f4b8aab4e14d5bffbc4`; the after tree is the Servo tree recorded
in `servo/pending/balancework/stage.json`. The only algorithm instrumentation is
a segment-visit counter. The fixture supplies minimal support types and a
`Clone` derive; arithmetic uses the real `app_units` crate. Source MPL notices
are retained.

The assertions cover:

- 40 paired small, empty, tiny-width and huge-width cases: exact optimizer choices
  remain unchanged through the threshold.
- Three paired zero/tiny-width cases with negative hanging indentation: the new
  fallback still improves balance and preserves the baseline line count.
- Seven paired cases above the segment threshold with varying cloned inline-box
  edges: chosen breaks remain valid at the original width, preserve the original
  greedy line count, and never increase variance. Their greedy line counts are
  deliberately nonmonotonic in available width, so these checks do not assume a
  globally optimal width search.
- 15 larger cases, including first-line scaling, offset paragraph ranges, line-end
  advances, whitespace, ellipsis and tiny widths: valid breaks, preserved line
  count, non-increasing variance and a linear segment-visit budget.
- Five bounded before/after scaling comparisons, up to 16,000 segments.

The cloned-edge pattern is a synthetic measured-segment fixture; it does not
claim that a particular DOM generates those exact edge values. The helper
validates each selected break with the original available width, and checks
that the algorithm restores that width. Its work budget allows the initial
measurements and up to 32 linear width-search passes. Printed wall times are
informational, not controlled browser benchmarks or conformance results.

The width-35/36 cloned-edge cases also expose a known quality limitation: exact
optimization reduces the squared-deviation sum from 20.6667 to 8.6667, while the
bounded fallback retains the greedy breaks. The fallback's checks guarantee
valid, non-worsening choices, not that every available improvement is found.
This synthetic limitation is recorded separately from browser conformance.
