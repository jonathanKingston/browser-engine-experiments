# SVG images in WebGL textures

Servo ignored an SVG `<img>` passed to `texImage2D` or `texSubImage2D`, without an error. The pending patch `svgtexture` draws and uploads it. All 75 pages that this blocked can now pass: 41 with 2D textures, and 34 with 3D textures once the 3D calls exist.

These results stay out of the WPT score, the priority counts and the dashboard.

## Results

The pages come from the Khronos WebGL tests in Servo's own tree at the pin, and ran with the runner from `claude/explore-extra-suites`. Both builds were Linux release builds with software rendering, on stage 1299, `opfssync`.

| Pages | Before | With `svgtexture` | With the 3D texture patches too |
|---|---:|---:|---:|
| 41 for 2D textures | 0 | 41 | 41 |
| 34 for 3D textures | 0 | 0 | 34 |

`conformance/textures/misc/texture-upload-size.html` passes too. It checks the size of an SVG upload.

The 3D pages also need [the 3D texture calls](https://github.com/jonathanKingston/browser-engine-experiments/pull/455), which are a separate pending change. They ran on a build with both. The two changes don't compile together as they are. See [below](#with-the-3d-texture-patches).

The comparison of all 2,099 WebGL pages outside `deqp` is still running.

The patch also moves the code that draws SVG images on ordinary pages. On 1,014 WPT pages that use SVG images, or images in a canvas, none was lost.

## What size to draw at

The [WebGL specification](https://registry.khronos.org/webgl/specs/latest/1.0/#TEXTURE_UPLOAD_SIZE) says that the texture gets the current `width` and `height` properties of the `<img>`. [KhronosGroup/WebGL#1503](https://github.com/KhronosGroup/WebGL/issues/1503) has been open since 2016. It says that those properties are 0 for an SVG without its own size, and suggests following `drawImage()` instead. HTML now gives such an image a default size, so they are no longer 0 and the rule works as written. The patch follows it.

The specification doesn't say how the drawing fits that size. The patch stretches the image from its default size, even if the SVG has a `viewBox` that would leave empty bands. Chromium does the same.

We compared 52 cases with Chromium 159. They cover sizes, attributes, styles, flipping, premultiplied alpha, transparency and other origins. These differ:

| Case | Chromium | The patch |
|---|---|---|
| No `width` or no `height` in the SVG, or a percentage | `INVALID_VALUE` | Uploads at the size of the `<img>`, as specified |
| Zero size in the SVG, or an image that failed to load | `INVALID_VALUE` | Uploads nothing and reports no error, as for other images in Servo |
| Larger than any texture | `OUT_OF_MEMORY` or `INVALID_VALUE` | `INVALID_VALUE` |
| `foreignObject` | Drawn | Not drawn. Servo's SVG renderer doesn't support it anywhere |
| An `<img>` just moved to another document | Uploads | Uploads nothing until the image loads again |

The other differences are in rounding: a fractional size, one color level, and the result of 400 nested groups.

## Limits

- An empty size, or more than 8192 × 8192 pixels in total, gives `OUT_OF_MEMORY`. The page chooses the size, so this limits the memory for one upload to 256 MiB for the drawing, and as much again for the copy that is sent.
- The image is drawn again for each upload. 200 uploads of a small image took 0.6 seconds, and one of 8192 × 8192 took 0.5 seconds.
- A slow SVG holds up the page while it is drawn.
- `drawImage()`, `createPattern()`, `createImageBitmap()`, `VideoFrame` and WebGPU still ignore SVG images. They can use the same function, `ImageCache::draw_vector_image`, in a separate patch.

## Reading other origins

The check for a cross-origin image runs before anything is drawn, and throws a `SecurityError` whatever the size. A same-origin address that redirects to another origin throws too.

Servo's SVG renderer doesn't fetch anything. An `<image>` in the SVG shows only if it is a `data:` URL, and `foreignObject` is skipped, so the pixels can't include something from another origin.

Each document numbers its own images. After an `<img>` moves to another document, its number could mean a different image there. Servo resets the image when it moves, and we could not reach such a mix-up. The patch still checks the origin of the image it drew.

## With the 3D texture patches

Measuring the `<img>` can update layout, so `get_image_pixels` now needs a `JSContext`. Servo's bindings give every overload of a method the same context. All overloads of `texImage3D` and `texSubImage3D` therefore have to move from `no_gc` to `cx` in `Bindings.conf` and take `cx: &mut JSContext`, as this patch does for 2D. `get_image_pixels` then takes `cx`, and the other uses become `cx.no_gc()`. Whichever change lands second needs this. The patches also touch neighboring lines in `Bindings.conf`, so they only apply together with `git apply --3way`.

`svgnosize`, also pending, changes the code that this patch moves into `draw_svg`. The later one needs rebasing.
