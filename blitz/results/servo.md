# Servo progress on shared Blitz passes

The [Blitz coverage run](coverage/full.json.gz) passed 4,105 URLs that [Servo nightly](../../servo/results/reference.tsv.gz) missed on WPT `c154e12b61`. Chrome Stable and Safari Stable both passed 2,267 of these. Each query variant counts separately. This selection favors Blitz by design.

Servo passed **2,261 / 2,267 (99.74%)** at `texsuboffset`, the latest build to test the whole selection. The [run history](../../servo/README.md#blitz-overlap) covers changes to the Servo revision, workers and test order. See [full-suite scores](../../servo/results/progress.md) for overall support.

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
| `topanchormode` | 2,267 | 27 | 1 | 1,983 / 2,267 (87.47%) |
| `hyphensproperty` | 2,267 | 107 | 0 | 2,090 / 2,267 (92.19%) |
| `avifsignature` | 2,267 | 155 | 0 | 2,245 / 2,267 (99.03%) |
| `serializedbodytypes` | 2,267 | 15 | 0 | 2,260 / 2,267 (99.69%) |
| `texsuboffset` | 2,267 | 1 | 0 | 2,261 / 2,267 (99.74%) |

## Remaining by area

The last observation of each URL leaves **6 remaining**. The last column counts those where Firefox Stable also passes.

| Area | `tryorder` | `sanitizerdeclarative` | Last observed | Remaining | Also Firefox |
|---|---:|---:|---:|---:|---:|
| All | 909 / 2,267 (40.10%) | 1,058 / 2,267 (46.67%) | 2,261 / 2,267 (99.74%) | 6 | 5 |
| css/css-text | 0 / 123 (0.00%) | 0 / 123 (0.00%) | 121 / 123 (98.37%) | 2 | 2 |
| css/css-transforms | 0 / 98 (0.00%) | 0 / 98 (0.00%) | 96 / 98 (97.96%) | 2 | 2 |
| css/CSS2 | 163 / 215 (75.81%) | 163 / 215 (75.81%) | 214 / 215 (99.53%) | 1 | 0 |
| css/css-fonts | 1 / 12 (8.33%) | 1 / 12 (8.33%) | 11 / 12 (91.67%) | 1 | 1 |
| accessibility/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| avif | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| background-sync/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| compat | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 12 / 12 (100.00%) | 0 | 0 |
| console | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| content-security-policy/style-src | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/compositing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-align | 21 / 29 (72.41%) | 21 / 29 (72.41%) | 29 / 29 (100.00%) | 0 | 0 |
| css/css-anchor-position | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-animations | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 12 / 12 (100.00%) | 0 | 0 |
| css/css-backgrounds | 0 / 82 (0.00%) | 0 / 82 (0.00%) | 82 / 82 (100.00%) | 0 | 0 |
| css/css-borders | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-box | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-break | 0 / 38 (0.00%) | 29 / 38 (76.32%) | 38 / 38 (100.00%) | 0 | 0 |
| css/css-cascade | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-color | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-color-adjust | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-conditional | 2 / 3 (66.67%) | 2 / 3 (66.67%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-contain | 104 / 130 (80.00%) | 106 / 130 (81.54%) | 130 / 130 (100.00%) | 0 | 0 |
| css/css-counter-styles | 83 / 83 (100.00%) | 83 / 83 (100.00%) | 83 / 83 (100.00%) | 0 | 0 |
| css/css-display | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-easing | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-flexbox | 34 / 91 (37.36%) | 34 / 91 (37.36%) | 91 / 91 (100.00%) | 0 | 0 |
| css/css-gaps | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-grid | 208 / 236 (88.14%) | 208 / 236 (88.14%) | 236 / 236 (100.00%) | 0 | 0 |
| css/css-highlight-api | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-images | 0 / 42 (0.00%) | 2 / 42 (4.76%) | 42 / 42 (100.00%) | 0 | 0 |
| css/css-inline | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-layout-api | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-lists | 16 / 20 (80.00%) | 16 / 20 (80.00%) | 20 / 20 (100.00%) | 0 | 0 |
| css/css-logical | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-masking | 0 / 114 (0.00%) | 2 / 114 (1.75%) | 114 / 114 (100.00%) | 0 | 0 |
| css/css-multicol | 0 / 25 (0.00%) | 21 / 25 (84.00%) | 25 / 25 (100.00%) | 0 | 0 |
| css/css-overflow | 3 / 8 (37.50%) | 3 / 8 (37.50%) | 8 / 8 (100.00%) | 0 | 0 |
| css/css-overscroll-behavior | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-position | 1 / 5 (20.00%) | 1 / 5 (20.00%) | 5 / 5 (100.00%) | 0 | 0 |
| css/css-properties-values-api | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| css/css-pseudo | 4 / 13 (30.77%) | 4 / 13 (30.77%) | 13 / 13 (100.00%) | 0 | 0 |
| css/css-ruby | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-scrollbars | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-shadow | 0 / 4 (0.00%) | 0 / 4 (0.00%) | 4 / 4 (100.00%) | 0 | 0 |
| css/css-shapes | 3 / 3 (100.00%) | 3 / 3 (100.00%) | 3 / 3 (100.00%) | 0 | 0 |
| css/css-sizing | 42 / 80 (52.50%) | 42 / 80 (52.50%) | 80 / 80 (100.00%) | 0 | 0 |
| css/css-tables | 1 / 17 (5.88%) | 1 / 17 (5.88%) | 17 / 17 (100.00%) | 0 | 0 |
| css/css-text-decor | 2 / 7 (28.57%) | 2 / 7 (28.57%) | 7 / 7 (100.00%) | 0 | 0 |
| css/css-transitions | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/css-typed-om | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-ui | 0 / 14 (0.00%) | 0 / 14 (0.00%) | 14 / 14 (100.00%) | 0 | 0 |
| css/css-values | 6 / 15 (40.00%) | 6 / 15 (40.00%) | 15 / 15 (100.00%) | 0 | 0 |
| css/css-variables | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-view-transitions | 0 / 19 (0.00%) | 0 / 19 (0.00%) | 19 / 19 (100.00%) | 0 | 0 |
| css/css-viewport | 0 / 65 (0.00%) | 0 / 65 (0.00%) | 65 / 65 (100.00%) | 0 | 0 |
| css/css-will-change | 1 / 2 (50.00%) | 1 / 2 (50.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/css-writing-modes | 187 / 209 (89.47%) | 187 / 209 (89.47%) | 209 / 209 (100.00%) | 0 | 0 |
| css/cssom | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/cssom-view | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| css/fill-stroke | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 |
| css/filter-effects | 0 / 44 (0.00%) | 1 / 44 (2.27%) | 44 / 44 (100.00%) | 0 | 0 |
| css/mediaqueries | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| css/selectors | 2 / 13 (15.38%) | 2 / 13 (15.38%) | 13 / 13 (100.00%) | 0 | 0 |
| dom/events | 0 / 9 (0.00%) | 0 / 9 (0.00%) | 9 / 9 (100.00%) | 0 | 0 |
| dom/nodes | 0 / 12 (0.00%) | 11 / 12 (91.67%) | 12 / 12 (100.00%) | 0 | 0 |
| editing/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| fetch/corb | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| html-ruby-extensions | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| html/canvas | 0 / 8 (0.00%) | 0 / 8 (0.00%) | 8 / 8 (100.00%) | 0 | 0 |
| html/dom | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| html/interaction | 0 / 7 (0.00%) | 0 / 7 (0.00%) | 7 / 7 (100.00%) | 0 | 0 |
| html/obsolete | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| html/rendering | 3 / 27 (11.11%) | 3 / 27 (11.11%) | 27 / 27 (100.00%) | 0 | 0 |
| html/semantics | 12 / 27 (44.44%) | 12 / 27 (44.44%) | 27 / 27 (100.00%) | 0 | 0 |
| jpegxl | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |
| mathml/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| mathml/presentation-markup | 0 / 39 (0.00%) | 0 / 39 (0.00%) | 39 / 39 (100.00%) | 0 | 0 |
| mathml/relations | 0 / 22 (0.00%) | 0 / 22 (0.00%) | 22 / 22 (100.00%) | 0 | 0 |
| mediacapture-streams/crashtests | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| notifications | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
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
| svg/linking | 0 / 7 (0.00%) | 4 / 7 (57.14%) | 7 / 7 (100.00%) | 0 | 0 |
| svg/painting | 0 / 42 (0.00%) | 37 / 42 (88.10%) | 42 / 42 (100.00%) | 0 | 0 |
| svg/path | 0 / 6 (0.00%) | 1 / 6 (16.67%) | 6 / 6 (100.00%) | 0 | 0 |
| svg/pservers | 0 / 6 (0.00%) | 5 / 6 (83.33%) | 6 / 6 (100.00%) | 0 | 0 |
| svg/shapes | 0 / 4 (0.00%) | 2 / 4 (50.00%) | 4 / 4 (100.00%) | 0 | 0 |
| svg/struct | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 3 / 3 (100.00%) | 0 | 0 |
| svg/styling | 0 / 5 (0.00%) | 2 / 5 (40.00%) | 5 / 5 (100.00%) | 0 | 0 |
| svg/text | 0 / 8 (0.00%) | 7 / 8 (87.50%) | 8 / 8 (100.00%) | 0 | 0 |
| web-animations/animation-model | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| web-animations/crashtests | 0 / 16 (0.00%) | 0 / 16 (0.00%) | 16 / 16 (100.00%) | 0 | 0 |
| web-animations/interfaces | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| web-animations/responsive | 0 / 3 (0.00%) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 0 | 0 |
| web-animations/timing-model | 0 / 5 (0.00%) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 0 | 0 |
| web-locks/crashtests | 0 / 3 (0.00%) | 1 / 3 (33.33%) | 3 / 3 (100.00%) | 0 | 0 |
| webmessaging/message-channels | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| webtransport | 0 / 1 (0.00%) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 0 | 0 |
| webvtt/rendering | 0 / 2 (0.00%) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 0 | 0 |

## Reproduce

Run `python3 scripts/blitz_overlap.py --check` to verify this table against the [paired results](../../servo/results/batches/tryorder-sanitizerdeclarative.json.gz), [complete runs](../../servo/results/full) and [focused runs](../../servo/results/focused). Use `--urls` for the complete selection or `--queue` for gaps at `sanitizerdeclarative`. Add `--area css/css-text` to narrow either list.

Use `--latest` to print the table with newer full runs and subsequent verified focused pairs. Use `--queue --latest` for the corresponding URLs.
