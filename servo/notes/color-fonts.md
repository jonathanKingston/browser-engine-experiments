# Color fonts and palettes

A layered color font describes each glyph as a stack of ordinary outlines, one color each. The `COLR` table lists the layers and `CPAL` holds the palettes. Before `colrlayers`, Servo painted only the plain outline of such a glyph on Linux, which is often empty. Version 1 of the table adds gradients, transforms and blend modes. Before `colrpaint`, those glyphs were plain outlines too.

| Entry | What it does |
|---|---|
| `colrlayers` | Paints `COLR` version 0 glyphs with the font's first palette |
| `fontpalette` | Adds `font-palette`, `@font-palette-values`, `CSSFontPaletteValuesRule` and repainting when a rule changes |
| `colrpaint` | Paints `COLR` version 1 glyphs as images |
| `fonttech` | Accepts `tech()` in `@font-face` and answers `@supports font-tech()` |
| `palettemix` | Parses, computes and paints `palette-mix()` |
| `palettemixanim` | Animates `font-palette` smoothly, through a `palette-mix()` |
| `canvasfontpalette` | Uses the palette in canvas text. See [below](#canvas-text) |
| `maccolorfonts` | Turns the first six on for macOS. See [below](#macos) |

## How it works

Layout pushes the layers of a version 0 glyph as text, one run for each change of color, so `colrlayers` and `fontpalette` do not change WebRender. Opacity, transforms, clips, shadows and vertical text work as they do for other text. The color is not part of a glyph cache key, because every palette uses the same outlines.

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

The last one is for hostile fonts. With 65,535 colors in the font and ten styles that each mix 64 palettes, a frame took 8 seconds without it and takes 0.9 with it.

Gecko keeps its own `FontPalette` type and discrete animation. The property code that Stylo generates for Gecko is identical before and after both patches. The patches were not compiled in Gecko.

## What is supported

| Kind of font | Page text on Linux and macOS | Canvas text |
|---|---|---|
| `COLR` version 0 | Yes, new | Yes, as before, and palettes with `canvasfontpalette` |
| `COLR` version 1 | Yes, new | Yes, as before, and palettes with `canvasfontpalette` |
| Bitmaps (`CBDT`, `sbix`) | Unchanged | Unchanged |

A glyph with both versions uses version 1. `text-stroke` and `background-clip: text` do not work for any text in this build.

`::selection` changes the background but not the color of text, color glyphs or not. That was so before.

macOS has this from `maccolorfonts` on, see [below](#macos). Windows is not tested. The new code is turned off there, because WebRender uses the system's text drawing, which should paint the layers itself. `font-palette` parses there but has no effect.

## macOS

WebRender drew a font with a `COLR` table as a color font of the system, and that ignored `font-palette`. `maccolorfonts` paints the layers as on Linux, and `tech()` accepts color fonts. The system still draws the fonts with bitmaps.

The patch ran on a Mac at stage 3,177, against the build without it. The run had 1,221 pages: all of `css-fonts`, `css-conditional` and the canvas text pages. 1,011 pass, up from 993:

- 19 pages are won: 17 for `font-palette` and `tech()`, and `palette-values-rule-add.html` and `palette-values-rule-delete.html`.
- `font-palette-23b.html` is lost. It passed only because palettes had no effect, and fails [on Linux too](#results).
- `font-face-src-tech.html` passes 4 more assertions. The 4 that are left fail on Linux too.

Apple Color Emoji paints the same pixels as before, on a page and on a canvas, at 24 and 80 pixels. The raw reports of this run are not in the repository. A comparison on Linux can't show the change.

## Version 1 glyphs

### Why they are images

| Option | Size | Cost and limits |
|---|---|---|
| Paint each glyph to an image and push that (chosen) | One new file in `fonts`, one in `layout`. No WebRender change | Painting once per glyph, size and color, then one textured rectangle per frame. Text under a rotation or a pinch zoom is resampled |
| Build glyphs from display list items | Needs clips in the shape of a glyph, sweep and two-circle gradients, and `src-in` and similar modes, none of which WebRender has | Sharp at every scale, but each glyph would need several offscreen surfaces per frame |
| Let WebRender's glyph rasterizer paint them | A patched WebRender crate, and a way to send it the palette | The palette would become part of the glyph cache key. Another crate to carry |

`components/fonts/color_glyph_painter.rs` paints with `vello_cpu`, the rasterizer that canvas already uses. It does not use `glifo`, which canvas uses on top of that, because `glifo` ignored palettes and panicked on a palette index out of range when this was written. `canvasfontpalette` and `canvaspalette` have since fixed those.

`components/layout/display_list/color_glyph_images.rs` keeps the images. An image is found by font, glyph, size, orientation, palette and, if the glyph uses it, text color. The font includes its variation settings. An image goes away once two display lists in a row do not use it.

The image has the resolution of the screen, including the scale of CSS transforms. Servo puts ordinary glyphs on whole device pixels on Linux, and WebRender does the same with images, so they need no versions for positions between pixels. Scales of transforms are rounded up to one of eight steps per doubling. That way an animated scale does not repaint every glyph in every frame.

### Limits

A display list can use up to 32 million pixels of images (128 MiB). All paint operations together can cover up to 268 million pixels, and one image can be 2,048 pixels wide and high. Beyond that, images get a lower resolution. A display list can also have about two million paint operations. Glyphs that do not fit use their version 0 layers or the plain outline. All 4,012 glyphs of Noto Color Emoji take about half of that.

A glyph can have 16,384 paints, 64 levels, 131,072 gradient stops and 524,288 path elements.

### Broken and hostile version 1 fonts

`servo/bench/color-glyph-fonts.py` builds a font with 40 of these glyphs. The sanitizer rejects it as a web font, so it was tested as an installed font:

| Problem | Result |
|---|---|
| Cycles, more than 64 levels, too many layers or stops | Plain outline. Chromium paints nothing |
| Palette index out of range | Skips that layer. Chromium paints it magenta |
| Transforms that are huge, singular or not finite, gradients between equal points, empty clips | Paints what is left of the glyph |
| Fill without a clip or a clip box | Paints nothing, as Chromium does |
| 3,000 nested blend modes, or 7,500 gradients in one place | Paints them, with a lower resolution where needed |

Time to load the page and paint it once, without and with `colrpaint`:

| Page | Before | After | Peak memory after |
|---|---|---|---|
| Every glyph at 80 pixels | 0.16 s | 0.45 s | 340 MB |
| Every glyph at 400 pixels | 0.15 s | 0.86 s | 319 MB |
| Every glyph in 100 sizes | 0.25 s | 0.83 s | 401 MB |
| Nested blend modes in 250 sizes | 0.20 s | 0.93 s | 386 MB |

An earlier build with the same limits also painted 100,000 spans that each have their own color. That took 8.3 seconds instead of 4.7, and 1,167 MB instead of 1,111.

Random changes to the test fonts gave about 590,000 glyphs. None made the painter panic with debug assertions on, and the slowest took 0.5 seconds.

### Compared with Chromium

The same script builds a font with 86 glyphs that cover every kind of paint and all 28 blend modes, and a variable font with 7. The 86 glyphs were painted at 24 and 80 pixels, at two device pixels per CSS pixel, with a translucent text color, a shadow, two other palettes, and sideways. In every case, 84 or more of them stay within 64 of 255 of Chromium at every pixel. The exceptions are one hard edge in a repeating sweep gradient (34 pixels, by up to 204), and two pixels of a shadow (66). The variable glyphs match at four weights, by at most 28.

These differences remain:

* A gradient to a transparent color. Servo interpolates premultiplied colors, as the specification says and canvas text does. Chromium does not, so its middle colors are up to 52 of 255 away.
* A radial gradient that starts with a negative radius. Chromium's colors are up to 22 of 255 away from the calculated ones.
* Text in a scaled or rotated element has slightly softer edges, because the image is resampled.
* Glyphs larger than 2,048 device pixels are blurry. So is text that is scaled by a pinch zoom, or by a transform outside of its frame.
* Upright vertical text can be too high. Without a `VORG` table, `harfrust` works out the position from the box around the outline, and Noto's outlines are empty. Builds without these patches shape it the same way. Vertical writing modes are off by default.

### Colors between gradient stops

The specification asks for gradients in linear light with premultiplied alpha. Chromium uses the encoded sRGB values without premultiplying ([Skia's source](https://github.com/google/skia/blob/main/src/ports/SkFontHost_FreeType_common.cpp)). By default, Servo premultiplies but also uses the encoded values, so that fonts look like they do in Chromium. `compat_color_glyph_srgb_gradients_enabled=false` makes gradients in page text follow the specification in both. Canvas text uses encoded values too, and the preference does not change it.

With the preference off, `vello_cpu` approximates the curve with straight pieces. In a gradient compared with calculated colors, almost all pixels are within 2 of 255, but one next to a stop with a dark channel is 21 away. The curves also cost more: the slowest hostile pages take 2.3 seconds instead of 1.1 and use up to 1,277 MB. 700,000 more glyphs from changed fonts did not make the painter panic.

This is from the [working draft](https://github.com/googlefonts/colr-gradients-spec/blob/main/OFF_AMD2_WD.md) of the text for the standard, under “Interpolation of Colors”. The published [`CPAL` chapter](https://learn.microsoft.com/en-us/typography/opentype/spec/cpal) says the same according to search results, but it could not be opened from the build environment.

### Shadows

WebRender multiplies images with the color of the shadow, which would tint an emoji instead of painting its shape. Text with a shadow and version 1 glyphs therefore gets a second, white image for the shadow, painted before the text.

### Speed

An ordinary page with 500 paragraphs takes the same time as before: 1.27, 1.32 and 1.24 seconds for 60 frames, against 1.22, 1.32 and 1.25.

A page with about 950 different emoji from Noto Color Emoji, for 60 frames including loading. Before, it painted nothing:

| Change in every frame | Before | After | System bitmap emoji |
|---|---|---|---|
| Repaint | 0.79 s | 1.01 s | |
| Scroll | 0.84 s | 0.95 s | 1.17 s |
| Text color | 0.86 s | 0.91 s | |
| Zoom with a transform | 0.86 s | 1.71 s | 3.44 s |
| Font size | 0.89 s | 6.90 s | 6.53 s |

A new font size in every frame has to paint every emoji again, as it does for bitmap emoji.

## `tech()` in `@font-face`

Stylo can parse `tech()`, but it was turned off for Servo, so a source with it was ignored even if the font would have worked. `fonttech` turns it on and answers for each technology:

| Technology | Linux, and macOS with `maccolorfonts` | Windows |
|---|---|---|
| `features-opentype` | Yes | Yes |
| `variations` | With `layout_css_font_variations_enabled` | The same |
| `color-COLRv0`, `color-COLRv1`, `palettes` | Yes | No, not tested |
| `features-aat`, `features-graphite`, `color-SVG`, `color-sbix`, `color-CBDT` | No | No |
| `incremental` | No | No |

The sanitizer removes the tables for the technologies in the fourth row from web fonts. A test font with `sbix` bitmaps painted its outlines, and a web copy of the `CBDT` version of Noto Color Emoji did not load. Those bitmaps only work in installed fonts, which `tech()` is not about.

`font-face-src-tech.html` expects a browser to accept `features-aat`, `color-sbix`, `color-CBDT` and `variations-avarv2`, so four of its 40 assertions still fail.

## Text color

A layer can use the text color instead of a palette entry. That works, including its alpha.

The alpha of the text color also applies to palette colors, so `color: transparent` hides the whole glyph. Chromium does this, and Servo already did it for bitmap emoji. [CSS Color](https://drafts.csswg.org/css-color-4/#the-color-property) says that `color` has no effect on palette colors. `compat_color_glyph_alpha_enabled` turns it off.

With a partly transparent text color, or a partly transparent shadow, the color of an overlap differs from Chromium, which blends the glyph as one image. `opacity` is not affected.

## Broken and hostile fonts

The font sanitizer rejects web fonts with a broken `COLR` or `CPAL` table, so they fall back to another font. Installed fonts skip that check. These version 0 fonts were tested as installed fonts:

| Problem | Result |
|---|---|
| Palette index or layer glyph out of range | Skips that layer |
| Layer range outside the table, no layers, cut-off table, missing or cut-off palette | Paints the plain outline |
| 65,535 layers in one glyph | Paints them, up to 65,536 layers on a page. Later glyphs are plain outlines |

A layer costs about 6 µs per frame. The limit keeps the worst page at about 0.4 seconds per frame.

Before `canvaspalette`, canvas text had an older bug: an installed font with a palette index out of range panicked in the `glifo` crate, and that canvas stayed blank. The unpatched build does the same. Canvas text also ignored `globalAlpha` for layered glyphs, which `canvasglyphalpha` fixes. See [the notes](canvas-color-glyphs.md).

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

### Version 1 and `tech()`

WPT hardly covers version 1. Each pair runs the same 3,476 pages: the 3,364 above, and the `@supports` and `@import` pages.

* `colrpaint` changes no page result.
* `fonttech` fixes `at-supports-font-tech-001.html` and 10 more assertions: eight in `font-face-src-tech.html`, and one each in `CSS-supports-L5.html` and `import-conditions.html`.
* `at-font-face-font-matching.html` changes on every run, as before.
* `font-feature-settings-descriptor-01.html` is intermittent, also without these entries. In the saved runs it passes only with `fonttech`, but that is chance: other runs of the same pages gave other results, and run alone it passed four times out of four on the first and last build.

The checks that matter for version 1 are outside of WPT. After 60 random sequences of 40 changes to text, size, color, palette and transform, 55 pages match a fresh one exactly. In the other five, some pixels are one color level away. A page with system bitmap emoji paints the same bytes as before. `servo_fuzz.py --relayout` gives the same results for 240 pages with and without the entries.

### Mixing and animation

The pairs for `palettemix` and `palettemixanim` start from `fonttech` and run 1,560 pages: all of `css-fonts`, `css-color`, `css-animations`, `css-transitions` and `web-animations`, and three pages of `css-values`.

| Page | Assertions passing before | With `palettemix` | With `palettemixanim` |
|---|---|---|---|
| `font-palette-mix.html` | Fails | Passes | Passes |
| `parsing/palette-mix-valid.html` | 0 of 69 | 69 | 69 |
| `parsing/palette-mix-computed.html` | 0 of 71 | 69 | 69 |
| `parsing/palette-mix-invalid.html` | 16 of 16 | 16 | 16 |
| `animations/font-palette-interpolation.html` | 78 of 114 | 70 | 112 |
| `random-computed.tentative.html` | 162 of 177 | 166 | 166 |
| `sibling-index-keyframe-palette-mix-dynamic.html` | 0 of 2 | 2 | 2 |

`palettemix` alone loses eight interpolation assertions. They passed only because the expected mix did not parse. `palettemixanim` brings them back. Apart from these, only `at-font-face-font-matching.html` lost assertions, and it changes on every run. In an earlier round it was loaded alone 12 times with and without the patches, and gave the same result each time.

These assertions still fail:

| Page | Why |
|---|---|
| `palette-mix-computed.html`, 2 | They want `palette-mix(in srgb, dark)` and `light 30%, light` kept as mixes. The specification simplifies a mix that is equivalent to one palette |
| `font-palette-interpolation.html`, 2, and `sign-in-keyframes-with-relative-units.html`, 2 | They want the default `in oklab` written out. The parsing pages want it left out |
| `font-palette-animation-not-specified-endpoints.html`, 1 of 2 | It wants a missing `to` keyframe to mean `normal`, even though the element has its own palette |
| `random-computed.tentative.html`, 11 | Other properties |

Twenty painted mixes were compared with Chromium. With a version 0 font, three points in each match exactly. With gradients in a version 1 font, every pixel is within 20 of 255. The exception in both is the equal colors with `longer hue` described above. Eleven interpolated values, including progress below 0 and above 1, paint the same as the mix written out, in both kinds of font, to within one color level.

An animated frame rebuilds the display list without layout. On a page of 2,500 animated texts:

| Animation | Version 0 font | Version 1 font |
|---|---|---|
| None | 0.8 ms | 0.8 ms |
| `color` | 93 ms | 70 ms |
| `font-palette` | 94 ms | 72 ms |
| `color`, with 1,000 font sizes | 98 ms | 91 ms |
| `font-palette`, with 1,000 font sizes | 112 ms | 112 ms |

These are CPU times per frame. Version 1 glyphs need new images in every frame of a palette animation, one for each size. With 1,000 sizes that lowers the rate from 26 to 16 frames per second. Images of past frames are dropped, as described above.

Memory did not grow over six seconds of animation. Without `font-palette`, the times are the same as before both patches, within noise. Stylo's `FontPalette` grows from 8 to 16 bytes and its `Font` style struct from 144 to 152.

In 160 random sequences of 40 changes to rules, styles and paused animations, 40 for each build and each kind of font, every page matched a fresh one. An earlier build of `palettemix` failed one sequence: an element kept an old computed style. The cause is not known, but the build before these patches loses the same update, also for `font-kerning` and `font-style`, so palettes do not cause it. It is intermittent and not fixed here.

## Canvas text

`canvasfontpalette` draws canvas text with the `font-palette` of the `<canvas>` element, for both versions of `COLR`. It needs `canvasglyphalpha`, and `fonttech`, which brings in `fontpalette` and `colrpaint`.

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

This is what Chromium 159 does. [HTML](https://html.spec.whatwg.org/multipage/canvas.html#text-preparation-algorithm) lists the CSS properties that canvas text sets, and gives all others their initial values. `font-palette` is not on the list, so the specified palette is the font's default. [CSS Fonts](https://drafts.csswg.org/css-fonts-4/#font-palette-prop) says that the `font` shorthand neither sets nor resets `font-palette`. `compat_canvas_font_palette_enabled` turns the difference off, and then every canvas paints as it did before the patch.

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

The WPT pair runs 4,874 pages: all of `html/canvas` and `css-fonts`, and pages for color fonts, emoji and text. No page result changes in the saved pair, and none was expected to, because WPT has no page for palettes in canvas text. The list ran twice without the patch and four times with it. The saved pair is the last run of each. These pages moved between runs:

| Page | Without | With | Why |
|---|---|---|---|
| `font-feature-settings-descriptor-01.html` | Passed 2 of 2 | Passed 1 of 4 | A race in Servo, explained below |
| `createImageBitmap-drawImage.html` | Reported its assertions in 2 of 2 | In 0 of 4 | Noise. In 12 more runs of each build, it reported them in 6 without the patch and 9 with it |
| Three more `createImageBitmap` pages | Each stopped early once | Never | The same |
| `at-font-face-font-matching.html` | Varies | Varies | Changes on every run, as before |

`font-feature-settings-descriptor-01.html` has two `@font-face` rules with the same URL, and only one sets `font-feature-settings`. Servo keeps one font for both, and the rule that is used first decides its features. The rules are added one at a time once the file has loaded, so a layout in between creates the font from the wrong one. The key of that cache and that loop are the same in unpatched Servo. The page also failed with the same pixels in a build without this entry and `colrpaint`. A page that uses the rules in the other order fails every time, with or without the patch. It is not fixed here.

macOS and Windows are not tested. Nothing in this entry is turned off there.
