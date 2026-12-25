# SVG images in 2D canvases

Servo ignored an SVG `<img>` passed to `drawImage()`. `createPattern()` threw an error and `createImageBitmap()` rejected its promise. The patch `svgcanvas` draws the image in all three. It builds on `svgtexture`, which did the same for [WebGL textures](svg-textures.md).

## Results

We ran 1,014 WPT pages that use SVG images, or images in a canvas, three times on each build. These were Linux release builds, on stage 1504 with the 3D texture entries and `svgtexture`. Six pages gained every time, and none was lost:

- `2d.drawImage.svg.html`, for `<canvas>` and for `OffscreenCanvas`
- `drawimage_svg_image_nonuniform_scale.html`
- `createImageBitmap-svg-resize.html`
- `fecolormatrix-display-p3.html` and `fecolormatrix-special-value.html`, which draw an SVG in a canvas

The five other pages that test every kind of `createImageBitmap()` source pass one to five more subtests each.

The saved comparison has 1,007 of the pages. It leaves out seven that vary between runs of the same build. Six are `createImageBitmap` pages. They also load a video that this build can't play, and its error can end the test before the subtests report. The seventh is `embedded-svg-document-fragment-does-not-scroll-svg-document.tentative.html`.

The 80 WebGL pages for `svgtexture` still pass.

## Sizes

An SVG can lack a `width` or a `height`. If it has the other one and a `viewBox`, the missing size follows from the ratio. Otherwise:

- `drawImage()` sizes it against the canvas, [as specified](https://html.spec.whatwg.org/multipage/canvas.html#dom-context-2d-drawimage). `createPattern()` does the same. HTML doesn't give it a rule.
- `createImageBitmap()` rejects, unless the page gives both `resizeWidth` and `resizeHeight`. The image is then laid out at that size, [as specified](https://html.spec.whatwg.org/multipage/imagebitmap-and-animations.html#dom-createimagebitmap).

`drawImage()` only draws the part that can be visible, at the resolution of the canvas. This keeps the memory for a zoomed drawing close to that of the canvas. A shadow can come from a part outside the canvas, so with a shadow it draws everything, up to 8192 pixels a side.

## Compared with Chromium

We compared 164 cases with Chromium 159. They cover sizes, source rectangles, transforms, shadows, transparency, huge and empty values, and other origins. A cross-origin image makes the canvas unreadable in both, also after a redirect or when nothing visible is drawn. These differ:

| Case | Chromium | The patch |
|---|---|---|
| `createImageBitmap()` with both resize options, for an SVG without its own size | An empty bitmap | Draws the image, as specified |
| `createImageBitmap()` for an SVG with a width and a `viewBox`, but no height | Rejects | Works out the height |
| Height in percent, without a `viewBox` | Stretches the contents | Lays the image out in the canvas |
| An SVG smaller than one pixel | Mostly nothing | Draws it as one pixel |
| Zoomed in so far that the whole image would be over 2,097,152 pixels a side | Draws it | Draws nothing. The SVG renderer can panic at such a scale |
| `createPattern()` on a 100,000 pixel SVG | An empty pattern | Throws `InvalidStateError` |
| `createImageBitmap()` with a source rectangle on a 100,000 pixel SVG | Works | Rejects |

One case differed for every kind of image, so it isn’t from this patch. When the source rectangle started outside the image, Servo drew the result in the wrong place. Stage `drawimageclip` fixes that.

The [comparison for `drawimageclip`](../results/batches/svgcsstransform-drawimageclip.json.gz) has all 4,208 pages under `html/canvas` and 149 others that call `drawImage()`, on Linux at stage 1504 of Servo `875075355c`. Passes rose from 3,192 to 3,193, and none was lost. A repeat gave the same totals. Six pages under `html/canvas/element/manual/imagebitmap` vary between runs of one build: `createImageBitmap-colorSpaceConversion`, `-drawImage`, `-flipY`, `-premultiplyAlpha`, `-serializable` and `-transfer`. They fail either way, so ignore their changes here. The uncompressed SHA-256 is `839a2a37ad2a24157900744242874d1f5b60f87b63411486569db45958302e15`.

## Limits

- The image is drawn again for each call. 200 calls with a small image took 14 ms, and 20 that filled a 1000 × 1000 canvas took 72 ms. A detailed SVG takes longer, and holds up the page.
- A pattern, or a bitmap with a source rectangle, is drawn at the default size of the image. It is blurry when enlarged.
- SVG `<image>` elements, `VideoFrame`, WebGPU and CSS images in paint worklets still don't work with SVG images.
- The WPT pages for `svgView()` fragments still fail. Their test image uses `env()`, which Servo's SVG renderer doesn't support.
