# Drawing inline SVG directly

Servo draws an inline `svg` element as an image: it writes the element out as markup, reads that again and draws it on another thread. [Earlier patches](svg-last-drawing.md) stop it from vanishing or lagging far behind on a change, but every change still draws all of it again.

`svgdirectdrawing` draws the elements from the DOM instead, and only the ones that changed. It is on by default, wherever the SVG properties (`layout_css_svg_properties_enabled`) are.

## What it does

It needs `layout_css_svg_properties_enabled`, which comes with the experimental features. Without that nothing changes. Set `layout_svg_direct_drawing_enabled` to false to go back to one image. `layout_svg_direct_drawing_log_enabled` prints how long each drawing took, or why the SVG became one image.

- Script makes a list of what the elements draw, from their computed style. It does this after layout and before the display list, so a change shows in the same frame.
- The display list builder asks for the images, because only it knows the transforms around the SVG. They are drawn with tiny-skia at that scale, so a scaled SVG stays sharp.
- An element that has changed twice gets an image of its own. Unchanged neighbors share one. Opacity is applied when the page is put together, so changing it draws nothing again.
- Text, `image`, and shapes with gradients or patterns go through resvg one element at a time. Real charts have these, so shapes alone would not have helped them.
- Clip paths made of shapes are applied to what they clip. Animated shapes are drawn from their current values.
- `use`, filters, masks, markers, text on a path and other clip paths also go through resvg, as one document for the element with everything in it. The document is a part of the copy that the single image would be made from, so both ways read the same markup. It is only made again when the element, or something it refers to, changes.
- An element that blends with what is below it gets a layer of its own, and the page blends the layers. Inside an element that keeps blending to itself, such as one with opacity, all of that element is drawn as one document.
- An SVG with anything else becomes one image, as before.

Three changes also apply with the preference off. A percentage of the viewport is no longer off by a rounding error, the diagonal that a circle's `r` refers to is exact, and a nested `svg` without a size gives its contents 100% instead of 0.

## Speed

Time from moving the pointer over a bar until the new color is on the screen, on Linux with software rendering and a quick build. Both columns are the same build, with 14 moves each.

| Page | Off, median | On, median |
|---|---:|---:|
| A chart with 12 bars | 52 ms | 30 ms |
| The same chart with 4,000 more paths | 185 ms | 33 ms |
| That chart with clip paths, a blur, a marker and a `use` | 308 ms | 36 ms |

With two SMIL animations next to the 4,000 paths, a bar changed 3.5 to 4 times a second with it off and 80 to 90 times with it on.

The first move takes over half a second either way. In stage one, drawing the SVG was about 13 ms of that. A page with 11 `div` elements and no SVG takes about 145 ms for its first move, so part of the wait has nothing to do with SVG. We did not find the rest.

The slowest case we know is many elements that each need a document. The first list for an SVG with 1,000 `use` elements takes 208 ms. After that, changing a shape next to them takes about 2 ms. If the element that all of them refer to changes, they are all made again.

## Memory

Each change to an SVG that becomes one image can leave an image behind, which `svgabandonedimages` fixes. Drawing the elements directly doesn't have that problem. This is the memory of the process that holds the page, on Linux:

| Page | Off, without that fix | On |
|---|---:|---:|
| A script replaces the SVG on every frame | 369 to 948 MB in 2 minutes | between 195 and 265 MB for 8 minutes |
| A script resizes the SVG on every frame | 356 to 919 MB in 2 minutes | between 142 and 236 MB for 8 minutes |

An SVG that still becomes one image grew from 356 to 1,603 MB in 4 minutes without the fix, also with the preference on. With the fix it stayed between 220 and 248 MB.

## Tests

We ran the 3,171 WPT pages in the `svg` folder or with `<svg` in their source.

- Off: the same as before the patch, down to each assertion.
- On: 2,770 pages pass, against 2,767 with it off. `abspos.html` and `css-skew-002.html` start to pass. `svg-with-outline.html` passes too, but it also passed in one of the runs with it off. No page crashes.
- `mask-nested-clip-path-010.svg` fails. It has a 10,000 pixel wide SVG, which still becomes one image that is blurry at that size. The reference is drawn directly now, and is sharp.
- `old-content-object-view-box-clip-path-reference.html` failed in some runs of the first version, only with it on. It passed in the runs of this one. We did not find out why it failed.

On macOS we ran all 128,648 pages with it on, a process per site, at stage 3,192 (`popupopener`). 115,097 pass, against 115,025 at stage 3,177. Most of the difference comes from the 15 stages between them. We repeated every page that got worse three times with it on and three times with it off, and two of them ten more times:

- Only `mask-nested-clip-path-010.svg` is lost because of it.
- The one crash, `multiple-append-mutated-in-unload.https.html`, also happens with it off and at stage 3,177.
- `webdriver/tests/classic/element_click/iframe.py` fails with it on and off, and passed at stage 3,177. It has nothing to do with this preference, and we did not trace it.

[`svg-changes.py`](../bench/svg-changes.py) makes random changes to SVGs from script. What script measures is the same with it on and off, on all 51 pages. The pictures differ on 24 of them, by at most 143 pixels at the edges of shapes.

A page with ten kinds of blending looks the same both ways, apart from a group with both `opacity` and a blend mode. The single image leaves out its blend mode, which is wrong.

18 of the 3,171 pages still became one image at least once:

| Reason | Pages |
|---|---:|
| `vector-effect` on text, or with a gradient or marker | 7 |
| `currentScale` or `currentTranslate` | 4 |
| An animated `viewBox` | 3 |
| Larger than 8,192 pixels | 3 |
| An SVG document as an image | 1 |

These are rare on real pages, and still draw as they did before, so we left them.

## What is left

- The first image of a page waits for a key from the painting thread, once for 237 ms while the page loaded.
- We did not measure the speed on macOS or in an optimized build. It has no unit tests of its own.
