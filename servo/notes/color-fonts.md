# Color fonts and palettes

A layered color font describes each glyph as a stack of ordinary outlines, one color each. The `COLR` table lists the layers and `CPAL` holds the palettes. Before `colrlayers`, Servo painted only the plain outline of such a glyph on Linux, which is often empty.

| Entry | What it does |
|---|---|
| `colrlayers` | Paints `COLR` version 0 glyphs with the font's first palette |
| `fontpalette` | Adds `font-palette`, `@font-palette-values`, `CSSFontPaletteValuesRule` and repainting when a rule changes |
| `canvasfontpalette` | Uses the palette in canvas text. See [below](#canvas-text) |

## How it works

Layout pushes the layers as text, one run for each change of color, so neither entry changes WebRender. Opacity, transforms, clips, shadows and vertical text work as they do for other text. The color is not part of a glyph cache key, because every palette uses the same outlines.

A palette lookup needs the font family, not only the font. Servo shares one font between `@font-face` rules with the same URL, and each can have its own `@font-palette-values` rule. Layered fonts with different `unicode-range` descriptors therefore no longer share a font. Other fonts still do, because splitting them broke Arabic joining in `css/css-text/text-encoding/shaping-join-002.html`.

Palettes only affect painting. A changed rule rebuilds the display list without layout.

## What is supported

| Kind of font | Page text on Linux | Canvas text |
|---|---|---|
| `COLR` version 0 | Yes, new | Yes, as before, and palettes with `canvasfontpalette` |
| `COLR` version 1 | No. It paints the plain outline, as before | Yes, as before, and palettes with `canvasfontpalette` |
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

Before `canvaspalette`, canvas text had an older bug: an installed font with a palette index out of range panicked in the `glifo` crate, and that canvas stayed blank. The unpatched build does the same. Canvas text also ignored `globalAlpha` for layered glyphs, which `canvasglyphalpha` fixes. See [the notes](canvas-color-glyphs.md).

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

## Canvas text

`canvasfontpalette` draws canvas text with the `font-palette` of the `<canvas>` element, for both versions of `COLR`. It needs `fontpalette` and `canvasglyphalpha`.

| Case | Palette |
|---|---|
| `font-palette` on the canvas, or inherited | That one |
| `display: none` on a canvas in the document | The canvas's |
| `font-palette` changes after `ctx.font` is set | The old one, until `ctx.font` is set again. The same string will do |
| A `@font-palette-values` rule changes | The new colors, from the next `fillText()` or `strokeText()` |
| `ctx.restore()` | The one saved with the font |
| The canvas is not in the document | The font's default |
| `OffscreenCanvas`, also from `transferControlToOffscreen()` | The font's default |
| A palette name in the `ctx.font` string | The string is invalid, so it is ignored |

This is what Chromium 159 does. [HTML Canvas 2D Context](https://www.w3.org/TR/2015/REC-2dcontext-20151119/) gives canvas text the initial value of `font-palette`, which is the font's default palette. That is a 2015 copy. The current HTML standard could not be opened from the machine that did this work, so check it before proposing the patch upstream. [CSS Fonts](https://drafts.csswg.org/css-fonts-4/#font-palette-prop) says that the `font` shorthand neither sets nor resets `font-palette`. `compat_canvas_font_palette_enabled` turns the difference off, and then every canvas paints as it did before the patch.

### How it works

`ctx.font` already resolved the style of the canvas element, so the canvas state has the palette. Drawing looks up its colors with the code for page text and sends them with the text to `glifo`, which takes an optional list of colors. The alternative was to give `glifo` a copy of the font with a rewritten `CPAL` table. That keeps a copy of the whole font in the canvas thread for each palette.

`glifo` can cache painted `COLR` glyphs. It does not cache those with a list of colors, because the list is not in its key. Servo does not turn that cache on.

### Speed

400 calls to `fillText()`, each with one layered glyph, in ms:

| Entries in the palette | Before | Default palette | `light` |
|---:|---:|---:|---:|
| 3 | 19–20 | 17–19 | 17 |
| 6,000 | 19–20 | 17–19 | 17 |
| 20,000 | 19–20 | 17–19 | 17–19 |

Ordinary text takes 2–3 ms with or without the patch. The document keeps the last eight palettes, until a rule or web font changes. Without that, 20,000 entries took 73–75 ms.

In multiprocess mode, which is off by default, every call sends a copy of the palette to another process. The same test then takes 21 ms with the default palette, 99 ms with a palette of 6,000 entries and 324 ms with 20,000. The cost is per call, however long the text is. Text in the default palette sends no colors.

### Checks

[canvas-font-palette.html](../bench/canvas-font-palette.html) has 76 checks. All pass in Chromium and in the patched build.

117 more canvases were compared with Chromium. They cover the table above, strokes, shadows, alpha, `currentColor` layers with gradient and pattern fills, resizing, and drawing before the font loads. 94 match exactly. The rest differ for reasons other than the palette:

* A `fillStyle` or `globalAlpha` with alpha, and `maxWidth`: [older gaps](canvas-color-glyphs.md).
* A gradient between colors with alpha differs by up to 34 levels of 255. The build without the patch does this too, if the font's default palette has alpha.
* Chromium ignores `ctx.font` when it gets the string that it already has. After `ctx.restore()`, or once the canvas leaves the document, it therefore keeps the old palette until another string is set. That looks like a side effect of a cache, so it is not copied.

A canvas without a palette paints the same pixels as before. In 1,800 random changes to rules, elements and fonts, each canvas matched a new one in the same state.

The saved pair runs 4,874 pages: all of `html/canvas` and `css-fonts`, and pages for color fonts, emoji and text. No page result changes, and none was expected to, because WPT has no page for palettes in canvas text. The assertions in `at-font-face-font-matching.html` moved as they do on every run. An earlier run of the build without the patch differed from this pair on two more pages, and both were noise:

| Page | Earlier run | Saved pair | Eight more runs of each build |
|---|---|---|---|
| `font-feature-settings-descriptor-01.html` | Failed | Passes in both | Always passes |
| `createImageBitmap-resolves-in-task.any.html` | Stopped after 34 assertions | Stops before reporting any, in both | 34 assertions in 15 runs. None in one, without the patch |

macOS and Windows are not tested. Nothing in this entry is turned off there.

## Not done

* `palette-mix()` and smooth interpolation of `font-palette`. Stylo does not parse the function.
* `COLR` version 1 in page text. It needs gradients, transforms and blend modes.
