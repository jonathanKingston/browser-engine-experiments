# Color fonts and palettes

A layered color font describes each glyph as a stack of ordinary outlines, one color each. The `COLR` table lists the layers and `CPAL` holds the palettes. Before `colrlayers`, Servo painted only the plain outline of such a glyph on Linux, which is often empty.

| Entry | What it does |
|---|---|
| `colrlayers` | Paints `COLR` version 0 glyphs with the font's first palette |
| `fontpalette` | Adds `font-palette`, `@font-palette-values`, `CSSFontPaletteValuesRule` and repainting when a rule changes |

## How it works

Layout pushes the layers as text, one run for each change of color, so neither entry changes WebRender. Opacity, transforms, clips, shadows and vertical text work as they do for other text. The color is not part of a glyph cache key, because every palette uses the same outlines.

A palette lookup needs the font family, not only the font. Servo shares one font between `@font-face` rules with the same URL, and each can have its own `@font-palette-values` rule. Layered fonts with different `unicode-range` descriptors therefore no longer share a font. Other fonts still do, because splitting them broke Arabic joining in `css/css-text/text-encoding/shaping-join-002.html`.

Palettes only affect painting. A changed rule rebuilds the display list without layout.

## What is supported

| Kind of font | Page text on Linux | Canvas text |
|---|---|---|
| `COLR` version 0 | Yes, new | Yes, as before, but always with the first palette |
| `COLR` version 1 | No. It paints the plain outline, as before | Yes, as before |
| Bitmaps (`CBDT`, `sbix`) | Unchanged | Unchanged |

macOS and Windows are not tested. The new code is turned off there, because WebRender uses the system's text drawing, which should paint the layers itself. `font-palette` parses there but has no effect.

## Text color

A layer can use the text color instead of a palette entry. That works, including its alpha.

The alpha of the text color also applies to palette colors, so `color: transparent` hides the whole glyph. Chromium does this, and Servo already did it for bitmap emoji. [CSS Color](https://drafts.csswg.org/css-color-4/#the-color-property) says that `color` has no effect on palette colors. `compat_color_glyph_alpha_enabled` turns it off.

With a partly transparent text color, or a partly transparent shadow, the color of an overlap differs from Chromium, which blends the glyph as one image. `opacity` is not affected.

## Broken and hostile fonts

The font sanitizer rejects web fonts with a broken `COLR` or `CPAL` table, so they fall back to another font. Installed fonts skip that check. These were tested as installed fonts:

| Problem | Result |
|---|---|
| Palette index or layer glyph out of range | Skips that layer |
| Layer range outside the table, no layers, cut-off table, missing or cut-off palette | Paints the plain outline |
| 65,535 layers in one glyph | Paints them, up to 65,536 layers on a page. Later glyphs are plain outlines |

A layer costs about 6 µs per frame. The limit keeps the worst page at about 0.4 seconds per frame.

Canvas text still has an older bug: an installed font with a palette index out of range panics in the `glifo` crate, and that canvas stays blank. The unpatched build does the same. Canvas text also ignores `globalAlpha` for layered glyphs. Neither is fixed here.

## Results

The two pairs run 3,364 pages: all of `css-fonts` and `css-text`, and pages for emoji, canvas text, text shadows and text colors.

`colrlayers` changes no page result. The palette tests now paint real glyphs, but always in the default palette, so the 31 pages that expect a match still pass and the 16 that expect a mismatch still fail.

`fontpalette` fixes 20 pages: those 16 and the four `palette-values-rule-*` pages that timed out. 171 more assertions pass. Two of the 31 matches were only passing because the palette was ignored, and now fail:

| Page | Why it fails |
|---|---|
| `font-palette-mix.html` | Needs `palette-mix()` |
| `font-palette-23b.html` | Uses a font-relative length to calculate a color's index. Stylo accepts only an index that it can work out while parsing |

The assertions in `variations/at-font-face-font-matching.html` change on every run, also without these patches. The base build passed between 97 and 100 of 107.

Four `canvas.2d.offscreen.worker.*` pages under `html/canvas/offscreen/manual/text` still time out, as before. They hand an offscreen canvas to a worker and do not use these features.

In 60 random sequences of 40 changes to rules, stylesheets and properties, each page painted the same pixels as a fresh page with the same final state. Eleven palette cases also match Chromium pixel for pixel.

Painting a page of 7,500 text fragments 200 times took a median of 14.0 seconds of CPU time before, 14.1 with `colrlayers` and 14.1 with `fontpalette`. Single runs varied between 13.5 and 15.6 seconds.

## Not done

* `palette-mix()` and smooth interpolation of `font-palette`. Stylo does not parse the function.
* `COLR` version 1 in page text. It needs gradients, transforms and blend modes.
* Palettes in canvas text.
