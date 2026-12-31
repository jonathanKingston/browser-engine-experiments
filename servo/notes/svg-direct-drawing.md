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

## Animated opacity and transforms (`svgkeptdrawings`)

The home page of artificialanalysis.ai has a background of eight `use` elements with masks that fade in and out. Direct drawing handled it, but made all eight again for every frame. Four things were in the way:

- An animation makes a new style for every frame, and any new style meant a new drawing. Now only a difference in the values counts, and not in the opacity or transform of the element itself.
- Every frame of a CSS animation also gave the element a new version, as if its content had changed.
- The shapes are in another `svg` element of the page, where the check for changes didn't look.
- The background is in a link, so its styles have a second one for visited links. That one is compared too.

Script time to update the background for a frame, on Linux with a quick build:

| Page | Before | After |
|---|---:|---:|
| The live page | 3.1 ms | 0.2 ms |
| Only the background, in a test page | 3.6 ms | 0.13 ms |

On this machine the live page doesn't use less of the processor. It draws about 38 frames a second instead of 22, and most of the time goes to drawing in software. We did not measure it on macOS.

The renderer also warned that it can't parse `transform: none`, about 300 times a second on that page. It now accepts it. The drawings were right before too.

The 3,171 SVG pages and 1,198 pages for animations, scroll animations, highlights and live collections give the same results as before, apart from `svg-with-outline.html`, which varies on every build. This was built at stage 3,184 with the SVG entries up to `svgdirectdrawing`. The patches apply to stage 3,211, but we did not build that.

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

## Huge radii (`svghugearcs`)

A circle, an ellipse, a rounded corner or an arc becomes a few cubic curves. The curves for the renderer were always within 0.1 of the exact shape, so a larger radius needs more of them: over two million for `r="1e38"`. Direct drawing builds and compares these paths on the page's own thread, and one such circle blocked the page for 3 seconds. Before direct drawing, and without our patches, a worker thread did this.

`svghugearcs` allows an error as large as the rounding of a float of that size. Single-precision points can't hold more anyway. The limit starts to matter for a radius above about 840,000. Script's `geometry.rs` and `usvg` both have it, because a shape with a gradient, for example, goes through `usvg` on the same thread.

| Shape (one run each, first frame) | Before | After |
|---|---:|---:|
| `<circle r="1e38" stroke="red" stroke-dasharray="5"/>` | 7,428 ms | 88 ms |
| `<circle r="1e38" stroke="red"/>` | 3,143 ms | 5 ms |
| `<rect width="1e38" height="1e38" rx="1e38"/>` | 2,821 ms | 5 ms |
| `<ellipse rx="1e38" ry="5"/>` | 2,387 ms | 10 ms |
| The same circle with a gradient | 242 ms | 5 ms |
| `<circle r="1e30">` with a gradient | 20 ms | 12 ms |

[svg-huge-arcs.html](../bench/svg-huge-arcs.html) shows edges of such shapes, and exact polylines with `?reference`. Screenshots before and after are the same for radii up to 1,000,000. From 2,000,000 to 10,000,000 they differ by up to 26 pixels of area in a square of 1,600. Both are 160 to 290 pixels away from the polylines there, as the points no longer fit in a float, and 805 for rounded rectangles at 10,000,000.

`servo_fuzz.py` found this. `svg` seeds 27091, 27518 and 28701 timed out and now pass. The other failures in 1,000 pages from seed 28000 are the same five with and without the fix. Two are for `svgeffectregions`, two for `hiddenforeignobjects`, and seed 28672 has a `transform: scale(0)` on the root. The contents of a `foreignObject` then report no size, which is right, but at their old position instead of at 0, 0. 6,244 WPT pages for SVG, masks, filters and images give the same results. The new test in `usvg` fails without the fix, and all of its tests pass with it.

A `<path>` with an arc of radius 1e38 is still slow if `usvg` draws it, as it is without our patches. The `svgtypes` crate, which reads the path, has the same limit of 0.1, and removes each curve from the front of a list. With a gradient, a radius of 1e30 takes 0.7 seconds on the page's own thread, and 1e38 didn't finish in 9 seconds.

The pending [`svgpathbuffer` patch](svg-path-buffer.md) removes the quadratic copying from that parser without changing its curves or tolerance. Huge paths still generate and store every curve, so their time and memory use remain linear in the number of curves.
