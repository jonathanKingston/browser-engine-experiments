# State changes on disconnected elements

One pending entry, `detachedstate`, for [#610](https://github.com/jonathanKingston/browser-engine-experiments/issues/610). It does not change what any selector matches.

## What was slow

A profile of 60 deep clones of 4,000 rows (`<div><span title>text</span><a href>link</a></div>`) on the series end (`hyphensproperty`, Servo 158dd1a988), shares of the whole run:

| Where | Share |
|---|---:|
| Garbage collection, all of it full collections | 26.4% |
| of which marking | 16.8% |
| of which started from inside an allocation | 17.0% |
| `HTMLAnchorElement::attribute_mutated` for the copied `href` | 8.8% |
| of which `Document::ensure_pending_restyle` | 4.1% |
| Rooting (`add_to_root_list`, `unroot`) | 7.0% |
| `get_dom_class` | 4.5% |

Setting `href` turns on the link state. `Element::set_state` then added the element to the document's pending restyles, with a snapshot of the old state, whether or not the element was in the document. The next reflow throws such entries away, since it only keeps connected elements. Until then the map holds the element, and the element holds its parent, so every clone stayed alive and every collection marked all of them. That is the 1.19 GB the issue saw after 100 clones.

The pin's `Element::set_state` does the same, so this is upstream's. It was read from the pin's source, not timed on an unpatched build.

## The change

`Element::replace_state` records the pending restyle only when the element is connected. `Document::element_attr_will_change` already returns early for disconnected elements, for the same reason: they have no style, and they are styled from scratch when they are connected.

## Timings

`servo/bench/dom-bulk-rounds.html`, optimized builds, `servoshell --headless`, seven rounds with the builds interleaved. The range is the lowest and highest round.

| | `hyphensproperty` | `detachedstate` |
|---|---:|---:|
| Deep clone, mean of 60 in a row, ms | 21.6 (20.8–22.9) | 16.9 (16.4–17.3) |
| `innerHTML` parse, mean of 60 in a row, ms | 37.9 (35.3–39.7) | 39.8 (34.5–41.4) |
| 100 deep clones, ms (three runs) | 2,490–2,584 | 1,669–1,732 |
| Peak resident memory after them | 1.22 GB | 0.47–0.52 GB |

Paired by round, a clone is 1.26 times faster (1.25–1.39) and a parse is unchanged (0.96, 0.85–1.10).

The issue's own rows do not move. `mb-dom.html` times seven clones, too few for the clones that were kept to slow the collector. Nine interleaved rounds, ms:

| Row | `hyphensproperty` | `detachedstate` | Chrome 158 |
|---|---:|---:|---:|
| `clone_deep` | 17.8 (14.7–20.2) | 17.5 (14.1–17.9) | 2.9 (2.5–3.0) |
| `innerHTML_parse_4k` | 34.0 (27.7–35.7) | 35.9 (29.1–36.9) | 4.5 (4.4–4.8) |
| `create_append_5k` | 11.8 (9.4–12.4) | 12.5 (9.8–13.3) | 4.5 (4.3–4.7) |

Paired ratios: 1.04 (0.82–1.21), 0.95 (0.81–1.17) and 0.95 (0.76–1.26), all within the spread of the rounds.

## Checks

- **WPT `dom`, `css/cssom`, `css/selectors`, `html/semantics/selectors` and `html/semantics/forms`, 2,862 pages:** 81,175 passing assertions before and 81,177 after. No page or assertion is lost. The two gained are in `dom/nodes/moveBefore/iframe-document-preserve.window.html`, which passes 5 to 7 of its assertions from run to run on the baseline.
- **State changes around insertion:** `servo/bench/detached-state-edges.html` sets and removes `href`, `checked`, `indeterminate`, `disabled` (on the control and on its fieldset), `selected`, `open` and `readOnly` while the element is out of the document, while it is in, and between a removal and an insertion with no style read in between. It reads the color of the element, of a sibling matched with `+` or `~` and of a parent matched with `:has()`. It does the same for a clone, for parsed markup, inside a shadow tree and for a node adopted from another document, then makes 20,000 links it never inserts, and one with an empty and one with a 100,000 character `href`. Its 19 lines are the same on both builds, also with `--pref layout_css_has_selector_enabled=true`.
