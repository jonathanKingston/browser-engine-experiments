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

These resolutions still require builds and matched tests. This document is not a validation result.
