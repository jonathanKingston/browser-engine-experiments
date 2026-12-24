# Why the remaining oldest CSS tests fail

These are pages 301 to 600 of the oldest `css/` tests that Chrome and Safari pass, by the date the test was added. Of the 218 that still failed after #490, 158 fail with the pending entries on stage 1756. The counts are from one run.

## Properties Servo does not support: 41

**24: Scroll anchoring and `overflow-anchor`.**

- `css-scroll-anchoring/`: `anchoring-with-bounds-clamping.html`, `basic.html`, `clipped-scrollers-skipped.html`, `abspos-containing-block-outside-scroller.html`, `abspos-contributes-to-static-parent-bounds.html`, `ancestor-change-heuristic.html`, `anchor-updates-after-explicit-scroll.html`, `anonymous-block-box.html`, `descend-into-container-with-float.html`, `descend-into-container-with-overflow.html`, `exclude-fixed-position.html`, `inline-block.html`, `opt-out.html`, `position-change-heuristic.html`, `start-edge-in-block-layout-direction.html`, `subtree-exclusion.html`, `inheritance.html`, `opt-out-dynamic-scroller.html`, `opt-out-dynamic.html`, `exclude-sticky.html`, `device-pixel-adjustment.html`
- `css-typed-om/the-stylepropertymap/properties/`: `overflow-anchor.html`
- `css-scroll-anchoring/parsing/`: `overflow-anchor-computed.html`, `overflow-anchor-valid.html`

**4: `text-decoration-skip-ink`. Covered by #598.**

- `css-text-decor/`: `text-decoration-skip-ink.html`
- `css-typed-om/the-stylepropertymap/properties/`: `text-decoration-skip-ink.html`
- `css-text-decor/parsing/`: `text-decoration-skip-ink-computed.html`, `text-decoration-skip-ink-valid.html`

**3: `text-underline-position`.**

- `css-typed-om/the-stylepropertymap/properties/`: `text-underline-position.html`
- `css-text-decor/parsing/`: `text-underline-position-computed.html`, `text-underline-position-valid.html`

**4: `resize`.**

- `css-typed-om/the-stylepropertymap/properties/`: `resize.html`
- `css-ui/parsing/`: `resize-valid.html`, `resize-computed.html`
- `css-logical/`: `logical-values-resize.html`

**5: `scrollbar-color`, `scrollbar-width` and `overscroll-behavior`.**

- `css-typed-om/the-stylepropertymap/properties/`: `overscroll-behavior.html`
- `css-scrollbars/`: `viewport-scrollbar-body.html`, `viewport-scrollbar.html`, `inheritance.html`
- `css-overscroll-behavior/`: `inheritance.html`

**1: `ruby-align`. `rubyposition` in #589 fixes it.**

- `css-ruby/parsing/`: `ruby-align-valid.html`

## SVG: 25

**10: `url()` in `mask`, `filter` and `backdrop-filter`.**

- `css-masking/mask-image/`: `mask-image-3h.html`, `mask-opacity-1d.html`, `mask-image-url-local-mask.html`, `mask-image-url-remote-mask.html`
- `filter-effects/parsing/`: `filter-parsing-valid.html`, `filter-computed.html`, `backdrop-filter-computed.html`, `backdrop-filter-parsing-valid.html`
- `css-typed-om/the-stylepropertymap/properties/`: `backdrop-filter.html`, `filter.html`

**8: SVG properties that style does not know, such as `text-anchor`, `vector-effect` and `clip-rule`.**

- `css-masking/parsing/`: `clip-rule-valid.html`
- `fill-stroke/`: `paint-order-001.html`
- `css-typed-om/the-stylepropertymap/properties/`: `text-anchor.html`, `clip-rule.html`, `color-interpolation.html`, `shape-rendering.html`, `stop-opacity.html`, `vector-effect.html`

**7: Transforms, `<use>` styling, `display: contents`, `currentcolor` in filters and scrolling for shapes inside an SVG.**

- `css-display/`: `display-contents-svg-elements.html`
- `motion/`: `offset-anchor-transform-box-fill-box-002.html`
- `cssom-view/`: `scrollIntoView-svg-shape.html`
- `filter-effects/`: `svg-sourcegraphic-currentcolor-dynamic-001.html`
- `css-transforms/`: `transform-origin-014.html`, `transform-percent-009.html`
- `selectors/`: `sharing-in-svg-use.html`

## Pages that Chrome fails on the same machine: 15

**13: The installed font has wider digits when `tabular-nums` is on, which list markers use and the reference does not.**

- `css-counter-styles/gujarati/`: `css3-counter-styles-122.html`, `css3-counter-styles-124.html`
- `css-counter-styles/gurmukhi/`: `css3-counter-styles-125.html`, `css3-counter-styles-127.html`
- `css-counter-styles/malayalam/`: `css3-counter-styles-134.html`, `css3-counter-styles-135.html`, `css3-counter-styles-136.html`
- `css-counter-styles/oriya/`: `css3-counter-styles-143.html`, `css3-counter-styles-144.html`, `css3-counter-styles-145.html`
- `css-counter-styles/tamil/`: `css3-counter-styles-146.html`, `css3-counter-styles-147.html`, `css3-counter-styles-148.html`

**1: Khmer line breaks.**

- `css-text/word-break/`: `word-break-normal-km-000.html`

**1: Scrollbars.**

- `css-contain/`: `contain-size-flexbox-002.html`

## Typed OM: 12

**1: `hyphens`. Covered by #598.**

- `css-typed-om/the-stylepropertymap/properties/`: `hyphens.html`

**3: Lists and integers: `calc(2 + 3)` is simplified to one number, which the test comments allow.**

- `css-typed-om/the-stylepropertymap/properties/`: `column-count.html`, `orphans.html`, `widows.html`

**2: `step-start` and `step-end` lose their keyword.**

- `css-typed-om/the-stylepropertymap/properties/`: `animation-timing-function.html`, `transition-timing-function.html`

**6: Other single values that are returned, accepted or refused differently.**

- `css-typed-om/stylevalue-serialization/`: `cssStyleValue-cssom.html`
- `css-typed-om/the-stylepropertymap/properties/`: `pointer-events.html`, `font.html`, `grid-start-end.html`, `grid.html`, `shape-image-threshold.html`

## Layout and text: 49

**7: Percentage widths and heights in tables, and the size of empty rows and columns.**

- `css-tables/height-distribution/`: `percentage-sizing-of-table-cell-children.html`, `computing-row-measure-0.html`, `computing-row-measure-1.html`
- `css-tables/width-distribution/`: `computing-column-measure-0.html`
- `css-tables/`: `percent-width-ignored-001.tentative.html`, `percent-width-ignored-003.tentative.html`, `percent-height-overflow-auto-in-restricted-block-size-cell.html`

**2: An inline block takes its baseline from a table inside another block. It should skip tables at any depth.**

- `css-position/`: `position-relative-table-tr-left-absolute-child.html`, `position-relative-table-tr-top-absolute-child.html`

**1: Vertical text in a table cell with `max-height` does not wrap.**

- `css-writing-modes/`: `table-cell-002.html`

**3: Absolute children of an inline split by a block. All its fragments need one stacking context.**

- `css-position/static-position/`: `htb-ltr-ltr.html`, `vlr-ltr-ltr.html`, `vrl-ltr-ltr.html`

**7: Vertical or mixed writing modes in flex, grid and inline blocks.**

- `css-flexbox/`: `flexbox-align-self-baseline-horiz-006.xhtml`, `flexbox-writing-mode-010.html`, `flexbox-writing-mode-011.html`, `flexbox-writing-mode-012.html`
- `css-grid/alignment/`: `grid-column-axis-self-baseline-synthesized-001.html`
- `css-writing-modes/`: `img-intrinsic-size-contribution-002.html`, `baseline-with-orthogonal-flow-001.html`

**8: Wider digits in list markers, as above. Chrome picks another fallback font for these scripts.**

- `css-counter-styles/bengali/`: `css3-counter-styles-116.html`, `css3-counter-styles-118.html`
- `css-counter-styles/devanagari/`: `css3-counter-styles-119.html`, `css3-counter-styles-120.html`, `css3-counter-styles-121.html`
- `css-counter-styles/thai/`: `css3-counter-styles-152.html`, `css3-counter-styles-153.html`, `css3-counter-styles-154.html`

**2: The marker is slightly off. Cause not found.**

- `css-pseudo/`: `marker-font-properties.html`, `marker-inherit-values.html`

**3: `backdrop-filter` does not include the page background.**

- `filter-effects/`: `backdrop-filter-basic.html`, `backdrop-filter-isolation-isolate.html`, `backdrop-filter-isolation-fixed.html`

**3: `text-overflow`: atomic inlines, grapheme clusters and marks from a second font.**

- `css-overflow/`: `text-overflow-010.html`, `text-overflow-012.html`, `text-overflow-022.html`

**2: The `hyphens` property and hyphens at soft hyphens. Covered by #598.**

- `css-text/hyphens/`: `hyphens-shaping-002.html`, `shy-styling-001.html`

**6: Language line breaks, breaks after `nowrap`, control characters and whitespace beside `::first-letter`.**

- `css-text/word-break/`: `word-break-normal-bo-000.html`
- `css-pseudo/`: `first-letter-and-whitespace.html`
- `css-text/parsing/`: `hyphens-valid.html`
- `css-text/white-space/`: `white-space-wrap-after-nowrap-001.html`, `control-chars-00C.html`
- `css-text/line-breaking/`: `line-breaking-018.html`

**3: Percentage gaps and padding in intrinsic grid sizes.**

- `css-grid/alignment/`: `grid-gutters-009.html`, `grid-gutters-010.html`
- `css-grid/grid-definition/`: `grid-auto-repeat-max-size-001.tentative.html`

**2: Sizes of range inputs.**

- `css-grid/alignment/`: `grid-self-alignment-stretch-input-range.html`
- `css-sizing/`: `range-percent-intrinsic-size-1.html`

## Other: 16

**2: Animations and transitions on `::marker`.**

- `css-transitions/`: `Document-getAnimations.tentative.html`
- `css-animations/`: `animationevent-marker-pseudoelement.html`

**1: An animation of `scale` in its delay does not make a stacking context.**

- `css-transforms/individual-transform/`: `stacking-context-001.html`

**2: Hit testing with `clipPathUnits="objectBoundingBox"`.**

- `css-masking/hit-test/`: `clip-path-element-objectboundingbox-001.html`, `clip-path-element-objectboundingbox-002.html`

**3: `appearance` values.**

- `css-ui/`: `appearance-cssom-001.html?exclude=Invalid`, `appearance-menulist-button-002.tentative.html`, `webkit-appearance-menulist-button-002.tentative.html`

**1: `light-dark()` in `cursor`.**

- `css-ui/parsing/`: `cursor-valid.html`

**1: `@page` rules in CSSOM.**

- `cssom/`: `cssom-ruleTypeAndOrder.html`

**1: Radio groups and date editing for `:user-invalid`.**

- `selectors/`: `user-invalid.html`

**1: Order of logical and physical shorthands in keyframes.**

- `css-logical/`: `animation-001.html`

**1: Baseline of a button with layout containment.**

- `css-contain/`: `contain-layout-button-001.tentative.html`

**1: A few pixels at rounded corners of a background image.**

- `css-backgrounds/`: `background-image-centered-with-border-radius.html`

**1: Permissions policy for `font-display`.**

- `css-fonts/font-display/`: `font-display-feature-policy-02.tentative.html`

**1: A zero of no width in the second font of a list is not used for `ch`.**

- `css-values/`: `ch-unit-018.html`
