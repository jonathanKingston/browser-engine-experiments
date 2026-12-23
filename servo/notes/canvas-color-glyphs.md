# Layered color glyphs in canvas text

Vello's `glifo` crate draws canvas text. A `COLR` font describes a glyph as a stack of shapes, each with a color from the font's `CPAL` palettes. Three bugs affected these glyphs, all present in Servo without our patches.

| Entry | What it fixes |
|---|---|
| `canvaspalette` | A color index past the end of the palette crashed the canvas thread. A font whose first palette does not start at color record 0 got the wrong colors |
| `canvasglyphalpha` | `globalAlpha` did not apply to palette colors |

Neither was fixed upstream on 21 December 2026, in [vello `b14c41d4`](https://github.com/linebender/vello/tree/b14c41d4efb5aa1127c8509366185559cbd08720).

## The crash

One canvas thread serves every page. After it panicked:

| What a page does | Result |
|---|---|
| Reads any existing canvas with `getImageData()`, `toBlob()` or `toDataURL()` | The script thread panics too, and the page stops |
| Makes a new 2D canvas, on the same page, in a worker or on another site | `getContext()` returns null |
| Only draws | Nothing appears |

Version 0 layers, version 1 solid colors and gradient stops all did this. Each needed an installed font. The font sanitizer checks the index in all three, and rejected every such web font that was tried. A variable font cannot change an index.

An index past the end now gives black, as `glifo` already did for a font without a palette. An index past the first palette but inside the next one gives black too, where it used to take the other palette's color. Chromium paints magenta. The page text in `colrlayers` skips the layer instead.

The patch does not make the canvas thread recover from other panics.

## The wrong palette

The sanitizer accepts a first palette that starts anywhere in the list of color records, so any web font could show this one. Both table versions now match Chromium.

## Alpha

Each layered glyph is drawn opaquely in its own layer, which then fades. Two neighboring glyphs that overlap still show through each other, as ordinary letters do. Text without layered glyphs, and all text with an alpha of 1, takes the same path as before.

108 small canvases were compared with Chromium, in a page and in a worker. They cover fills, strokes, shadows, 15 composite operations, gradients, patterns, transforms, clips, `maxWidth`, and huge, tiny and empty text. With every layer using a palette color, 86 match within 3 of 255 levels. Four blurred or slanted cases differ by at most 6 levels. The others are older gaps that both builds have:

* Canvas text draws no bitmap emoji at all. [Later entries](canvas-emoji.md) draw them and fade them the same way.
* `letterSpacing` has no effect.
* `maxWidth` uses a smaller font, where Chromium squeezes the text.
* A pattern that does not repeat is limited to the canvas origin.
* Composite operations apply to the whole text, where Chromium applies them to each glyph.
* Text one pixel high is antialiased differently.
* The alpha in `fillStyle` does not fade palette colors. Chromium fades them. No specification covers it.

One difference is deliberate. A layer that uses the text color fades once here. Chromium fades it twice.

## Speed

Median time to draw 3,600 glyphs of 14 pixels on a canvas of 1000 × 1000 pixels and read a pixel back, from two runs of each build:

| Text | Before | After |
|---|---:|---:|
| Ordinary font, alpha 0.5 | 15–17 ms | 15–17 ms |
| Ordinary glyphs in a layered font, alpha 0.5 | 6 ms | 6–7 ms |
| Layered glyphs, alpha 1 | 192–193 ms | 188–199 ms |
| Layered glyphs, alpha 0.5 | 183–201 ms | 274–280 ms |
| One layered glyph in ten, alpha 0.5 | 27–30 ms | 37–38 ms |

On a canvas of 4000 × 4000 pixels, 1,200 faded layered glyphs went from 86 to 156 ms.

## Test pages

Each pair runs 4,306 pages: all of `html/canvas`, and pages for color fonts, emoji and canvas text. No page result changes in either pair. Three `createImageBitmap` pages under `html/canvas/element/manual/imagebitmap` sometimes stop before reporting their assertions, so the saved pairs show some appearing and disappearing. The unpatched build does this too, in repeated runs.

The runs had no WebTransport server, because the machine has no IPv6.

WPT has no page that catches these bugs. `colr-glyph-composition.html` passes, but with these entries alone its emoji is blank in both the page and its reference. The [entries for bitmap emoji](canvas-emoji.md) make it paint one.
