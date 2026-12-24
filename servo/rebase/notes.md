# Rebase notes

The target is Servo `158dd1a988` with Stylo `231ee85f10`. Each entry covers one resolved stage.

## sizing

Upstream sizes replaced boxes in the writing mode of their containing block. `ReplacedContents::layout`, `preferred_aspect_ratio` and `tentative_block_content_size` take that writing mode, and the inline content sizes read it from the constraint space. Stylo now enables the `contain-intrinsic-size` properties in Servo behind its own `layout.css.contain-intrinsic-size.enabled` preference, which Servo does not set.

* The Stylo half is dropped. Servo sets Stylo's new preference from `layout_css_contain_enabled`, so the properties are still enabled together with containment.
* `ComputedValuesExt::contained_size` keeps its signature and the box's own axes, because eight later stages call it. `ReplacedContents::contained_size` maps an axis of the target writing mode to the box's own axis for the three replaced paths.
* The natural ratio is still suppressed by containment on the box's own inline axis. That hunk merged without a conflict but needed upstream's new argument.

Built on Linux by the build workflow with `containment` before it, on the saved pair's 228 URLs. It keeps all 608 saved gains and has the same 66 lost assertions, with no new loss. It gains 35 more assertions on `contain-intrinsic-size-028.html` and `contain-intrinsic-size-logical-003.html`.

Recheck a replaced box with size containment whose writing mode is orthogonal to its containing block. The pinned series sized it in its own axes. When Servo adds a preference for `contain-intrinsic-size`, drop the line in `components/config/prefs.rs`.

## orthogonal

Upstream had refactored containing-block stretch sizing, aspect-ratio and intrinsic-size handling, and the style-recalculation entry point, so the original orthogonal hunks no longer matched the current helpers and signatures. The resolution kept those upstream helpers, adapted the orthogonal logic to swap content and padding-border sizes into the parent axes and clear baselines, used the viewport size in the box's own writing mode as the fallback through the new stretch and content-size paths, excluded native widgets from orthogonal treatment, and threaded the device-change flag through style recalculation to invalidate affected orthogonal contributions. Please recheck floats, nested orthogonal blocks, and existing native widgets, especially shrink-to-fit and intrinsic sizing and viewport-change invalidation, before removing the viewport fallback.

Resolved by `glimmer_1_5` through `servo_resolve.py --chat` in one attempt and 5.4 minutes, with the type check on. Nothing has built it or run its saved comparison yet.

Resolved by a model that was shown each conflict and each compiler message in turn. It reported:

* `servo/components/layout/flow/mod.rs`, line 2,023: Kept the stage's swapped `padding_border_sums` and upstream's `containing_block_writing_mode` argument and formatting.
* `servo/components/layout/flow/mod.rs`, line 2,644: Kept the stage's `flow_stretch_sizes`, orthogonal swapping, and local `content_box_sizes`/`padding_border_sums`, and kept upstream's `container_writing_mode` argument to `preferred_aspect_ratio`.
* `servo/components/layout/formatting_contexts.rs`, line 410: Kept upstream's `preferred_aspect_ratio` call with `containing_block_writing_mode` and the stage's orthogonal-vs-inline dispatch for `constraint_space`.
* Fix 1: Upstream added a `containing_block_writing_mode` argument to `ConstraintSpace::new`, but the stage's `orthogonal_content_sizes` still called it with three arguments, so it now passes `containing_block.style.writing_mode`.

## absolute

Upstream's version of the positioned sizing code solved the inline and block axes directly with the containing-block solvers and left orthogonal flows as a TODO, so the stage's older solver wiring did not apply cleanly. The resolution detects orthogonality with is_orthogonal_to, swaps the inline and block sizing solvers for automatic, stretch and computed-size resolution and swaps the laid-out content size before margin solving, while keeping inset and margin solving in the containing-block axes and leaving the content-measurement calls on containing_block_writing_mode. Recheck orthogonal insets, alignment, replaced boxes and floats, especially whether content measurement should follow the positioned box's writing mode rather than containing_block_writing_mode and whether swapped sizing still resolves correctly against the containing-block LogicalAxis.

Resolved by a model that was shown each conflict and each compiler message in turn. It reported:

* `servo/components/layout/positioned.rs`, line 687: I kept the stage's `orthogonal` definition for the later solver swaps and upstream's `preferred_aspect_ratio` call with `containing_block_writing_mode`, dropping the stage's pre-swapped `padding_border_sums` since upstream now handles orthogonality inside that function.
* `servo/components/layout/positioned.rs`, line 749: Kept the stage's `block_sizing`/`inline_sizing` substitutions from the second side and upstream's `containing_block_writing_mode` argument from the first side.
