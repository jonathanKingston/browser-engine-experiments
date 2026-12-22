# Source integration resolutions

All original PR commits remain ancestors of the integration branch. Imported patch headers and source credits are retained. Patch numbers and staged source trees are refreshed for the combined replay; historical reports retain their original identities.

- `absolutesides` (PR #225) and the existing position-visibility changes both constrain absolute-fragment reuse. Reuse now requires unchanged physical sides and an unchanged hidden flag, in addition to the existing size checks.
- `touchactions` (PR #181) adds `TouchAction` to the display-list imports while retaining the `InternalRequest` import needed by other integrated painting changes.
- `webcodecsaudiodata` and `webcodecsaudiodecoder` (PR #226) add their bindings while preserving `CreateDynamicsCompressor` in the `BaseAudioContext` binding configuration from PR #182.
- `columnbreaks` and `columnflexgrid` (PR #229) replace the older column-placement and `FlexBreaks` bookkeeping with the recursive break tree and `FlexLines`. The existing flex baseline calculations remain. Backgrounds use the new unbroken-box geometry when available and retain the previous column-slice fallback; shadow painting remains in place.
- `columntables` combines `WritingModeExt` with the existing `LayoutImageDestination` import.
- `columnspanners` assigns `IS_COLUMN_SPANNER` bit 25, preserving the position-visibility flag at bit 24 so the independent behaviors cannot alias.
- `radiogroups` adds lazy radio-group accessors while preserving both transient-mutation-observer removal methods.
- `anchorcontainer` removes the containing block itself from acceptable anchors, including the visibility metadata added by the other branch to that now-removed entry. Visibility checks for eligible anchors remain.
- `anchorcalcscroll` reuses the `Cell` import already present for position visibility.
- `unevenlines` targets `place_lines`, removed by `columnbreaks`. The new `BreakTree::balance` searches actual fragment heights with `smallest_height` and applies widow/orphan constraints when constructing its tree. The old patch is [archived](superseded/0960-unevenlines.patch), and its stage records `superseded_by` with no source delta. This avoids reintroducing the obsolete column algorithm. Its historical reports remain historical; combined WPT validation is still pending.
- `pseudosibling` retains both the existing separately styled pseudo-element flag and the new temporary originating-element flag when recording structural selector dependencies. Both matching contexts still trigger invalidation.
- `focusvisible` (PR #164) uses the navigable-container guard already introduced by `objectchild`, matching the other focus-ring paths. Its old iframe-only type check no longer compiled after that API change. The adapted guard also preserves the existing treatment of embedded objects. The original focused report keeps its historical source identity.

These resolutions still require builds and matched tests. This document is not a validation result.

## One-time refresh before full WPT

- Main advanced to `7329cfdb2813e205107695fc82f3e3758c0e3a02` (`textcount`, stage 855). Its entire source prefix matches the integrated series. Its new historical full-run data is retained by the main merge.
- PRs #234 and #236 add `actionsource` and `hoverretarget` at integration stages 970 and 971.
- Updated PRs #226 and #228 have identical added/removed source patch lines for every shared stage. Their rebased commits are parents of this branch; the earlier complete, verified measurements and their original provenance remain in the working tree. In particular, #226 says its rebased measurements are not yet complete.
- PR #229 was reconstructed on both its original and updated bases, checking each original source tree. The refreshed splitter retains the separately integrated float painting, backdrop-filter assignment and physical-side cache guard. `columnrefresh` records its remaining fragment-collection update, followed by the new `floatceiling` and `columnedges` patches. The latter keeps the motion-coordinate import while adding line-edge geometry.
- The new column measurements retain the author's original sources. They do not replace a fresh full comparison of this branch.
- The `columnedges` constructor change also updates the retained `new_flex_group` caller to pass `None` for line trimming. Flex groups remain non-line boxes; the old `false` argument no longer matched the new optional edge type.
