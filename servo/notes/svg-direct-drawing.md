# Drawing inline SVG directly (a trial)

Servo draws an inline `svg` element as an image: it writes the element out as markup, reads that again and draws it on another thread. [Two patches](svg-last-drawing.md) stop it from vanishing or lagging far behind on a change, but every change still draws all of it again.

This trial draws the elements from the DOM instead, and only the ones that changed. It isn't part of the series. The patch is [`servo/bench/svg-direct/spike.patch`](../bench/svg-direct/spike.patch). It applies on top of `svgusecustompaint` with the pending `svglastdrawing` and `svgdrawinprogress`.

## What it does

Set `layout_svg_direct_drawing_enabled` and `layout_css_svg_properties_enabled` to turn it on. It is off by default. `layout_svg_direct_drawing_log_enabled` prints how long each drawing took, or why the SVG fell back to an image.

- Groups, basic shapes, paths, transforms and solid colors are drawn from computed style, with tiny-skia, into small images. An element that has changed before gets its own. Unchanged neighbors share one.
- Opacity is applied when the page is put together, so changing it draws nothing again.
- Text, `image`, and shapes with gradients or patterns go through resvg one element at a time. Real charts have these, so shapes alone would not have helped them.
- An SVG that uses anything else is drawn as one image, as before. That includes animations, `use`, clip paths, masks, filters and markers.

## Speed

Time from moving the pointer over a bar until the new color is on the screen. 24 moves per run, two runs each, on Linux with software rendering and a quick build.

| Page | One image, median | Drawn directly, median |
|---|---:|---:|
| A chart with 12 bars | 49 and 51 ms | 25 and 28 ms |
| The same chart with 4,000 more paths | 176 and 182 ms | 31 and 32 ms |

The first move is slow either way, at 510 to 726 ms. On the live page that led to the earlier patches, the highlight changed 29 times in 14 seconds, against 17 with one image. That was one run each, on an earlier build of the trial.

## Tests

We ran the 3,171 WPT pages in the `svg` folder or with `<svg` in their source, with the preference on and off.

- 3,138 give the same result, down to each assertion. 30 lose something and 3 gain something. No page crashes.
- 2,768 pass with it off and 2,741 with it on. Of the three gains, only `abspos.html` is real. `svg-with-outline.html` and `SVGLength-px-with-context.html` change between runs anyway. Of the losses, `old-content-object-view-box-clip-path-reference.html` passes in some runs.
- 1,739 pages were drawn directly throughout, and 1,295 of those had something to draw. 1,050 fell back at least once. 382 never tried.

| Reason for falling back | Pages |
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

## What is wrong with it

- The images don't follow a scale on an ancestor, so a scaled SVG is blurry.
- A `viewBox` without width or height should draw nothing. The parser drops such a value before the check sees it.
- Some changes to gradients and to `stroke-box` transforms don't draw again.
- The largest contentful paint test for an image inside an SVG times out. We don't know why.
- Layout runs twice when a drawing changes, because the drawing is made after the first run.
- One early drawing took 615 ms. We suspect the wait for new image keys, but did not confirm it.

After these runs we only formatted the patch. The new build gives the same results on 31 of the 33 pages that differ. The other two are `SVGLength-px-with-context.html` and the view transition page above.

We did not run it on macOS, or as an optimized build. It has no unit tests of its own.
