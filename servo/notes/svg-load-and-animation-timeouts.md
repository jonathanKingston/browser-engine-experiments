# SVG pages that waited for a load or an animation

Twenty-nine WPT pages with SVG timed out on `workerfetchbody`. Stages 1170–1176, from `svginertcopy` to `svgindividualtransforms`, fix 22 of them. Two more now fail instead, one finishes with a failure, and four still time out.

The [matched pair](../results/focused/svgindividualtransforms.json.gz) covers 3,348 URLs: the 29 pages, all of `/svg/`, every other URL with `svg` in its name, and the `img`, DOM event, animation model and clip path animation directories. It ran on Linux x86_64. Both runs left out `--enable-webtransport-h3`, because the machine has no IPv6. No page in the pair uses it.

It gained 34 pages and 81 assertions, and lost four pages. Timeouts fell from 68 to 41. Nothing crashed on either build.

Each stage was also built and run on the 53 pages that are named or changed.

| Stage | Pages gained | What changes |
|---|---:|---|
| `svginertcopy` | 0 | Images and handlers run once instead of on every redraw |
| `svgloadevent` | 5 | `load` fires at each outermost `svg` |
| `svgdomevents` | 7 | Any DOM event can start or end an animation |
| `svgimageload` | 13 | `image` loads, reports the result and can be removed |
| `svgimagedraw` | 2, loses 4 | The loaded image is drawn |
| `svgcssanimations` | 5 | CSS animations inside an SVG are no longer canceled |
| `svgindividualtransforms` | 2 | `translate`, `rotate` and `scale` are drawn |

## Causes

**Images.** An SVG `image` never fetched. It queued `error` each time `href` was set, and ignored its removal. `svgimageload` loads it with a hidden `img`. This is the patch in [#311](https://github.com/jonathanKingston/browser-engine-experiments/pull/311), fitted to a series without `autosizes`. Whichever lands second should drop its copy.

**Drawing.** Inline SVG is drawn from a serialized copy, and its decoder cannot fetch. `svgimagedraw` gives the copy a `data:` URL. An image that loads, breaks or goes away now drops the cached copy of its own SVG and of any SVG that refers to it with `use`. One page changed the images from script and another loaded the same result, and the screenshots were identical.

**Repeated errors.** Each redraw cloned the SVG into the live document. Every clone loaded its images again and compiled its handlers again. A page with one broken `image` and an animation saw 184 `error` events, and an `img` with `onload` in a `foreignObject` also ran it 184 times. Each now happens once. This was the cause of the `error` events during animations.

**Load events.** Only the root of an SVG document received `load`. The specification says that all structurally external elements and the outermost `svg` get it. Chromium and WebKit fire it at each outermost `svg` just before the window’s own event, and Gecko when the parser reaches the end tag. `svgloadevent` follows the first two. It fires in HTML, shadow trees and `foreignObject`, but not at a nested `svg`, another SVG element, or an `svg` added later.

**Event timing.** `begin` and `end` accepted only `beginEvent`, `endEvent` and `repeatEvent`, and only with an ID. No other event could start an animation, whatever element it came from. `svgdomevents` acts as a bubbling listener on the event base, so `stopPropagation()` in the base’s own listeners does not block it.

**CSS animations.** Elements inside an SVG have no layout box, so the next layout canceled their animations as not rendered. `svgcssanimations` keeps them while the outermost `svg` is rendered. A tick redraws the SVG only when a transform changes. The first version redrew on every tick, and a page with a `clip-path` animation never settled for its screenshot.

## Lost pages

Four `density-corrected-image-svg` pages passed because no image was drawn on either side. They now draw, and fail because Servo ignores the EXIF resolution. The same pages for `img` fail before and after.

## Pages that still fail

| Page | Result | Reason |
|---|---|---|
| `non-scaling-stroke-002.html` | Timeout | It starts from an SVG `script` in HTML, which never runs ([#199](https://github.com/jonathanKingston/browser-engine-experiments/issues/199)). `svgscriptend` reports these scripts to the parser. The two were not tried together. |
| `use-external-resource-with-revalidation.tentative.html` | Timeout | `use` does not load other files. |
| `svg-mouse-listener.html` | Timeout | Hit testing returns the `svg`, never a shape in it, so the `rect` gets no click. |
| `resize-observer/svg.html` | Timeout | Sizes come from the layout box, so shapes always report zero. `text` would also need a bounding box, which Servo cannot measure. |
| `slider-switch.html` | Fail | `set` cannot animate `display`. |
| `href-a-element-attr-change.html` | Fail | The copy ignores stylesheets in the document. |
| `clip-path-animation-neutral-keyframe-svg-smil.html` | Fail | Same. The animated `fill` is drawn, but the reference sets its `fill` in a stylesheet. |

`clip-path-animation-svg.html` and `clip-path-animation-svg-zoom.html` pass, but prove little. Neither the page nor its reference draws the `clip-path`.

## Limits

- Images are stored in the copy as PNG, with only the first frame of an animated image. The source of a loaded SVG image stays in memory.
- Only `translate`, `rotate`, `scale` and `transform` are drawn from an animation. Animations made with `element.animate()` do not redraw the SVG.
- Percentage translations and 3D transforms are ignored, as they were for `transform`.
- An inline `transform` that the decoder cannot parse, such as `skewX(10deg)`, still replaces the computed one. This hides the other three properties too.
- An `image` with a width of 1e30 crashed the browser. A `data:` image did this before the patches, and `svgimageload` let an image from a URL do it too. `svgimagesize` skips such an image instead.

## Other checks

- All seven stages build one at a time, and the last passes crown.
- `servo_fuzz.py --relayout` ran 200 SVG pages on both builds. Page `svg-24` sometimes has a stale layout, on 6 of 8 repeats before and 2 of 8 after.
- Script changes to `translate`, `rotate`, `scale` and `transform` matched a fresh load, with values from 0 and 1e-9 to 1e30 pixels and 1e9 degrees.
- Broken, empty, 1×1 and 4000×3000 images draw as expected.
