# Drawing inline SVG directly

Servo draws an inline `svg` element as an image: it writes the element out as markup, reads that again and draws it on another thread. [Two patches](svg-last-drawing.md) stop it from vanishing or lagging far behind on a change, but every change still draws all of it again.

`svgdirectdrawing` draws the elements from the DOM instead, and only the ones that changed. This is the first of four stages. It is off by default.

## What it does

Set `layout_svg_direct_drawing_enabled` and `layout_css_svg_properties_enabled` to turn it on. `layout_svg_direct_drawing_log_enabled` prints how long each drawing took, or why the SVG became one image.

- Script makes a list of what the elements draw, from their computed style. It does this after layout and before the display list, so a change shows in the same frame.
- The display list builder asks for the images, because only it knows the transforms around the SVG. They are drawn with tiny-skia at that scale, so a scaled SVG stays sharp.
- An element that has changed before gets an image of its own. Unchanged neighbors share one. Opacity is applied when the page is put together, so changing it draws nothing again.
- Text, `image`, and shapes with gradients or patterns go through resvg one element at a time. Real charts have these, so shapes alone would not have helped them.
- An SVG that uses anything else still becomes one image. That includes animations, `use`, clip paths, masks, filters and markers.

Three changes also apply with the preference off. A percentage of the viewport is no longer off by a rounding error, the diagonal that a circle's `r` refers to is exact, and a nested `svg` without a size gives its contents 100% instead of 0.

## Speed

Time from moving the pointer over a bar until the new color is on the screen, for 24 moves, on Linux with software rendering and a quick build. Both columns are the same build.

| Page | Off, median | On, median |
|---|---:|---:|
| A chart with 12 bars | 51 ms | 26 ms |
| The same chart with 4,000 more paths | 170 ms | 25 ms |

The first move takes over half a second either way. Drawing the SVG is about 13 ms of that. A page with 11 `div` elements and no SVG takes about 145 ms for its first move, so part of the wait has nothing to do with SVG. We did not find the rest.

An SVG whose container scales on every frame moves at the full frame rate either way. In one run on the smaller chart, Servo used 267 MB with it on and 258 MB with it off.

## Tests

We ran the 3,171 WPT pages in the `svg` folder or with `<svg` in their source.

- Off: the same as before the patch, down to each assertion, except one assertion in `textpath-textlength-text-anchor-003.tentative.svg`. That page changes between runs, because of when its font loads.
- On: 2,767 pages pass, against 2,768 with it off. `abspos.html` and `css-skew-002.html` start to pass. No page crashes.
- `mask-nested-clip-path-010.svg` fails. It has a 10,000 pixel wide SVG with a clip path, so it still becomes one image, which is blurry at that size. The reference is drawn directly now, and is sharp.
- `old-content-object-view-box-clip-path-reference.html` fails in some runs, only with it on. We did not find out why.

[`svg-changes.py`](../bench/svg-changes.py) makes random changes to SVGs from script. What script measures is the same with it on and off, on all 51 pages. The pictures differ on 25 of them, by at most 34 pixels at the edges of shapes.

In an earlier trial, 1,739 of the 3,171 pages were drawn directly throughout, and 1,050 became one image at least once. A page can have more than one reason:

| Reason | Pages |
|---|---:|
| Animation | 354 |
| Clip path | 162 |
| Filter | 151 |
| Another element, such as `use` or `switch` | 140 |
| `textPath` | 65 |
| Mask | 64 |
| Marker | 41 |
| `vector-effect` | 22 |
| Blend mode | 15 |

## What is left

- The next stages add animation, clip paths, `use` and markers, and then filters, masks and `textPath`. The last is a full Mac run before turning it on.
- The first image of a page waits for a key from the painting thread, once for 237 ms while the page loaded.
- A gradient or pattern in another SVG makes the whole SVG one image, because its changes would not draw the elements again.
- We did not run it on macOS, or as an optimized build. It has no unit tests of its own.
