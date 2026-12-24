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

Resolved by `glimmer_1_5` through `servo_resolve.py --chat` in one attempt and 5.4 minutes, with the type check on. Its saved comparison then showed one page that this resolution broke, `css/css-writing-modes/sizing-percentages-replaced-orthogonal-001.html`. Upstream now sizes a replaced box in its containing block's axes, by passing that block's writing mode to the aspect ratio, the natural sizes and the replaced layout. The stage still swapped an orthogonal image's sizes into its own axes, so the image came out with its width and height exchanged. `is_orthogonal_to` now leaves replaced boxes out, as it does native widgets, and upstream's code sizes them. The stage keeps its swap for boxes with a flow of their own.

With that change, a build on an 18-core Mac matches the saved comparison on all 1,332 URLs: the same 321 pages gained and the same 4 lost. The `absolute` stage built after it also matches its saved comparison on 2,394 URLs.

The build workflow's Linux runner differs from the saved comparison on 8 more pages, and it differs on the same 8 when it builds the stage on the old pin, so they are not from the rebase:

* `ch-units-vrl-003.html`, `ch-units-vrl-004.html` and `sideways-lr-main-axis.html` fail after the stage there.
* `sizing-orthog-vlr-in-htb-019.xht`, `sizing-orthog-vrl-in-htb-019.xht`, `float-rgt-orthog-htb-in-vlr-003.xht` and `float-rgt-orthog-htb-in-vrl-003.xht` compare against an absolutely positioned orthogonal box, and pass there once `absolute` is applied.
* `text-combine-upright-sideways-002.html` already passes there before the stage.

Resolved by a model that was shown each conflict and each compiler message in turn. It reported:

* `servo/components/layout/flow/mod.rs`, line 2,023: Kept the stage's swapped `padding_border_sums` and upstream's `containing_block_writing_mode` argument and formatting.
* `servo/components/layout/flow/mod.rs`, line 2,644: Kept the stage's `flow_stretch_sizes`, orthogonal swapping, and local `content_box_sizes`/`padding_border_sums`, and kept upstream's `container_writing_mode` argument to `preferred_aspect_ratio`.
* `servo/components/layout/formatting_contexts.rs`, line 410: Kept upstream's `preferred_aspect_ratio` call with `containing_block_writing_mode` and the stage's orthogonal-vs-inline dispatch for `constraint_space`.
* Fix 1: Upstream added a `containing_block_writing_mode` argument to `ConstraintSpace::new`, but the stage's `orthogonal_content_sizes` still called it with three arguments, so it now passes `containing_block.style.writing_mode`.
