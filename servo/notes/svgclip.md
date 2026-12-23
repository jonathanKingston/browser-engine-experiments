# Same-document SVG path clips on CSS boxes

A CSS box can now use `clip-path: url(#id)` when the first element with that ID in the document is an SVG `<clipPath>` with a single `<path>` child. Layout uses the path’s `d` attribute and the existing image mask. It scales the path to the border box for `objectBoundingBox` and applies zoom for user space. It reads `clip-rule` from the path or the clip resource.

The patch skips resources with multiple children, other shapes, or a `transform` or `clip-path` attribute on either element. It does not resolve external resources or read computed styles for the SVG attributes.

## Matched controls

All three Mac release builds ran the same 661 URLs on Apple silicon. Each row compares two of those runs.

| Comparison | Before | After | Gained | Lost | Priority gained | Priority lost |
|---|---:|---:|---:|---:|---:|---:|
| [`clippolygon` to `clippathshape`](../results/batches/clippolygon-clippathshape-mac.json.gz) | 375 | 367 | 4 | 12 | 2 | 12 |
| `clippathshape` to `svgclip` | 367 | 385 | 18 | 0 | 18 | 0 |
| [`clippolygon` to `svgclip`](../results/batches/clippolygon-svgclip-mac.json.gz) | 375 | 385 | 10 | 0 | 8 | 0 |

The middle row is the focused pair for `svgclip`. Priority counts pages that Chrome and Safari both pass. All three builds timed out on the same eight pages. None crashed. No individual assertion changed.

The 12 losses match the pages lost in the earlier Linux `clippathshape` pair. Their references use SVG path clips. The Mac `svgclip` build recovered all 12, retained the four new passes and gained six more on `clip-path-shape-005.html` through `010.html`. The final row measures the combined change directly. A reftest match alone cannot establish that both sides render correctly. The Linux result remains separate, and these comparisons leave the full score unchanged.

## Measured order

These are local experiment numbers. The run shared the series through 911 `columnedges` and then used 912 `smallcaps`, 913 `mutationorder`, 914 `locationvalueof`, 915 `audiocompressor`, 916 `backdroproot`, 917 `animatedopacity`, 918 `focusvisible` and 919 `stylenonce`. This order omitted the WebDriver series ending in `wdparentframe` and the separate `maskimage` patch. Some earlier experimental patches differ from the pending versions.

| Experiment | Stage | Measured Servo tree |
|---:|---|---|
| 920 | `clippolygon` | `f5cc63726daad5202bb5c2b82b0fd74529cebe87` |
| 921 | `clippathshape` | `8b5c05698722c0377a674d64686a9b414ff3596e` |
| 922 | `svgclip` | `5b172c814a4a90c0c442d4f22d01ede9c61a4cba` |

The three builds used Stylo tree `2e32b643c51aa1c7638bed3167d3b721c4edc337` and WPT revision `c154e12b61df783fb65da501f1b414c4a35db3bb`. The `clippolygon` patch includes the `WritingModeExt` import preserved by #276. Repeat the comparisons on the eventual landing order before crediting that stack.

Drop this patch when Servo resolves these local path clips directly and the same controls confirm the references still match.
