# Canvas `putImageData` and `getImageData` copies

Two pending entries, `putpremultiply` and `readpixelsrect`, for [#609](https://github.com/jonathanKingston/browser-engine-experiments/issues/609). Neither changes a pixel.

## What was slow

A profile of 1,500 rounds of `createImageData(800, 600)`, `putImageData` and a one-pixel `getImageData` on the series end (`hyphensproperty`, Servo 158dd1a988):

| Where | Share |
|---|---:|
| `pixels::transform_inplace`, premultiplying one pixel at a time (Canvas thread) | 40.0% |
| Copy of the shared pixels before premultiplying (`SnapshotData::deref_mut`) | 7.2% |
| Copy of the premultiplied pixels into the canvas (`copy_surface`) | 6.7% |
| Copy of the whole canvas for the one-pixel read (`snapshot`) | 7.4% |
| Zeroing the new `ImageData` (script thread) | 10.7% |
| Copy out of the `ImageData` buffer (script thread) | 7.6% |

The pin has the same code in `CanvasData::put_image_data`, `snapshot_as_pixmap`, `copy_surface` and `read_pixels`, so this is upstream's cost. The series does not touch these functions.

## The changes

`putpremultiply` adds `pixels::copy_rgba8_image_premultiplied`. It reads the unpremultiplied pixels and writes premultiplied ones into the canvas in one pass. Each block of four pixels spreads its alphas over the colors and puts 255 in the alpha places, so all 16 bytes get the same arithmetic and the compiler uses vector instructions. The rounding is `multiply_u8_color`'s. A unit test compares every color value with every alpha, and rows that are not a multiple of the block. Snapshots in any other format take the old path.

`readpixelsrect` adds `GenericDrawTarget::snapshot_rect`, which copies the rectangle from the canvas. `getImageData` used `snapshot().get_rect(rect)`, which copied the whole canvas first.

What is left in the row: zeroing and copying the `ImageData` on the script thread, one premultiplying pass, and waking the Canvas thread.

## Timings

`servo/bench/compare/pages/mb-canvas.html`, optimized builds, `servoshell --headless`, nine rounds with the builds interleaved, ms. The range is the lowest and highest round.

| Row | `hyphensproperty` | `putpremultiply` | `readpixelsrect` |
|---|---:|---:|---:|
| `putImageData`, full canvas | 2.25 (2.06–2.42) | 1.54 (1.38–1.59) | 1.34 (1.23–1.59) |
| `getImageData`, full canvas | 1.69 (1.52–1.76) | 1.73 (1.56–1.99) | 1.49 (1.40–1.69) |

Paired by round, `putImageData` is 1.49 times faster with the first entry (1.38–1.59) and 1.60 times with both (1.37–1.87). Chrome 158 takes 0.3 ms for the row on the same machine, so the row is still about four times slower.

## Checks

- **WPT `html/canvas`, 4,208 pages:** 3,140 passing on all three builds. One page differs in each pair, `createImageBitmap-drawImage.html`, which ended in `ERROR` (unhandled rejection) on `putpremultiply` only. It and its neighbours `createImageBitmap-premultiplyAlpha.html` and `createImageBitmap-transfer.html` do that on the unpatched build too: the baseline run had the same error on the other two, and all three errored 10 times out of 10 on both builds when run together.
- **Pictures:** the screenshots of all 423 failing reference tests are the same on the three builds, except `2d.text.measure.fillTextCluster-baseline.tentative.w.html`, where the baseline run differed. Run alone three times on each build it gives one picture, the patched one.
- **Edges:** `servo/bench/canvas-image-data-edges.html` writes and reads rectangles of every small width, off each edge, larger than the canvas, with dirty rectangles (negative, empty and oversize), each alpha pattern, under a clip and transform, after a resize to zero, on an element and an `OffscreenCanvas`. The 48 hashes it prints are the same on the three builds. Run it with `--enable-experimental-web-platform-features`.
