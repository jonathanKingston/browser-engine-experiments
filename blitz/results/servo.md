# Servo progress on shared Blitz passes

The [Blitz coverage run](coverage/full.json.gz) passed 4,105 URLs that [Servo nightly](../../servo/results/reference.tsv.gz) missed on WPT `c154e12b61`. Chrome Stable and Safari Stable both passed 2,267 of these. Each query variant counts separately. This selection favors Blitz by design.

Servo passed **1,957 / 2,267 (86.33%)** at `timerclear`, the latest build to test the whole selection. The [run history](../../servo/README.md#blitz-overlap) covers changes to the Servo revision, workers and test order. See [full-suite scores](../../servo/results/progress.md) for overall support.

## Complete runs and subsequent focused tests

The [original comparison](../../servo/results/blitz-overlap.csv) is the starting point. Each complete run replaces earlier focused estimates. Gains and losses count changes in full URL passes. A row testing fewer than 2,267 URLs combines builds, so its total is provisional.

| Build | Tested | Gained | Lost | Passing in selection |
|---|---:|---:|---:|---:|
| `sanitizerdeclarative` | 2,267 | — | — | 1,058 / 2,267 (46.67%) |
| `gridaxes` | 2,267 | 75 | 0 | 1,133 / 2,267 (49.98%) |
| `siblingsubtree` | 2,267 | 240 | 0 | 1,373 / 2,267 (60.56%) |
| `canvasmath` | 2,267 | 66 | 1 | 1,438 / 2,267 (63.43%) |
| `svgsubpixels` | 2,267 | 2 | 2 | 1,438 / 2,267 (63.43%) |
| `scrollsettle` | 2,267 | 114 | 0 | 1,552 / 2,267 (68.46%) |
| `containershorthand` | 2,267 | 0 | 0 | 1,552 / 2,267 (68.46%) |
| `mapcontext` | 2,267 | 14 | 0 | 1,566 / 2,267 (69.08%) |
| `hoverretarget` | 2,267 | 8 | 0 | 1,574 / 2,267 (69.43%) |
| `svgimagesize` | 2,267 | 228 | 0 | 1,802 / 2,267 (79.49%) |
| `quirksbodyscroll` | 2,267 | 153 | 0 | 1,955 / 2,267 (86.24%) |
| `timerclear` | 2,267 | 2 | 0 | 1,957 / 2,267 (86.33%) |

## Remaining by area

The last observation of each URL leaves **310 remaining**. The last column counts those where Firefox Stable also passes.

| Area | `tryorder` | `sanitizerdeclarative` | Last observed | Remaining | Also Firefox |
|---|---:|---:|---:|---:|---:|
| All | 909 / 2,267 (40.10%) | 1,058 / 2,267 (46.67%) | 1,957 / 2,267 (86.33%) | 310 | 280 |
| css/filter-effects | 0 / 44 (0.00%) | 1 / 44 (2.27%) | 6 / 44 (13.64%) | 38 | 37 |
| css/css-sizing | 42 / 80 (52.50%) | 42 / 80 (52.50%) | 54 / 80 (67.50%) | 26 | 26 |
| css/css-flexbox | 34 / 91 (37.36%) | 34 / 91 (37.36%) | 69 / 91 (75.82%) | 22 | 19 |
| html/rendering | 3 / 27 (11.11%) | 3 / 27 (11.11%) | 5 / 27 (18.52%) | 22 | 18 |
| css/css-contain | 104 / 130 (80.00%) | 106 / 130 (81.54%) | 115 / 130 (88.46%) | 15 | 15 |
| css/css-text | 0 / 123 (0.00%) | 0 / 123 (0.00%) | 108 / 123 (87.80%) | 15 | 12 |
| css/css-ui | 0 / 14 (0.00%) | 0 / 14 (0.00%) | 0 / 14 (0.00%) | 14 | 13 |
| css/css-view-transitions | 0 / 19 (0.00%) | 0 / 19 (0.00%) | 5 / 19 (26.32%) | 14 | 14 |
| css/css-tables | 1 / 17 (5.88%) | 1 / 17 (5.88%) | 4 / 17 (23.53%) | 13 | 9 |
| css/css-pseudo | 4 / 13 (30.77%) | 4 / 13 (30.77%) | 4 / 13 (30.77%) | 9 | 8 |
| css/css-backgrounds | 0 / 82 (0.00%) | 0 / 82 (0.00%) | 74 / 82 (90.24%) | 8 | 6 |
| css/css-grid | 208 / 236 (88.14%) | 208 / 236 (88.14%) | 230 / 236 (97.46%) | 6 | 5 |
| css/css-transforms | 0 / 98 (0.00%) | 0 / 98 (0.00%) | 92 / 98 (93.88%) | 6 | 6 |
| css/css-writing-modes | 187 / 209 (89.47%) | 187 / 209 (89.47%) | 203 / 209 (97.13%) | 6 | 6 |
| html/semantics | 12 / 27 (44.44%) | 12 / 27 (44.44%) | 21 / 27 (77.78%) | 6 | 6 |
| css/css-text-decor | 2 / 7 (28.57%) | 2 / 7 (28.57%) | 2 / 7 (28.57%) | 5 | 4 |
| css/selectors | 2 / 13 (15.38%) | 2 / 13 (15.38%) | 8 / 13 (61.54%) | 5 | 5 |
| svg/path | 0 / 6 (0.00%) | 1 / 6 (16.67%) | 1 / 6 (16.67%) | 5 | 5 |
| css/css-align | 21 / 29 (72.41%) | 21 / 29 (72.41%) | 25 / 29 (86.21%) | 4 | 3 |
| css/CSS2 | 163 / 215 (75.81%) | 163 / 215 (75.81%) | 212 / 215 (98.60%) | 3 | 2 |
| css/css-fonts | 1 / 12 (8.33%) | 1 / 12 (8.33%) | 9 / 12 (75.00%) | 3 | 3 |
| css/css-images | 0 / 42 (0.00%) | 2 / 42 (4.76%) | 39 / 42 (92.86%) | 3 | 1 |
| css/css-masking | 0 / 114 (0.00%) | 2 / 114 (1.75%) | 111 / 114 (97.37%) | 3 | 3 |
| css/css-overflow | 3 / 8 (37.50%) | 3 / 8 (37.50%) | 5 / 8 (62.50%) | 3 | 3 |
| css/css-position | 1 / 5 (20.00%) | 1 / 5 (20.00%) | 2 / 5 (40.00%) | 3 | 2 |
| css/css-scrollbars | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 | 3 |
| css/css-values | 6 / 15 (40.00%) | 6 / 15 (40.00%) | 12 / 15 (80.00%) | 3 | 3 |
| html-ruby-extensions | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 | 3 |
| html/canvas | 0 / 8 (0.00%) | 0 / 8 (0.00%) | 5 / 8 (62.50%) | 3 | 3 |
| html/dom | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 | 3 |
| svg/linking | 0 / 7 (0.00%) | 4 / 7 (57.14%) | 4 / 7 (57.14%) | 3 | 3 |
| css/css-borders | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 2 | 2 |
| css/css-box | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 | 0 |
| css/css-color-adjust | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 | 2 |
| css/css-inline | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 2 | 1 |
| css/css-overscroll-behavior | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 | 2 |
| css/css-ruby | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 | 2 |
| css/css-shadow | 0 / 4 (0.00%) | 0 / 4 (0.00%) | 2 / 4 (50.00%) | 2 | 1 |
| css/css-viewport | 0 / 65 (0.00%) | 0 / 65 (0.00%) | 63 / 65 (96.92%) | 2 | 2 |
| html/interaction | 0 / 7 (0.00%) | 0 / 7 (0.00%) | 5 / 7 (71.43%) | 2 | 2 |
| jpegxl | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 | 2 |
| webvtt/rendering | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 | 2 |
| avif | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| compat | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 11 / 12 (91.67%) | 1 | 1 |
| console | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| css/compositing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| css/cssom-view | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 4 / 5 (80.00%) | 1 | 1 |
| css/mediaqueries | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| dom/nodes | 0 / 12 (0.00%) | 11 / 12 (91.67%) | 11 / 12 (91.67%) | 1 | 1 |
| fetch/corb | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| html/obsolete | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| notifications | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| svg/shapes | 0 / 4 (0.00%) | 2 / 4 (50.00%) | 3 / 4 (75.00%) | 1 | 1 |
| svg/text | 0 / 8 (0.00%) | 7 / 8 (87.50%) | 7 / 8 (87.50%) | 1 | 1 |
| webmessaging/message-channels | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 | 1 |
| accessibility/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| background-sync/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| content-security-policy/style-src | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-anchor-position | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-animations | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 12 / 12 (100.00%) | 0 | 0 |
| css/css-break | 0 / 38 (0.00%) | 29 / 38 (76.32%) | 38 / 38 (100.00%) | 0 | 0 |
| css/css-cascade | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-color | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-conditional | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-counter-styles | 83 / 83 (100.00%) | 83 / 83 (100.00%) | 83 / 83 (100.00%) | 0 | 0 |
| css/css-display | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-easing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-gaps | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-highlight-api | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-layout-api | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-lists | 16 / 20 (80.00%) | 16 / 20 (80.00%) | 20 / 20 (100.00%) | 0 | 0 |
| css/css-logical | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-multicol | 0 / 25 (0.00%) | 21 / 25 (84.00%) | 25 / 25 (100.00%) | 0 | 0 |
| css/css-properties-values-api | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| css/css-shapes | 3 / 3 (100.00%) | 3 / 3 (100.00%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-transitions | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-typed-om | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-variables | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-will-change | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/cssom | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/fill-stroke | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 |
| dom/events | 0 / 9 (0.00%) | 0 / 9 (0.00%) | 9 / 9 (100.00%) | 0 | 0 |
| editing/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| mathml/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| mathml/presentation-markup | 0 / 39 (0.00%) | 0 / 39 (0.00%) | 39 / 39 (100.00%) | 0 | 0 |
| mathml/relations | 0 / 22 (0.00%) | 0 / 22 (0.00%) | 22 / 22 (100.00%) | 0 | 0 |
| mediacapture-streams/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| quirks | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| quirks/unitless-length | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| scroll-animations/crashtests | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| scroll-animations/css | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| selection/crashtests | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| svg/animations | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| svg/embedded | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| svg/geometry | 0 / 15 (0.00%) | 15 / 15 (100.00%) | 15 / 15 (100.00%) | 0 | 0 |
| svg/interact | 0 / 9 (0.00%) | 3 / 9 (33.33%) | 9 / 9 (100.00%) | 0 | 0 |
| svg/layout | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| svg/painting | 0 / 42 (0.00%) | 37 / 42 (88.10%) | 42 / 42 (100.00%) | 0 | 0 |
| svg/pservers | 0 / 6 (0.00%) | 5 / 6 (83.33%) | 6 / 6 (100.00%) | 0 | 0 |
| svg/struct | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 3 / 3 (100.00%) | 0 | 0 |
| svg/styling | 0 / 5 (0.00%) | 2 / 5 (40.00%) | 5 / 5 (100.00%) | 0 | 0 |
| web-animations/animation-model | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| web-animations/crashtests | 0 / 16 (0.00%) | 0 / 16 (0.00%) | 16 / 16 (100.00%) | 0 | 0 |
| web-animations/interfaces | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| web-animations/responsive | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| web-animations/timing-model | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| web-locks/crashtests | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 3 / 3 (100.00%) | 0 | 0 |
| webtransport | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |

## Reproduce

Run `python3 scripts/blitz_overlap.py --check` to verify this table against the [paired results](../../servo/results/batches/tryorder-sanitizerdeclarative.json.gz), [complete runs](../../servo/results/full) and [focused runs](../../servo/results/focused). Use `--urls` for the complete selection or `--queue` for gaps at `sanitizerdeclarative`. Add `--area css/css-text` to narrow either list.

Use `--latest` to print the table with newer full runs and subsequent verified focused pairs. Use `--queue --latest` for the corresponding URLs.
