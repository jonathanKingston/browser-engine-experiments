# Reading one property from `getComputedStyle`

Two pending entries, `resolvedfragments` and `cleanqueryreflow`, for [#611](https://github.com/jonathanKingston/browser-engine-experiments/issues/611). Neither changes a value that script reads.

## What was slow

A profile of `getComputedStyle(span).color` over 4,000 spans, with nothing changing between the reads, on the series end (`hyphensproperty`, Servo 158dd1a988). Shares are of the whole loop.

| Where | Share |
|---|---:|
| `Window::reflow`: building a reflow request that layout then drops, because nothing needs a restyle | 21.9% |
| of which the font loading context (`web_font_context`) | 7.2% |
| `InnerDOMLayoutData::fragments`: copying the element's list of fragments | about 17% |
| The rest of the style query and serializing the color | about 10% |
| `getComputedStyle()`: a new `CSSStyleProperties` object each call | 10.7% |
| `HTMLCollection` indexing in the benchmark's loop | 9% |

`-Z relayout-event` printed one `Reflow … ResolvedStyleQuery, RestyleReason(0x0)` for every read. The pin has the same code in `process_resolved_style_request` and `Window::reflow`, so this is upstream's cost. It was read from the pin's source, not timed on an unpatched build.

## The changes

`resolvedfragments`: `process_resolved_style_request` asked for the element's fragments for every property and then used them only for sizes, margins, padding, insets, `transform`, the two origins, grid tracks and what an absolutely positioned box resolved. For any other longhand it now returns the computed value from the style before gathering fragments. The list of longhands is the ones the function below it reads from a fragment.

`cleanqueryreflow`: before building a request, `Window::reflow` asks layout whether it would do anything, through a new `Layout::can_skip_reflow_without_restyle`. That is the case when the document needs no restyle, a fragment tree exists, the accessibility tree needs no update and the goal needs neither the stacking context tree nor the display list. A request without a restyle still carries path clips, view transition captures and highlighted text, which can make layout rebuild the display list. So the request is still made when the document has clip paths or captures, when layout holds any from before, or when the highlight registry is dirty. Queries for sizes and positions need the stacking context tree and are not affected.

Nothing is cached, so there is nothing to drop when style changes: a change from script sets a restyle reason, and the request is made as before.

## Timings

`servo/bench/compare/pages/mb-style.html`, optimized builds, `servoshell --headless`, 11 rounds with the builds interleaved, ms. The range is the lowest and highest round.

| Row | `hyphensproperty` | `resolvedfragments` | `cleanqueryreflow` | Chrome 158 |
|---|---:|---:|---:|---:|
| `computed_style_all` | 6.52 (5.44–6.95) | 5.80 (5.49–6.06) | 3.12 (2.90–5.00) | 1.60 (1.30–2.00) |
| `computed_style_all`, first round | 8.02 (7.62–8.53) | 7.46 (7.08–8.19) | 4.81 (4.55–6.34) | |
| `inline_style_setget` | 1.30 (1.17–1.37) | 1.30 (1.21–1.34) | 1.33 (1.23–2.07) | |
| `toggle_root_class` | 0.48 (0.45–0.56) | 0.51 (0.47–0.60) | 0.58 (0.48–0.65) | |
| `insert_sheet_3k_rules` | 74.4 (71.4–75.9) | 73.2 (69.6–76.2) | 74.5 (71.8–76.4) | |
| `cssom_insertRule_200` | 61.6 (59.5–68.5) | 61.4 (58.9–64.2) | 61.7 (56.9–66.5) | |

Paired by round, `computed_style_all` is 1.12 times faster with the first entry (0.98–1.24) and 2.10 times with both (1.30–2.40). An earlier run of nine rounds gave 1.14 (1.07–1.17) and 2.17 (2.04–2.34). The row is still about twice Chrome's.

`toggle_root_class` is the median of eight samples of half a millisecond and looked slower with both entries (paired 0.83, 0.69–1.06). Its restyle does not go through the changed code. Timed as 600 toggles in one loop, eight runs each, the builds took 292 ms (261–325), 252 ms (247–294) and 287 ms (269–324), so the row's difference is noise.

What is left in the row: a new `CSSStyleProperties` object and its reflector for each `getComputedStyle` call, the style query itself, and the benchmark's own `HTMLCollection` indexing.

## Checks

- **WPT `dom` and `css/cssom`, 1,197 pages:** 69,530, 69,531 and 69,532 passing assertions on the three builds. Two pages differ.
  - `dom/nodes/moveBefore/moveBefore-range-iframe-crash.html` passed on the baseline and timed out on both entries. It hangs now and then on every build when it runs after other pages in the same browser: in 24 more runs of its directory it timed out 9 times on the baseline and 12 times with both entries (3 of 8 with the first). Alone it passed 6 times out of 6 on each build. It does not call `getComputedStyle`.
  - `dom/nodes/moveBefore/iframe-document-preserve.window.html` passes 5 to 7 of its assertions from run to run on every build. One more passed on the first entry and two others on the second.
- **Changes from script:** `servo/bench/computed-style-edges.html` reads 23 properties (longhands, shorthands, a custom property, an empty name and an unknown one) from nine elements and two pseudo-elements, twice with nothing changed, and then after a class change, an inline style change, `insertRule` and `deleteRule`, a new, disabled and removed style sheet, a 20,000 character custom property, insertion and removal, a narrower and a hidden ancestor, an animation that is then turned off, a frame that is resized, and a rule inserted half way through 2,000 reads. A `CSSStyleDeclaration` kept from before the changes is read after each. The 56 lines it prints are the same on the three builds.
