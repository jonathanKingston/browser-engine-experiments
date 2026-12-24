# Rebase notes

The target is Servo `158dd1a988` with Stylo `231ee85f10`. Each entry covers one resolved stage.

## sizing

Upstream sizes replaced boxes in the writing mode of their containing block. `ReplacedContents::layout`, `preferred_aspect_ratio` and `tentative_block_content_size` take that writing mode, and the inline content sizes read it from the constraint space. Stylo now enables the `contain-intrinsic-size` properties in Servo behind its own `layout.css.contain-intrinsic-size.enabled` preference, which Servo does not set.

* The Stylo half is dropped. Servo sets Stylo's new preference from `layout_css_contain_enabled`, so the properties are still enabled together with containment.
* `ComputedValuesExt::contained_size` keeps its signature and the box's own axes, because eight later stages call it. `ReplacedContents::contained_size` maps an axis of the target writing mode to the box's own axis for the three replaced paths.
* The natural ratio is still suppressed by containment on the box's own inline axis. That hunk merged without a conflict but needed upstream's new argument.

Built on Linux by the build workflow with `containment` before it, on the saved pair's 228 URLs. It keeps all 608 saved gains and has the same 66 lost assertions, with no new loss. It gains 35 more assertions on `contain-intrinsic-size-028.html` and `contain-intrinsic-size-logical-003.html`.

Recheck a replaced box with size containment whose writing mode is orthogonal to its containing block. The pinned series sized it in its own axes. When Servo adds a preference for `contain-intrinsic-size`, drop the line in `components/config/prefs.rs`.
