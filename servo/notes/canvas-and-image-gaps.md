# Canvas and images that Safari passes

The batch `bitmapcolorconversion` started from the WPT pages for canvas, image formats, JavaScript and WebAssembly that Safari passes and Servo failed. It holds 52 entries. [Patches to SpiderMonkey](spidermonkey.md) and [cross-origin isolation](opener-policy.md#cross-origin-isolation) have their own notes. This one covers the rest.

## Color

A 2D canvas can be in Display P3, with 8 bits for each channel. Images with a color profile are converted to sRGB for the page. If a canvas in Display P3 draws them, they are converted to that instead, so colors that sRGB can't hold survive. SVG images do the same. An image with an HDR transfer function is not tone mapped.

`createImageBitmap()` with `colorSpaceConversion: "none"` leaves the colors of a blob as they are in the file, except in AVIF and JPEG XL images. An `img` element is always converted.

Servo accepts `colorType: "float16"` but stores 8 bits for each channel, as before. Eleven pages about it passed as long as Servo also ignored `colorSpace`, and fail now. They draw Display P3 colors in an sRGB canvas, which can only hold them with floating point numbers, or read dark colors back from a Display P3 canvas more exactly than 8 bits allow. Safari fails them too. Two of them ask for `pixelFormat: "rgba-float16"`, which isn't supported either.

`paint2d-conicGradient.https.html` also passed only because neither the page nor its reference drew anything. Paint worklets are off by default.

## Formats

JPEG XL uses the `jxl` crate and AVIF uses `rav1d`. Both are Rust. The assembly in `rav1d` is off, so a large AVIF image takes longer to decode than in a browser with dav1d.

## ImageDecoder

The entry `imagedecoder` adds the `ImageDecoder` interface of WebCodecs on top of the batch, with the image formats that Servo already decodes. On 1,289 pages for WebCodecs, streams, JPEG XL, compression, fetch and `ImageBitmap`, 908 passed before and 911 after. Both `ImageDecoder` pages for JPEG XL and the two about animations without a delay pass. `streams/readable-byte-streams/crashtests/cross-realm-read.html` timed out in that run. In three repeats of the 320 stream pages it passed each time with the entry, and timed out once without it.

Neither version of `webcodecs/image-decoder.https.any.html` passes, and both time out where every subtest failed at once before. What is missing:

- The codecs decode a whole image at once. So a stream has no tracks until it ends, and a page can't show the first frames of an animation that is still loading. The subtest about a stream that never ends waits for them.
- Frames are always RGB. A page that asks for the YUV planes of a JPEG, WebP or AVIF gets `RGBA`.
- An AVIF with a still picture and an animation has one track instead of two.
- `desiredWidth` and `desiredHeight` are checked but don't change the size, which the specification allows.
- `SharedArrayBuffer` is not accepted as data.
- A cut off PNG is an `InvalidStateError` if no part of it can be shown, where WPT expects an `EncodingError` later.

Two subtests expect a constructor that accepts the type `junk/type`. The [specification](https://www.w3.org/TR/webcodecs/#dom-imagedecoder-imagedecoder) asks for a `TypeError`, which is what the entry throws. `decode()` waits for the tracks if they aren't known yet. The specification rejects it in that case, but then its own step that waits for the tracks would never be needed, and WPT calls `decode()` right after the constructor.

`webcodecs/image-decoder-image-orientation-none.https.html` still fails. It expects `image-orientation: none` on a canvas to apply to the frames drawn into it.

## Text

Text follows the attributes of the context, then the `font` attribute. The [differences from the specification](specification-differences.md) list what happens where WPT and the standard disagree about them.

## HTML in SVG images

Servo gives the HTML in a `foreignObject` of an SVG image a layout of its own, and draws the display list from it into the image. With several processes, the display list goes through another thread, and Servo drew the image without the HTML if the list had not arrived yet. `foreignobjectlists` waits for it. A page that drew 150 such images on a canvas got 34 of them right with several processes before a fix of this kind, and all 150 after. With one process it always got all of them.

The saved comparison of `islamiceras` was measured with another version of that fix, before `foreignobjectlists` landed. So two of the eight pages it gains belong to that stage: `createImageBitmap.svg.dataURI.html` and `svg-script-is-ignored.html`.

## Pages that still fail

This counts the full run of `avifsignature` on macOS with GStreamer and a process for each site, and the entries up to `islamiceras`.

| Pages | Cause |
|---:|---|
| 1 | `drawImage-from-blob.tentative.html` compares a scaled canvas image with a scaled `img`. They differ by up to 2 of 255 in 762 pixels, because two different scalers draw them. The page should allow that. |

### Pages that draw a video

Five pages draw a video, and need a build with GStreamer. All five pass with these entries:

* `bilinearbitmaps`: `resizeQuality: "low"` averaged more pixels than `drawImage()` does. In `canvas-createImageBitmap-video-resize.html`, two pixels of a frame at half size differed by up to 46 of 255, and the page allows 33. It is bilinear now. `medium`, `high` and the default didn't change.
* `rec2020video`: the player converts frames to RGB, and only looks at their matrix, not at their primaries and transfer function. So `canvas-display-p3-drawImage-video.html` and `canvas-display-p3-drawImage-ImageBitmap-video.html` got pale colors from a Rec. 2020 video. A frame now remembers what its colors are. A 2D canvas and `createImageBitmap()` get them in Display P3, and WebGL in sRGB. Colors outside of that are clipped. `colorSpaceConversion: "none"` and `UNPACK_COLORSPACE_CONVERSION_WEBGL` turn the conversion off. WebGPU and `VideoFrame` still get the colors of the file.

The video on the page itself still shows Rec. 2020 as if it were sRGB. Video with a high dynamic range is not converted anywhere, because it needs tone mapping.
