# Pending restyles that nothing takes

Two pending entries, `detachedstate` and `inertrestyles`, for [#610](https://github.com/jonathanKingston/browser-engine-experiments/issues/610). Neither changes what any selector matches.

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

# `inertrestyles`

## What was slow

After `detachedstate`, 100 `innerHTML` parses in one task still held 1.2 GB, about 10 MB more for each, and marking took 13.6% of a run of 60. The same rows without links or attributes grew as fast, and a reflow between the parses freed nothing. Running each parse in its own task freed most of it.

`ServoParser::parse_html_fragment` makes a `Document` without a browsing context for each call and parses into it. While the nodes are under that document's root they are connected, so `Node::dirty` gives each element a pending restyle there (2.8% of the run). Only `Window::reflow` takes pending restyles, and only for the window's own document, so these stay until the document is collected, which does not happen before the task ends. Each entry keeps its element alive, and with it the tree the nodes were moved to. The pin's `Node::dirty` and `parse_html_fragment` do the same (read from source).

## The change

`Node::dirty_for_layout` returns early, and `Element::replace_state` records nothing, when the node's document has no browsing context. Those are the documents made by fragment parsing, `DOMParser`, `createHTMLDocument`, `createDocument`, template contents and XHR. None of them is laid out. `getComputedStyle` on their elements resolves the style on each call and does not use pending restyles.

## Timings

Same pages and builds as above, seven interleaved rounds, mean of 60 in a row, ms:

| | `hyphensproperty` | `detachedstate` | `inertrestyles` |
|---|---:|---:|---:|
| Deep clone | 22.1 (21.4–23.6) | 17.2 (16.5–17.9) | 16.2 (14.5–17.2) |
| `innerHTML` parse | 38.8 (35.8–41.1) | 41.2 (38.9–43.7) | 32.7 (29.3–35.0) |
| Create and append 5,000 | 12.5 (10.4–13.5) | 13.0 (10.4–13.3) | 12.6 (10.2–12.7) |

Paired with the baseline by round, with both entries a clone is 1.35 times faster (1.31–1.50) and a parse 1.25 times (1.08–1.26). Creating elements is unchanged (1.00, 0.82–1.25).

100 parses in one task: 4,897 ms and a peak of 1.23 GB before, 3,346 ms and 0.41 GB after. The peak is 0.41 GB after 60 parses too, so it no longer grows.

`mb-dom.html`, nine interleaved rounds, baseline against both entries, ms:

| Row | `hyphensproperty` | `inertrestyles` | Paired |
|---|---:|---:|---:|
| `clone_deep` | 16.9 (14.9–18.1) | 14.3 (11.9–14.8) | 1.16 (1.07–1.52) |
| `innerHTML_parse_4k` | 32.0 (28.5–35.0) | 32.7 (26.6–33.2) | 1.05 (0.87–1.26) |
| `create_append_5k` | 11.3 (10.1–12.0) | 12.3 (10.2–12.6) | 0.93 (0.81–1.17) |

`clone_deep` now moves because the page parses seven times before it clones, and those trees are no longer there to be marked. The other two rows are within the spread of the rounds. Against Chrome's 2.9, 4.5 and 4.5 ms the rows are still 5, 7 and 3 times slower.

## Checks

- **WPT, 4,194 pages** (`dom`, `css/cssom`, `css/selectors`, `html/semantics/selectors`, `html/semantics/forms`, `domparsing`, `html/syntax`, the template element, `shadow-dom`, `custom-elements`): 105,714 passing assertions on `detachedstate` and 105,716 on `inertrestyles`. Five pages differ, none of them ours:
  - `dom/nodes/moveBefore/moveBefore-range-iframe-crash.html` passed before and timed out after. It is the page that hangs now and then on every build: 9 timeouts in 24 runs of its directory on the baseline ([measured for `cleanqueryreflow`](computed-style-read.md)).
  - `html/semantics/forms/customizable-combobox/customizable-combobox-appearance.html` and `…/filterable-select/filterable-select-appearance.tentative.html` failed before and timed out after. Neither passes on any build. Alone, both failed 5 times out of 5 on both builds. In three more runs of their directories on each build, the second timed out once on `detachedstate` and never on `inertrestyles`, as did `select-appearance-button-after-option.html`.
  - `iframe-document-preserve.window.html` and `no-speculative-fetch.tentative.optional.html` each vary by an assertion from run to run on both builds.
- **Nodes from such documents:** `servo/bench/inert-document-edges.html` reads colors matched by class, sibling, state, `:empty`, `:first-child` and `:nth-child` selectors after `innerHTML` on a detached and on an attached element, `insertAdjacentHTML`, `outerHTML`, template contents changed before they are cloned or moved in, a `DOMParser` document that is read, changed, adopted, changed and moved back, `createHTMLDocument` and `createDocument` children, a node moved out of this document, changed and moved back, a frame's own `innerHTML`, and empty, text only and 20,000 element fragments. Its 24 lines are the same on the baseline and on this build, as are the lines of `detached-state-edges.html` and `computed-style-edges.html`.
- **Relayout fuzzer:** `servo_fuzz.py --relayout`, 120 seeds each of `layout`, `dom` and `mixed`: 360 pages OK on the baseline, on `detachedstate` and on `inertrestyles`.
