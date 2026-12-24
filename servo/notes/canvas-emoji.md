# Emoji in canvas text

The usual Linux emoji font, Noto Color Emoji, holds each emoji as a PNG image of 136 × 128 pixels. Canvas text skipped them all, because Servo builds Vello without its `png` feature. This was so in Servo without our patches.

| Entry | What it changes |
|---|---|
| `canvasemoji` | Draws the images, and fades them with `globalAlpha` |
| `canvasemojicache` | Decodes each image once instead of for every emoji drawn |
| `canvasemojiscale` | Averages the pixels of an image that is drawn small |
| `canvasemojibounds` | Scales the ink bounds in `measureText()` to the font size |
| `canvasjoinedemoji` | Draws a joined emoji, such as a family, as one image |

They land in this order, after `canvasglyphalpha`. The first one adds nothing but the feature and the test for which glyphs to fade. The others fix what it exposes.

## Where an image can come from

Only an installed font can supply one. The sanitizer removes the `CBDT` and `sbix` tables from web fonts. Ten test fonts, five for each table, all loaded and drew the outline that they hold as well. Chromium draws the images of such web fonts.

If the sanitizer ever keeps these tables, the images need a size limit first. `Pixmap::from_png` allocates memory for the size in the image’s header before it reads the data. An installed font that claims 65,535 × 65,535 pixels asks for 17 GB, and drawing it made the system kill Servo. Chromium skips that glyph.

`glifo` draws PNG images only. Of the fonts on the test machine, only WenQuanYi Zen Hei has another format, black and white bitmaps in `EBDT`. It has outlines too, which canvas text uses as before. macOS and Windows emoji fonts were not tested.

## Speed

Median time to draw 3,600 glyphs of 14 pixels on a canvas of 1000 × 1000 pixels and read a pixel back, in milliseconds. Servo is built with `opt-level=1` here.

| Text | Before | `canvasemoji` alone | All five | Chromium |
|---|---:|---:|---:|---:|
| Letters | 8–9 | 10 | 9 | 2 |
| Letters, alpha 0.5 | 8–9 | 9 | 9 | 2 |
| One emoji repeated | blank | 514 | 14 | 3 |
| One emoji repeated, alpha 0.5 | blank | 556 | 39–43 | 4 |
| 60 different emoji | blank | 584 | 15 | 5 |
| One emoji for nine letters | blank | 61 | 10 | 2 |

`glifo` has a glyph atlas, but Vello CPU leaves it off by default, and it looks there only after decoding the image. It would also change how letters are drawn. So `canvasemojicache` keeps the decoded images instead, up to 16 MB for each thread that draws canvas text. An image over 8 MB is not kept. Before, every emoji waiting to be painted held its own copy of 70 KB.

The binary changes by less than 30 KB either way. Servo already contained the PNG decoder.

## Compared with Chromium

54 small canvases were compared in both browsers, and looked at. Differences are in 255 levels.

* **Size.** Emoji of 40 and 60 pixels differ by at most 16 levels. At 16 and 24 pixels, a few pixels on hard edges differ by up to 48. Without `canvasemojiscale` that was up to 168, and small emoji looked jagged beside Servo’s page text. Now the two look alike. Sizes from 0.01 to 100,000 pixels are safe.
* **Drawing.** Fills, strokes, gradients, patterns, shadows, clips, 14 composite operations and skewed text match closely. `strokeText()` draws the image, as in Chromium. Rotated text and text squeezed on one axis differ more at the edges.
* **Sequences.** Families, skin tones, flags, keycaps and emoji with a variation selector match.
* **Workers.** `OffscreenCanvas` and workers give the same results.

These older gaps now show on emoji too:

* Two emoji drawn with `source-in` over a background of alpha 0.8 get an alpha of 0.8 here, as the operation defines. Chromium gives 0.64, though it gives 0.8 for a single emoji.
* `maxWidth` uses a smaller font, where Chromium squeezes the text.
* The alpha in `fillStyle` does not fade emoji. Chromium fades them.
* Italic text does not slant emoji, because Servo has no synthetic italics.

`canvasjoinedemoji` acts only after a character from a color font, so other text keeps its pixels. The zero width joiner still splits Arabic and Indic words in canvas text, which page text avoids.

`measureText()` returned the ink height as `fontBoundingBoxAscent` and `fontBoundingBoxDescent`, and the font’s height as `actualBoundingBoxAscent` and `actualBoundingBoxDescent`, for all text. These entries left that alone. Stage 1519 `textmetricsorder` puts them the right way round.

## Tests

[`canvas-emoji.html`](../bench/canvas-emoji.html) checks itself. It passes all 96 checks in Chromium and with these entries, and fails 30 without them. It needs an installed emoji font.

200 canvases without emoji, eight strings (some Arabic, Devanagari and Japanese) in five sizes and five drawing modes, have the same pixels before and after.

The saved WPT pair runs 4,856 pages: all of `html/canvas` and `css-fonts`, and the emoji pages. It shows no change that comes from these entries, and little was expected, because WPT has almost no page for emoji in canvas text. Five pages differ. Each was run six more times on both builds:

* `font-feature-settings-descriptor-01.html` is counted as one more passing page. It passed all twelve times, so its failure in the first run was chance.
* `at-font-face-font-matching.html` passes 93 to 100 of its 107 assertions, a different number each run, on both builds.
* Three `createImageBitmap` pages lose some or all of their assertions at random, on both builds: `colorSpaceConversion`, `premultiplyAlpha` and `resolves-in-task`. These are 39 of the 43 lost assertions.

[`colr-glyph-composition.html`](https://wpt.live/html/canvas/element/manual/compositing/colr-glyph-composition.html) passes before and after. It painted nothing before, and now paints an emoji. It draws a single emoji, so it can’t tell whether each glyph or the whole text is composited.
