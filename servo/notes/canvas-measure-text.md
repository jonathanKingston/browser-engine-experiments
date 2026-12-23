# Measuring canvas text

Three faults in `canvas_state.rs`, each fixed by one entry. All three are also in the pinned Servo source without our patches.

| Entry | Fault | Effect |
|---|---|---|
| `textmetricsorder` | `measure_text` passed the ink box where `TextMetrics::new` expects the font box, and the other way round | The four `fontBoundingBox*` and `actualBoundingBox*` heights of all text were swapped |
| `textrunbounds` | `text_with_size` dropped the result of `union` | A `repeat-x` or `repeat-y` pattern was clipped to the first run of the text |
| `measuredirection` | `measure_text` ignored `direction` | With `rtl`, `start` and `end` measured the wrong side |

## What the checks found

**The lost union never reached `measureText()`.** That function combines the runs in its own code, which keeps the result. The bounds from `text_with_size` go to `fillText()` and `strokeText()`, which use only their size, and only for a pattern that repeats on one axis. On the base build, `nЖpД` filled with a `repeat-x` pattern painted 12% of the expected ink.

**The signs of the offsets were right.** Glyph bounds have y pointing up, and the vertical offset does too, so `max_y - anchor_y` and `anchor_y - min_y` are the ascent and descent. The horizontal offset was right for `left`, `right`, `center` and left-to-right text. It was wrong only for `start` and `end` with `rtl`, where drawing resolved the direction and measuring did not. Now both use `find_anchor_point_for_line_of_text`.

## Compared with Chromium

Chromium 159 and Servo measured nine strings in six fonts and sizes, with every baseline, both directions and four alignments.

* With Ahem, all values that Chromium reports agree for text in the font itself.
* With 40-pixel CanvasTest, Inter and DejaVu Sans on the alphabetic baseline, heights agree within 1 pixel. Chromium rounds both boxes to whole pixels at this size, and Servo does not.
* With 1000-pixel DejaVu Sans, Chromium’s ink box is up to 14 pixels off the outline in the font file. Servo’s is within 0.1 pixels vertically.
* Servo rounds each advance to a whole pixel, so the horizontal values differ by up to 2 pixels. At 1.5 pixels a letter is 2 wide instead of 1.5.

## Tests

[`canvas-measure.html`](../bench/canvas-measure.html) checks itself. It compares each measured ink box with the pixels that `fillText()` paints, for nine strings in every alignment, baseline and direction, on a page and in a worker. It needs `--enable-experimental-web-platform-features` for the worker half.

| Build | Failed of 4,432 checks |
|---|---:|
| Chromium 159 | 0 |
| `svgimagesize` | 1,936 |
| `textmetricsorder` | 434 |
| `textrunbounds` | 432 |
| `measuredirection` | 0 |

WPT covers the first and third entries. Each saved pair runs 4,209 pages: all of `html/canvas`, and one `css-fonts` page that measures text.

| Entry | Pages | Assertions, without the random pages below |
|---|---:|---:|
| `textmetricsorder` | +12 | +12 |
| `textrunbounds` | 0 | 0 |
| `measuredirection` | +3 | +3 |

* `textmetricsorder` fixes `2d.text.measure.actualBoundingBox`, `fontBoundingBox`, `fontBoundingBox-reduced-ascent` and `fontBoundingBox-zero-descent`, each on a page, an `OffscreenCanvas` and a worker.
* `measuredirection` fixes `2d.text.drawing.style.measure.direction` in the same three places.
* No page fills text with a pattern that repeats on one axis, so only `canvas-measure.html` checks `textrunbounds`.

No page lost its pass. All other changes are in `createImageBitmap` pages that drop all or most of their assertions at random.

These are `colorSpaceConversion`, `drawImage`, `flipY`, `premultiplyAlpha`, `resolves-in-task`, `serializable` and `transfer`, and none of them uses canvas text. The six other than `resolves-in-task` were run 18 more times on the first and last builds. They dropped assertions in 27 of 108 runs before and 32 of 108 after. `premultiplyAlpha` did so in 3 of 18 before and 10 of 18 after, so it ran 20 more times on each: 5 before and 3 after.

`canvas-emoji.html`, in the pending bitmap emoji entries, reads only `actualBoundingBoxLeft` and `actualBoundingBoxRight`, which were not swapped. It gives the same report before and after these entries.

## Still wrong

* **Shape text and clusters.** Every `2d.text.shape.actualBoundingBox*` and `2d.text.measure.getActualBoundingBox*` page fails because `shapeText()` and `getActualBoundingBox()` do not exist.
* **Combining marks.** The ink box leaves out the offset that shaping gives a mark. `2d.text.measure.actualBoundingBox.combining-mark-offset.html` now measures 20 instead of 90 for a raised mark.
* **Em square.** `emHeightAscent` and `emHeightDescent` return the font’s ascent and descent. The `top`, `middle` and `bottom` baselines use them too, when drawing as well as measuring. HTML and Chromium use the em square, which moves 40-pixel Inter by about 7 pixels at `top`.
* **Patterns that repeat on one axis.** `draw_shape` clips them to the size of the shape but starts at the origin of the canvas. A 50-pixel square at x = 100 with a `repeat-x` pattern paints nothing, and so does text there. This affects rectangles and paths too, so `textrunbounds` helps only text near the origin.
* **Inherited direction.** `direction = "inherit"` still counts as `ltr`. The pending `canvaslang` resolves it.

## Overlap

These entries and `canvasjoinedemoji`, `canvasfontpalette`, `drawfocusifneeded`, `placeholderframe` and `canvaslang` give the same `canvas_state.rs` in either order. They were not built together. `canvaslang` adds a parameter to `find_anchor_point_for_line_of_text`, so whichever lands second must pass `inherited` to the new call in `measure_text`.
