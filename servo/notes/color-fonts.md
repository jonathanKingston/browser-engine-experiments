# Color fonts and palettes

A layered color font describes each glyph as a stack of ordinary outlines, one color each. The `COLR` table lists the layers and `CPAL` holds the palettes. Before `colrlayers`, Servo painted only the plain outline of such a glyph on Linux, which is often empty.

| Entry | What it does |
|---|---|
| `colrlayers` | Paints `COLR` version 0 glyphs with the font's first palette |
| `fontpalette` | Adds `font-palette`, `@font-palette-values`, `CSSFontPaletteValuesRule` and repainting when a rule changes |
| `palettemix` | Parses, computes and paints `palette-mix()` |
| `palettemixanim` | Animates `font-palette` smoothly, through a `palette-mix()` |

## How it works

Layout pushes the layers as text, one run for each change of color, so neither entry changes WebRender. Opacity, transforms, clips, shadows and vertical text work as they do for other text. The color is not part of a glyph cache key, because every palette uses the same outlines.

A palette lookup needs the font family, not only the font. Servo shares one font between `@font-face` rules with the same URL, and each can have its own `@font-palette-values` rule. Layered fonts with different `unicode-range` descriptors therefore no longer share a font. Other fonts still do, because splitting them broke Arabic joining in `css/css-text/text-encoding/shaping-join-002.html`.

Palettes only affect painting. A changed rule rebuilds the display list without layout.

## Mixing palettes

`palette-mix()` shares its grammar and arithmetic with `color-mix()`. Each palette entry is mixed on its own. `normal`, a name without a rule and a rule for another font all stand for the font's first palette.

The computed value fills in omitted percentages. A mix of equal palettes becomes that palette, as the specification asks, unless that changes the colors. Two cases do: a total under 100% makes them transparent, and `longer hue` goes all the way around, even between equal colors. Chromium simplifies the second case too, so `palette-mix(in lch longer hue, --a, --a)` paints differently there.

Interpolation mixes in `oklab`. A transition that turns around starts from a mix, so nesting that mix would make the value grow each time. Instead, its palettes are added to the new mix and equal ones are counted once. The colors are the same as with nesting, except that a `none` component in an override color can count differently.

Progress outside 0 to 1 gives the nearer end, because a mix has no such percentages. Palettes cannot be added, so `composite: add` replaces.

Limits:

| Limit | Beyond it |
|---|---|
| 32 nested functions | The value is invalid |
| 64 palettes in one value, nested ones included | The value is invalid. An interpolation switches halfway, and a transition does not start |
| 4,194,304 mixed colors in one display list, enough for 64 palettes of the largest possible size | Text that does not fit uses the first palette |

The last one is for hostile fonts. With 65,535 colors in the font and ten styles that each mix 64 palettes, a frame took 8 seconds without it and takes 0.8 with it.

Gecko keeps its own `FontPalette` type and discrete animation. The property code that Stylo generates for Gecko is identical before and after both patches. The patches were not compiled in Gecko.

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

The first two pairs, for `colrlayers` and `fontpalette`, run 3,364 pages: all of `css-fonts` and `css-text`, and pages for emoji, canvas text, text shadows and text colors.

`colrlayers` changes no page result. The palette tests now paint real glyphs, but always in the default palette, so the 31 pages that expect a match still pass and the 16 that expect a mismatch still fail.

`fontpalette` fixes 20 pages: those 16 and the four `palette-values-rule-*` pages that timed out. 171 more assertions pass. Two of the 31 matches were only passing because the palette was ignored, and now fail:

| Page | Why it fails |
|---|---|
| `font-palette-mix.html` | Needs `palette-mix()`. `palettemix` fixes it |
| `font-palette-23b.html` | Uses a font-relative length to calculate a color's index. Stylo accepts only an index that it can work out while parsing |

The assertions in `variations/at-font-face-font-matching.html` change on every run, also without these patches. The base build passed between 97 and 100 of 107.

Four `canvas.2d.offscreen.worker.*` pages under `html/canvas/offscreen/manual/text` still time out, as before. They hand an offscreen canvas to a worker and do not use these features.

In 60 random sequences of 40 changes to rules, stylesheets and properties, each page painted the same pixels as a fresh page with the same final state. Eleven palette cases also match Chromium pixel for pixel.

Painting a page of 7,500 text fragments 200 times took a median of 14.0 seconds of CPU time before, 14.1 with `colrlayers` and 14.1 with `fontpalette`. Single runs varied between 13.5 and 15.6 seconds.

### Mixing and animation

The pairs for `palettemix` and `palettemixanim` run 1,560 pages: all of `css-fonts`, `css-color`, `css-animations`, `css-transitions` and `web-animations`, and three pages of `css-values`.

| Page | Assertions passing before | With `palettemix` | With `palettemixanim` |
|---|---|---|---|
| `font-palette-mix.html` | Fails | Passes | Passes |
| `parsing/palette-mix-valid.html` | 0 of 69 | 69 | 69 |
| `parsing/palette-mix-computed.html` | 0 of 71 | 69 | 69 |
| `parsing/palette-mix-invalid.html` | 16 of 16 | 16 | 16 |
| `animations/font-palette-interpolation.html` | 78 of 114 | 70 | 112 |
| `random-computed.tentative.html` | 162 of 177 | 166 | 166 |
| `sibling-index-keyframe-palette-mix-dynamic.html` | 0 of 2 | 2 | 2 |

`palettemix` alone loses eight interpolation assertions. They passed only because the expected mix did not parse. `palettemixanim` brings them back. Apart from these, only `at-font-face-font-matching.html` lost assertions, and it changes on every run. Loaded alone, 12 times with and without the patches, it gave the same result each time.

These assertions still fail:

| Page | Why |
|---|---|
| `palette-mix-computed.html`, 2 | They want `palette-mix(in srgb, dark)` and `light 30%, light` kept as mixes. The specification simplifies a mix that is equivalent to one palette |
| `font-palette-interpolation.html`, 2, and `sign-in-keyframes-with-relative-units.html`, 2 | They want the default `in oklab` written out. The parsing pages want it left out |
| `font-palette-animation-not-specified-endpoints.html`, 1 of 2 | It wants a missing `to` keyframe to mean `normal`, even though the element has its own palette |
| `random-computed.tentative.html`, 11 | Other properties |

Twenty painted mixes were compared with Chromium at three points each. All match except the equal colors with `longer hue` described above. Eleven interpolated values, including progress below 0 and above 1, paint the same pixels as the mix written out.

An animated frame rebuilds the display list without layout. On a page of 2,500 animated texts:

| Animation | CPU time per frame |
|---|---|
| None | 0.8 ms |
| `color` | 79 ms |
| `font-palette` | 71 ms |
| `font-palette`, with 1,000 font sizes | 96 ms |
| `color`, with 1,000 font sizes | 89 ms |

Memory did not grow over six seconds of animation. Without `font-palette`, the times are the same as before both patches, within noise. Stylo's `FontPalette` grows from 8 to 16 bytes and its `Font` style struct from 144 to 152.

In 150 random sequences of 40 changes to rules, styles and paused animations, 75 with each build, every page matched a fresh one. An earlier build of `palettemix` failed one sequence: an element kept an old computed style. The cause is not known, but the build before these patches loses the same update, also for `font-kerning` and `font-style`, so palettes do not cause it. It is intermittent and not fixed here.

## Not done

* `COLR` version 1 in page text. It needs gradients, transforms and blend modes.
* Palettes in canvas text.
