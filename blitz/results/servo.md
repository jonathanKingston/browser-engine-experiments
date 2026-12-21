# Servo progress on shared Blitz passes

The [Blitz coverage run](coverage/full.json.gz) passed 4,105 URLs that [Servo nightly](../../servo/results/reference.tsv.gz) missed on WPT `c154e12b61`. Chrome Stable and Safari Stable both passed 2,267 of these. Each query variant counts separately. This selection favors Blitz by design.

Servo passed **1,058 / 2,267 (46.67%)** on the [complete selection](../../servo/results/blitz-overlap.csv). **1,209 remain**. The [run history](../../servo/README.md#blitz-overlap) covers changes to the Servo revision, workers and test order. See [full-suite scores](../../servo/results/progress.md) for overall support.

Gains and losses compare the earlier full run and the focused rerun. The last column counts remaining URLs where Firefox Stable also passes.

| Area | `tryorder` | `sanitizerdeclarative` | Gained | Lost | Remaining | Also Firefox |
|---|---:|---:|---:|---:|---:|---:|
| All | 909 / 2,267 (40.10%) | 1,058 / 2,267 (46.67%) | 149 | 0 | 1,209 | 1,126 |
| css/css-text | 0 / 123 (0.00%) | 0 / 123 (0.00%) | 0 | 0 | 123 | 113 |
| css/css-masking | 0 / 114 (0.00%) | 2 / 114 (1.75%) | 2 | 0 | 112 | 111 |
| css/css-transforms | 0 / 98 (0.00%) | 0 / 98 (0.00%) | 0 | 0 | 98 | 98 |
| css/css-backgrounds | 0 / 82 (0.00%) | 0 / 82 (0.00%) | 0 | 0 | 82 | 80 |
| css/css-viewport | 0 / 65 (0.00%) | 0 / 65 (0.00%) | 0 | 0 | 65 | 59 |
| css/css-flexbox | 34 / 91 (37.36%) | 34 / 91 (37.36%) | 0 | 0 | 57 | 52 |
| css/CSS2 | 163 / 215 (75.81%) | 163 / 215 (75.81%) | 0 | 0 | 52 | 46 |
| css/filter-effects | 0 / 44 (0.00%) | 1 / 44 (2.27%) | 1 | 0 | 43 | 42 |
| css/css-images | 0 / 42 (0.00%) | 2 / 42 (4.76%) | 2 | 0 | 40 | 38 |
| mathml/presentation-markup | 0 / 39 (0.00%) | 0 / 39 (0.00%) | 0 | 0 | 39 | 32 |
| css/css-sizing | 42 / 80 (52.50%) | 42 / 80 (52.50%) | 0 | 0 | 38 | 35 |
| css/css-grid | 208 / 236 (88.14%) | 208 / 236 (88.14%) | 0 | 0 | 28 | 25 |
| css/css-contain | 104 / 130 (80.00%) | 106 / 130 (81.54%) | 2 | 0 | 24 | 24 |
| html/rendering | 3 / 27 (11.11%) | 3 / 27 (11.11%) | 0 | 0 | 24 | 20 |
| css/css-writing-modes | 187 / 209 (89.47%) | 187 / 209 (89.47%) | 0 | 0 | 22 | 22 |
| mathml/relations | 0 / 22 (0.00%) | 0 / 22 (0.00%) | 0 | 0 | 22 | 21 |
| css/css-view-transitions | 0 / 19 (0.00%) | 0 / 19 (0.00%) | 0 | 0 | 19 | 19 |
| css/css-tables | 1 / 17 (5.88%) | 1 / 17 (5.88%) | 0 | 0 | 16 | 10 |
| web-animations/crashtests | 0 / 16 (0.00%) | 0 / 16 (0.00%) | 0 | 0 | 16 | 16 |
| html/semantics | 12 / 27 (44.44%) | 12 / 27 (44.44%) | 0 | 0 | 15 | 14 |
| css/css-ui | 0 / 14 (0.00%) | 0 / 14 (0.00%) | 0 | 0 | 14 | 13 |
| compat | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 0 | 0 | 12 | 12 |
| css/css-animations | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 0 | 0 | 12 | 12 |
| css/css-fonts | 1 / 12 (8.33%) | 1 / 12 (8.33%) | 0 | 0 | 11 | 11 |
| css/selectors | 2 / 13 (15.38%) | 2 / 13 (15.38%) | 0 | 0 | 11 | 11 |
| css/css-break | 0 / 38 (0.00%) | 29 / 38 (76.32%) | 29 | 0 | 9 | 2 |
| css/css-pseudo | 4 / 13 (30.77%) | 4 / 13 (30.77%) | 0 | 0 | 9 | 8 |
| css/css-values | 6 / 15 (40.00%) | 6 / 15 (40.00%) | 0 | 0 | 9 | 8 |
| dom/events | 0 / 9 (0.00%) | 0 / 9 (0.00%) | 0 | 0 | 9 | 9 |
| css/css-align | 21 / 29 (72.41%) | 21 / 29 (72.41%) | 0 | 0 | 8 | 7 |
| html/canvas | 0 / 8 (0.00%) | 0 / 8 (0.00%) | 0 | 0 | 8 | 8 |
| html/interaction | 0 / 7 (0.00%) | 0 / 7 (0.00%) | 0 | 0 | 7 | 7 |
| svg/interact | 0 / 9 (0.00%) | 3 / 9 (33.33%) | 3 | 0 | 6 | 6 |
| css/css-overflow | 3 / 8 (37.50%) | 3 / 8 (37.50%) | 0 | 0 | 5 | 5 |
| css/css-properties-values-api | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 | 0 | 5 | 5 |
| css/css-text-decor | 2 / 7 (28.57%) | 2 / 7 (28.57%) | 0 | 0 | 5 | 4 |
| css/cssom-view | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 | 0 | 5 | 5 |
| scroll-animations/crashtests | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 | 0 | 5 | 5 |
| scroll-animations/css | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 | 0 | 5 | 5 |
| svg/animations | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 | 0 | 5 | 3 |
| svg/painting | 0 / 42 (0.00%) | 37 / 42 (88.10%) | 37 | 0 | 5 | 3 |
| svg/path | 0 / 6 (0.00%) | 1 / 6 (16.67%) | 1 | 0 | 5 | 5 |
| web-animations/timing-model | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 | 0 | 5 | 5 |
| css/css-lists | 16 / 20 (80.00%) | 16 / 20 (80.00%) | 0 | 0 | 4 | 4 |
| css/css-multicol | 0 / 25 (0.00%) | 21 / 25 (84.00%) | 21 | 0 | 4 | 3 |
| css/css-position | 1 / 5 (20.00%) | 1 / 5 (20.00%) | 0 | 0 | 4 | 3 |
| css/css-shadow | 0 / 4 (0.00%) | 0 / 4 (0.00%) | 0 | 0 | 4 | 3 |
| css/css-borders | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 3 |
| css/css-inline | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 2 |
| css/css-scrollbars | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 3 |
| html-ruby-extensions | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 3 |
| html/dom | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 3 |
| svg/embedded | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 3 |
| svg/linking | 0 / 7 (0.00%) | 4 / 7 (57.14%) | 4 | 0 | 3 | 3 |
| svg/styling | 0 / 5 (0.00%) | 2 / 5 (40.00%) | 2 | 0 | 3 | 3 |
| web-animations/animation-model | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 3 |
| web-animations/responsive | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 | 0 | 3 | 3 |
| css/css-box | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 0 |
| css/css-color | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| css/css-color-adjust | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| css/css-highlight-api | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| css/css-overscroll-behavior | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| css/css-ruby | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| css/css-typed-om | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| jpegxl | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| svg/shapes | 0 / 4 (0.00%) | 2 / 4 (50.00%) | 2 | 0 | 2 | 2 |
| svg/struct | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 1 | 0 | 2 | 2 |
| web-locks/crashtests | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 1 | 0 | 2 | 2 |
| webvtt/rendering | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 | 0 | 2 | 2 |
| accessibility/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| avif | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| background-sync/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| console | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| content-security-policy/style-src | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| css/compositing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| css/css-anchor-position | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 0 | 0 | 1 | 0 |
| css/css-cascade | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 0 | 0 | 1 | 0 |
| css/css-conditional | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 0 | 0 | 1 | 1 |
| css/css-easing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| css/css-gaps | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| css/css-variables | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 0 | 0 | 1 | 1 |
| css/css-will-change | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 0 | 0 | 1 | 1 |
| css/mediaqueries | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| dom/nodes | 0 / 12 (0.00%) | 11 / 12 (91.67%) | 11 | 0 | 1 | 1 |
| editing/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| fetch/corb | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| html/obsolete | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| mathml/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| mediacapture-streams/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| notifications | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| quirks | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 0 |
| quirks/unitless-length | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| svg/layout | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| svg/pservers | 0 / 6 (0.00%) | 5 / 6 (83.33%) | 5 | 0 | 1 | 1 |
| svg/text | 0 / 8 (0.00%) | 7 / 8 (87.50%) | 7 | 0 | 1 | 1 |
| web-animations/interfaces | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| webmessaging/message-channels | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| webtransport | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 | 0 | 1 | 1 |
| css/css-counter-styles | 83 / 83 (100.00%) | 83 / 83 (100.00%) | 0 | 0 | 0 | 0 |
| css/css-display | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 | 0 | 0 |
| css/css-layout-api | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 | 0 | 0 |
| css/css-logical | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 | 0 | 0 |
| css/css-shapes | 3 / 3 (100.00%) | 3 / 3 (100.00%) | 0 | 0 | 0 | 0 |
| css/css-transitions | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 | 0 | 0 |
| css/cssom | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 | 0 | 0 |
| css/fill-stroke | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 0 | 0 |
| selection/crashtests | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 |
| svg/geometry | 0 / 15 (0.00%) | 15 / 15 (100.00%) | 15 | 0 | 0 | 0 |

## Reproduce

Run `python3 scripts/blitz_overlap.py --check` to verify this table against the [paired results](../../servo/results/batches/tryorder-sanitizerdeclarative.json.gz). Use `--urls` for the complete selection or `--queue` for remaining URLs. Add `--area css/css-text` to narrow either list.

Use `--queue --latest` to include newer full runs and subsequent verified focused pairs. That list combines builds and remains provisional until a complete rerun.
