# Canvas and images that Safari passes

The batch `bitmapcolorconversion` started from the WPT pages for canvas, image formats, JavaScript and WebAssembly that Safari passes and Servo failed. It holds 52 entries. [Patches to SpiderMonkey](spidermonkey.md) and [cross-origin isolation](opener-policy.md#cross-origin-isolation) have their own notes. This one covers the rest.

## Color

A 2D canvas can be in Display P3, with 8 bits for each channel. Images with a color profile are converted to sRGB for the page. If a canvas in Display P3 draws them, they are converted to that instead, so colors that sRGB can't hold survive. SVG images do the same. An image with an HDR transfer function is not tone mapped.

`createImageBitmap()` with `colorSpaceConversion: "none"` leaves the colors of a blob as they are in the file, except in AVIF and JPEG XL images. An `img` element is always converted.

Servo accepts `colorType: "float16"` but stores 8 bits for each channel, as before. Eleven pages about it passed as long as Servo also ignored `colorSpace`, and fail now. They draw Display P3 colors in an sRGB canvas, which can only hold them with floating point numbers, or read dark colors back from a Display P3 canvas more exactly than 8 bits allow. Safari fails them too. Two of them ask for `pixelFormat: "rgba-float16"`, which isn't supported either.

`paint2d-conicGradient.https.html` also passed only because neither the page nor its reference drew anything. Paint worklets are off by default.

## Formats

JPEG XL uses the `jxl` crate and AVIF uses `rav1d`. Both are Rust. The assembly in `rav1d` is off, so a large AVIF image takes longer to decode than in a browser with dav1d.

## Text

Text follows the attributes of the context, then the `font` attribute. The [differences from the specification](specification-differences.md) list what happens where WPT and the standard disagree about them.

## Pages that still fail

| Pages | Cause |
|---:|---|
| 5 | They draw a video. This build has the dummy media backend, which plays nothing. They were not run with GStreamer. |
| 1 | `createImageBitmap.svg.dataURI.html` has HTML in a `foreignObject` of an SVG image, which `resvg` doesn't draw. |
| 1 | `drawImage-from-blob.tentative.html` compares a scaled canvas image with a scaled `img`. They differ by up to 2 of 255 along the edges, because two different scalers draw them. |
| 1 | `jpegxl/imagedecoder.https.html` needs the `ImageDecoder` interface of WebCodecs. |
