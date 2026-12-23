# CSS custom highlights

Working plan for the [CSS Custom Highlight API](https://drafts.csswg.org/css-highlight-api-1/). The patches are still being written: none has been built or tested yet.

## What is there today

- `::selection` is an eager pseudo-element. Its style is computed for each element during restyle and copied into the inline boxes.
- The document selection reaches layout as one range per text run. Changing it updates the run in place and asks for a new display list, without layout.
- Only the selection's background is painted. Its colour, decorations and shadows are ignored.
- Stylo parses `::highlight()` for Gecko only. Its lazy pseudo-element lookup, functional pseudo-element buckets and highlight property list are shared, so Servo can use them. Highlight inheritance is not in Stylo.

## Plan

| Entry | Contents | Estimated lines |
| --- | --- | ---: |
| `highlightregistry` | `Highlight`, `HighlightRegistry` and `CSS.highlights` | 350 |
| `highlightpseudo` | `::highlight(name)` and `::highlight(*)`, their cascade, inheritance and computed style | 350 |
| `highlightpaint` | Painting, priority and repainting | 700 |

Script turns the registered ranges into sorted offsets for each text node. It does this again when the registry, a highlight, a range or the tree changes. Layout keeps a table from text node to offsets and highlight styles, outside the box tree. The display list reads that table. A highlight change then needs a new display list and no layout, and rebuilding a box cannot leave an old highlight behind.
