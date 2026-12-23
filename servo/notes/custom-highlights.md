# CSS custom highlights

Four pending entries add the [CSS Custom Highlight API](https://drafts.csswg.org/css-highlight-api-1/) for text. They were measured together after `zoomtypedom`, stage 1103.

| Entry | Contents |
| --- | --- |
| `maplikeget` | A maplike `get()` returns undefined for a missing entry. `CSS.highlights.get()` needs it. |
| `highlightregistry` | `Highlight`, `HighlightRegistry` and `CSS.highlights` |
| `highlightpseudo` | `::highlight(name)` and `::highlight(*)`, their cascade, inheritance and computed style |
| `highlightpaint` | Painting, priority and repainting |

## How it works

Highlight styles are lazy pseudo-element styles. Each one inherits from the same highlight on the parent in the flat tree, and properties that do not apply to highlights come from the element itself. The style records whether any highlight set `color`, because `currentcolor` otherwise means the color of the layer below.

Script turns the registered ranges into sorted offsets for each text node. It does this again when the registry, a highlight, a range or the document changes. Layout keeps a table from text node to offsets and styles, outside the box tree, and asks for a new display list when that table changes. A highlight change therefore needs no layout, and rebuilding a box cannot leave an old highlight behind.

A text fragment is split where its highlights change. The order from the bottom is the text's own shadows, then the background and shadows of each highlight, the selection, the underlines and overlines, the text and the line-throughs. Text without highlights takes the path it had before.

## Measurements

The pair covers 2,502 pages: the highlight, `css-pseudo`, text decoration, white space, text transform, container query, CSSOM, selection and range directories. Linux x86_64, without the WebTransport server because the container has no IPv6.

| | Before | After |
| --- | ---: | ---: |
| Pages passed | 1,632 | 1,749 |
| Timeouts | 22 | 3 |

All 17 timed-out highlight pages now pass, and so does `pseudo-elements-012.html`. `pseudo-elements-010.html` no longer times out but still fails. The three timeouts left do not use highlights: `container-for-cue.html`, `CSSStyleSheet-constructable-concat.html` and `selectall-and-find-svg-text-on-selectstart.html`.

Three pages lost their pass. The script on each used to stop at `CSS.highlights`, so the test and its reference looked the same by accident:

- `custom-highlight-font-metrics-003.html` needs `::selection` to paint decorations.
- `custom-highlight-painting-below-grammar.html` needs `::grammar-error`.
- `custom-highlight-painting-user-select-none.html` needs the selection to skip `user-select: none`. The unpatched build paints the selection there too, without any highlight.

Another 39 script changes gave the same screenshot as a page that started in the final state, with and without a forced layout after the change. They cover ranges, highlights, the registry, stylesheets, text and tree edits, shadow trees, invalid static ranges, empty text and 20,000 ranges on one text node. `servo_fuzz.py --relayout` gave the same results on both builds.

## What remains

- `highlightsFromPoint()`.
- Highlights over images, and `opacity` and animations on highlights.
- Color, decorations and shadows for `::selection`, and `::target-text`, `::spelling-error` and `::grammar-error`. Most of the `css-pseudo` highlight pages that still fail need one of these.
- Container queries, which are off by default. If only a highlight uses the size of a container, the first paint can use the viewport instead. `custom-highlight-container-metrics-002` to `006` and `pseudo-elements-010` and `011` fail with the preference on.
- Deleting an entry during iteration skips the next one. Servo's setlike and maplike iterators keep an index.
