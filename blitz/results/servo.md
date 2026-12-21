# Servo progress on shared Blitz passes

The [Blitz coverage run](coverage/full.json.gz) passed 4,105 URLs that [Servo nightly](../../servo/results/reference.tsv.gz) missed on WPT `c154e12b61`. Chrome Stable and Safari Stable both passed 2,267 of these. Each query variant counts separately. This selection favors Blitz by design.

Servo passed **1,133 / 2,267 (49.98%)** at `gridaxes`, the latest build to test the whole selection. Ladybird passed **2,037 / 2,267 (89.85%)** on those URLs. The [run history](../../servo/README.md#blitz-overlap) covers changes to the Servo revision, workers and test order. See [full-suite scores](../../servo/results/progress.md) for overall support.

## Complete runs and subsequent focused tests

The [original comparison](../../servo/results/blitz-overlap.csv) is the starting point. Each complete run replaces earlier focused estimates. Gains and losses count changes in full URL passes. A row testing fewer than 2,267 URLs combines builds, so its total is provisional.

| Build | Tested | Gained | Lost | Passing in selection |
|---|---:|---:|---:|---:|
| `sanitizerdeclarative` | 2,267 | — | — | 1,058 / 2,267 (46.67%) |
| `gridaxes` | 2,267 | 75 | 0 | 1,133 / 2,267 (49.98%) |

## Remaining by area

The last observation of each URL leaves **1,134 remaining**. The last column counts those where Firefox Stable also passes.

| Area | `tryorder` | `sanitizerdeclarative` | Last observed | Ladybird | Remaining | Also Firefox |
|---|---:|---:|---:|---:|---:|---:|
| All | 909 / 2,267 (40.10%) | 1,058 / 2,267 (46.67%) | 1,133 / 2,267 (49.98%) | 2,037 / 2,267 (89.85%) | 1,134 | 1,051 |
| css/css-masking | 0 / 114 (0.00%) | 2 / 114 (1.75%) | 2 / 114 (1.75%) | 113 / 114 (99.12%) | 112 | 111 |
| css/css-transforms | 0 / 98 (0.00%) | 0 / 98 (0.00%) | 0 / 98 (0.00%) | 94 / 98 (95.92%) | 98 | 98 |
| css/css-backgrounds | 0 / 82 (0.00%) | 0 / 82 (0.00%) | 0 / 82 (0.00%) | 79 / 82 (96.34%) | 82 | 80 |
| css/css-viewport | 0 / 65 (0.00%) | 0 / 65 (0.00%) | 0 / 65 (0.00%) | 57 / 65 (87.69%) | 65 | 59 |
| css/css-text | 0 / 123 (0.00%) | 0 / 123 (0.00%) | 64 / 123 (52.03%) | 91 / 123 (73.98%) | 59 | 49 |
| css/css-flexbox | 34 / 91 (37.36%) | 34 / 91 (37.36%) | 36 / 91 (39.56%) | 86 / 91 (94.51%) | 55 | 50 |
| css/CSS2 | 163 / 215 (75.81%) | 163 / 215 (75.81%) | 163 / 215 (75.81%) | 211 / 215 (98.14%) | 52 | 46 |
| css/filter-effects | 0 / 44 (0.00%) | 1 / 44 (2.27%) | 1 / 44 (2.27%) | 16 / 44 (36.36%) | 43 | 42 |
| css/css-images | 0 / 42 (0.00%) | 2 / 42 (4.76%) | 2 / 42 (4.76%) | 35 / 42 (83.33%) | 40 | 38 |
| mathml/presentation-markup | 0 / 39 (0.00%) | 0 / 39 (0.00%) | 0 / 39 (0.00%) | 37 / 39 (94.87%) | 39 | 32 |
| css/css-sizing | 42 / 80 (52.50%) | 42 / 80 (52.50%) | 42 / 80 (52.50%) | 78 / 80 (97.50%) | 38 | 35 |
| css/css-contain | 104 / 130 (80.00%) | 106 / 130 (81.54%) | 106 / 130 (81.54%) | 124 / 130 (95.38%) | 24 | 24 |
| css/css-grid | 208 / 236 (88.14%) | 208 / 236 (88.14%) | 212 / 236 (89.83%) | 218 / 236 (92.37%) | 24 | 21 |
| html/rendering | 3 / 27 (11.11%) | 3 / 27 (11.11%) | 3 / 27 (11.11%) | 21 / 27 (77.78%) | 24 | 20 |
| css/css-writing-modes | 187 / 209 (89.47%) | 187 / 209 (89.47%) | 187 / 209 (89.47%) | 184 / 209 (88.04%) | 22 | 22 |
| mathml/relations | 0 / 22 (0.00%) | 0 / 22 (0.00%) | 0 / 22 (0.00%) | 18 / 22 (81.82%) | 22 | 21 |
| css/css-view-transitions | 0 / 19 (0.00%) | 0 / 19 (0.00%) | 0 / 19 (0.00%) | 15 / 19 (78.95%) | 19 | 19 |
| css/css-tables | 1 / 17 (5.88%) | 1 / 17 (5.88%) | 1 / 17 (5.88%) | 16 / 17 (94.12%) | 16 | 10 |
| web-animations/crashtests | 0 / 16 (0.00%) | 0 / 16 (0.00%) | 0 / 16 (0.00%) | 16 / 16 (100.00%) | 16 | 16 |
| html/semantics | 12 / 27 (44.44%) | 12 / 27 (44.44%) | 12 / 27 (44.44%) | 24 / 27 (88.89%) | 15 | 14 |
| css/css-ui | 0 / 14 (0.00%) | 0 / 14 (0.00%) | 0 / 14 (0.00%) | 13 / 14 (92.86%) | 14 | 13 |
| compat | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 12 / 12 (100.00%) | 12 | 12 |
| css/css-animations | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 11 / 12 (91.67%) | 12 | 12 |
| css/css-fonts | 1 / 12 (8.33%) | 1 / 12 (8.33%) | 1 / 12 (8.33%) | 11 / 12 (91.67%) | 11 | 11 |
| css/selectors | 2 / 13 (15.38%) | 2 / 13 (15.38%) | 2 / 13 (15.38%) | 12 / 13 (92.31%) | 11 | 11 |
| css/css-break | 0 / 38 (0.00%) | 29 / 38 (76.32%) | 29 / 38 (76.32%) | 33 / 38 (86.84%) | 9 | 2 |
| css/css-pseudo | 4 / 13 (30.77%) | 4 / 13 (30.77%) | 4 / 13 (30.77%) | 11 / 13 (84.62%) | 9 | 8 |
| css/css-values | 6 / 15 (40.00%) | 6 / 15 (40.00%) | 6 / 15 (40.00%) | 12 / 15 (80.00%) | 9 | 8 |
| dom/events | 0 / 9 (0.00%) | 0 / 9 (0.00%) | 0 / 9 (0.00%) | 9 / 9 (100.00%) | 9 | 9 |
| css/css-align | 21 / 29 (72.41%) | 21 / 29 (72.41%) | 21 / 29 (72.41%) | 19 / 29 (65.52%) | 8 | 7 |
| html/canvas | 0 / 8 (0.00%) | 0 / 8 (0.00%) | 0 / 8 (0.00%) | 5 / 8 (62.50%) | 8 | 8 |
| html/interaction | 0 / 7 (0.00%) | 0 / 7 (0.00%) | 0 / 7 (0.00%) | 7 / 7 (100.00%) | 7 | 7 |
| svg/interact | 0 / 9 (0.00%) | 3 / 9 (33.33%) | 3 / 9 (33.33%) | 9 / 9 (100.00%) | 6 | 6 |
| css/css-overflow | 3 / 8 (37.50%) | 3 / 8 (37.50%) | 3 / 8 (37.50%) | 8 / 8 (100.00%) | 5 | 5 |
| css/css-text-decor | 2 / 7 (28.57%) | 2 / 7 (28.57%) | 2 / 7 (28.57%) | 5 / 7 (71.43%) | 5 | 4 |
| css/cssom-view | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 5 |
| scroll-animations/crashtests | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 5 |
| scroll-animations/css | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 5 |
| svg/animations | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 3 / 5 (60.00%) | 5 | 3 |
| svg/painting | 0 / 42 (0.00%) | 37 / 42 (88.10%) | 37 / 42 (88.10%) | 40 / 42 (95.24%) | 5 | 3 |
| svg/path | 0 / 6 (0.00%) | 1 / 6 (16.67%) | 1 / 6 (16.67%) | 4 / 6 (66.67%) | 5 | 5 |
| web-animations/timing-model | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 5 |
| css/css-lists | 16 / 20 (80.00%) | 16 / 20 (80.00%) | 16 / 20 (80.00%) | 19 / 20 (95.00%) | 4 | 4 |
| css/css-multicol | 0 / 25 (0.00%) | 21 / 25 (84.00%) | 21 / 25 (84.00%) | 24 / 25 (96.00%) | 4 | 3 |
| css/css-position | 1 / 5 (20.00%) | 1 / 5 (20.00%) | 1 / 5 (20.00%) | 5 / 5 (100.00%) | 4 | 3 |
| css/css-shadow | 0 / 4 (0.00%) | 0 / 4 (0.00%) | 0 / 4 (0.00%) | 1 / 4 (25.00%) | 4 | 3 |
| css/css-borders | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 2 / 3 (66.67%) | 3 | 3 |
| css/css-inline | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 2 |
| css/css-scrollbars | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 3 |
| html-ruby-extensions | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 | 3 |
| html/dom | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 3 |
| svg/embedded | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 | 3 |
| svg/linking | 0 / 7 (0.00%) | 4 / 7 (57.14%) | 4 / 7 (57.14%) | 7 / 7 (100.00%) | 3 | 3 |
| svg/styling | 0 / 5 (0.00%) | 2 / 5 (40.00%) | 2 / 5 (40.00%) | 3 / 5 (60.00%) | 3 | 3 |
| web-animations/animation-model | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 2 / 3 (66.67%) | 3 | 3 |
| web-animations/responsive | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 | 3 |
| css/css-box | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 |
| css/css-color | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 1 / 2 (50.00%) | 2 | 2 |
| css/css-color-adjust | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 1 / 2 (50.00%) | 2 | 2 |
| css/css-highlight-api | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 2 |
| css/css-overscroll-behavior | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 2 |
| css/css-properties-values-api | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 3 / 5 (60.00%) | 5 / 5 (100.00%) | 2 | 2 |
| css/css-ruby | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 1 / 2 (50.00%) | 2 | 2 |
| jpegxl | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 2 |
| svg/shapes | 0 / 4 (0.00%) | 2 / 4 (50.00%) | 2 / 4 (50.00%) | 3 / 4 (75.00%) | 2 | 2 |
| svg/struct | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 1 / 3 (33.33%) | 2 / 3 (66.67%) | 2 | 2 |
| web-locks/crashtests | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 1 / 3 (33.33%) | 3 / 3 (100.00%) | 2 | 2 |
| webvtt/rendering | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 1 / 2 (50.00%) | 2 | 2 |
| accessibility/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| avif | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| background-sync/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| console | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| content-security-policy/style-src | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| css/compositing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| css/css-anchor-position | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 3 / 3 (100.00%) | 1 | 0 |
| css/css-cascade | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 1 | 0 |
| css/css-conditional | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 3 / 3 (100.00%) | 1 | 1 |
| css/css-easing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| css/css-gaps | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| css/css-variables | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 1 | 1 |
| css/css-will-change | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 1 | 1 |
| css/mediaqueries | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| dom/nodes | 0 / 12 (0.00%) | 11 / 12 (91.67%) | 11 / 12 (91.67%) | 12 / 12 (100.00%) | 1 | 1 |
| editing/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| fetch/corb | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| html/obsolete | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| mathml/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| mediacapture-streams/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| notifications | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| quirks | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 |
| quirks/unitless-length | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| svg/layout | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| svg/pservers | 0 / 6 (0.00%) | 5 / 6 (83.33%) | 5 / 6 (83.33%) | 6 / 6 (100.00%) | 1 | 1 |
| svg/text | 0 / 8 (0.00%) | 7 / 8 (87.50%) | 7 / 8 (87.50%) | 7 / 8 (87.50%) | 1 | 1 |
| web-animations/interfaces | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| webmessaging/message-channels | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 1 |
| webtransport | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| css/css-counter-styles | 83 / 83 (100.00%) | 83 / 83 (100.00%) | 83 / 83 (100.00%) | 78 / 83 (93.98%) | 0 | 0 |
| css/css-display | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-layout-api | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-logical | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-shapes | 3 / 3 (100.00%) | 3 / 3 (100.00%) | 3 / 3 (100.00%) | 2 / 3 (66.67%) | 0 | 0 |
| css/css-transitions | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-typed-om | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/cssom | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/fill-stroke | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 |
| selection/crashtests | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| svg/geometry | 0 / 15 (0.00%) | 15 / 15 (100.00%) | 15 / 15 (100.00%) | 15 / 15 (100.00%) | 0 | 0 |

## Reproduce

Run `python3 scripts/blitz_overlap.py --check` to verify this table against the [paired results](../../servo/results/batches/tryorder-sanitizerdeclarative.json.gz), [complete runs](../../servo/results/full) and [focused runs](../../servo/results/focused). Use `--urls` for the complete selection or `--queue` for gaps at `sanitizerdeclarative`. Add `--area css/css-text` to narrow either list.

Use `--latest` to print the table with newer full runs and subsequent verified focused pairs. Use `--queue --latest` for the corresponding URLs.
