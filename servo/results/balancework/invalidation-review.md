# Balance-work invalidation and state-lifetime review

Reviewed Servo tree `b5313fdb7f3bd4366191dea0ae2dfda1cd966e15` against
`56ea2576f83b542ecae75f4b8aab4e14d5bffbc4`. The diff adds 67 lines only to
`components/layout/flow/inline/balance.rs`.

**No new invalidation trigger or persistent-state cleanup is needed for this
patch.** It selects breaks from the existing current-layout measurements. The
1,024-segment threshold is derived from those measurements; there is no new
style, DOM, external, or cached input. The signed virtual search width is local
to `Paragraph` and never changes the containing block or its layout-cache key.

Source references below use this exact candidate tree:

- Entry: `flow/mod.rs:1593` dispatches inline block contents to
  `InlineFormattingContext::layout`. `flow/inline/mod.rs:3396` obtains current
  clamp state, and `:3403` chooses fresh measuring passes or `LineBreaks::Greedy`.
  Every measurement begins with `LineBreaks::Measure(Default::default())` at
  `:3415`; final layout consumes the newly computed value at `:3423`.
- Lifetime: `LineMeasurement` and `BalancedBreaks` are pass-local structures
  (`flow/inline/balance.rs:52`, `:66`), held by the temporary
  `InlineFormattingContextLayout.line_breaks` (`flow/inline/mod.rs:1387`), not
  persistent `InlineFormattingContext`. `BalancedBreaks::new` starts an empty
  vector (`balance.rs:233`) and resets `committed_segments` to zero (`:277`).
  `layout_lines` returns its state at `mod.rs:3722`; public `layout` keeps only
  `.0` at `:3434`, dropping the state after final layout. Switching balance off
  or crossing either threshold cannot retain an old break vector.
- Local search state: both early returns in `balance_by_width` (`balance.rs:311`,
  `:314`) occur before changing `available_size`. All normal paths after search
  restore it at `:336`; only a strictly improved candidate appends breaks at
  `:338`. The fallback is reached after line-count checks and ellipsis/range
  preparation, at `:420`.
- First-line measurement: `balance.rs:180` measures the ordinary IFC and `:183`
  separately measures its first-line copy. `:225` rejects unstable or mismatched
  segment counts/forced-break boundaries. `layout_lines` suppresses recursive
  first-line switching during measurements (`mod.rs:3455`). Final layout
  resumes the original IFC via `first_line.rs:466`, clearing pending segment,
  inline-box-stack, cloned-edge, wrap-opportunity and caret state at `:477`.
  Its existing balanced committed-segment cursor continues across the same
  paragraph; the patch does not alter this handoff.
- Fragment cleanup: each `layout_lines` pass clears inline-box and ruby fragment
  lists at `mod.rs:3450`. First-line copies route DOM-query fragments to the
  original inline box (`inline_box.rs:128`), so the final pass's original-box
  clearing removes measurement fragments. Local search creates no fragments.
  Existing first-line pseudo-box internals are outside the changed selection
  algorithm; this is not an audit of every pre-existing fragment-cache path.
- Clamp retries: `flow/mod.rs:935` restarts clamped contents with a fresh
  sequential state, truncates prior positioning results at `:940`, then calls
  the same block-container layout entry at `:943`. Measurement records line
  limits (`inline/mod.rs:2784`) and ellipsis advance (`inline/line_clamp.rs:81`);
  the balancer splits forced paragraphs and preserves the clamp endpoint
  (`balance.rs:237`, `:271`). Discarded block/inline contents use existing
  `DiscardFragments` paths (`flow/line_clamp.rs:107`, `:142`).
- Build/rebuild: `inline/construct.rs:1095` finishes builders through
  `InlineFormattingContext::new_with_builder`; normal and first-line IFCs are
  initialized at `inline/mod.rs:3313` and `:3334`, without persistent balance
  state. Independent formatting-context rebuilds replace contents and dirty
  fragment/intrinsic caches (`formatting_contexts.rs:189`, `:205`); same-context
  rebuilds replace contents and clear caches (`same_formatting_context_block.rs:92`,
  `:170`). The partial kept-child path only retains block-level boxes, not an IFC
  whose text could absorb new inline content (`flow/construct.rs:1229`).
- Existing invalidation: first-line/first-letter content or style changes force
  box damage (`traversal.rs:634`), with dirty roots expanded to the applicable
  ancestor (`:484`). Preserved boxes have fragment caches invalidated at `:888`
  or `:915`, and style references repaired at `:958`. Inline-size cache reuse
  requires the same inline size (`layout_box_base.rs:655`). Stylo marks
  `text-wrap-style` as layout-affecting (`style/properties/longhands.toml:4324`)
  and its default restyle class is `rebuild_box` (`style/properties/data.py:348`),
  which produces `RELAYOUT` (`style/servo/restyle_damage.rs:230`).
- Unstable segment exclusions remain unchanged: emergency wraps mark measurement
  unstable (`inline/overflow_wrap.rs:167`, `:274`), as do position-dependent tab
  advances (`inline/text_run.rs:1285`). Forced breaks record a new paragraph
  boundary (`inline/mod.rs:2427`). The new optimizer cannot bypass these guards.

This source review supports the pending patch's state/invalidation design. The
paired scripted mutation/fresh-layout and WPT results provide separate runtime
coverage; this review does not convert the known bounded-search quality
limitation into full conformance.
