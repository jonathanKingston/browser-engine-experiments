# Why the Acid2 and Acid3 pictures fail

`acid/acid2/reftest.html` and `acid/acid3/test.html` compare a finished page with a reference picture. Both fail in every saved full run through stage 1605. Acid2 passes in the runs at stages 1756 and 2008. Each had one cause, and neither comes from the patch series: Servo never matches `:visited`, and WebRender's smooth sampling of a repeated 2×2 image is off by one colour level on some pixels. Both are in the unpatched pin and in upstream Servo's own [expected results](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/tests/wpt/meta/acid/acid3/test.html.ini). Stage 1741, `unscaledimages`, removes the Acid2 difference. [The fix](#the-fix) below says what it does and what is still unchecked. `visitedlinks` makes Acid3 pass. [Visited links](visited-links.md) says how. The sections below describe the builds before it. Stage 1775, `borderpixelcentres`, removes a fault of [border corners](#border-corners) that the first one brought out.

## What was measured

Stage 1210, `svgimagesize`, and `base` were built on Servo `875075355c` and run with [the WPT runner](../../scripts/servo_wpt.py) on Linux x86_64 (Ubuntu 24.04). Its `--raw-log` option keeps the screenshots, and [`servo_pictures.py`](../../scripts/servo_pictures.py) writes each test picture, its reference and their difference, and counts the pixels that differ. A screenshot has 480,000 pixels.

| Page | Build | Pixels that differ | Largest difference in a channel | Where (x, y) |
|---|---|---:|---:|---|
| Acid2 | `base` | 1,490 | 2 of 255 | 108–215, 144–167 |
| Acid2 | `svgimagesize` | 996 or 1,490 | 2 of 255 | 108–215, 144–167 |
| Acid3 | `base` | 25,481 | 255 | 17–604, 20–407 |
| Acid3 | `svgimagesize` | 767 | 255 | 17–86, 20–51 |

`svgimagesize` produced the same Acid3 screenshots in six runs. Acid2 gave 996 pixels in six of eight runs and 1,490 in two. The series removed everything else that was wrong with the Acid3 picture on `base`: the score of 88, a stray “FAIL”, four of the six coloured blocks and two lines of text one pixel too high.

## Acid3: `:visited` never matches

The 767 pixels are the words “YOU SHOULD NOT SEE THIS AT ALL” in red at the top left. [Test 48](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/acid/acid3/test.html#L1883-L1896) adds a link with that text and loads its address in an iframe. The page's style sheet has `#linktest:link { color: red; }` and `#linktest:visited { color: white; }`, so a browser that knows the address was visited paints the words white on white.

Servo [answers no to `:visited`](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/components/script/layout_dom/servo_dangerous_style_element.rs#L796-L798) for every element and [turns visited styles off](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/components/layout/layout_impl.rs#L970) in Stylo. Its comment points at [servo/servo#8718](https://github.com/servo/servo/issues/8718). A script cannot see a visited style, so the numbered tests only check that the link exists and all 100 pass.

A copy of the page with `#linktest:link { color: white; }` matches the reference in every pixel. With only DejaVu or only Liberation fonts installed the count changes to 300 or 267, all still inside the link's box, and the rest of the picture still matches the reference. So fonts, anti-aliasing and layout play no part.

This is a missing feature and no tolerance would cover it. Firefox 162 fails the same page for the same words in the [reference run](https://wpt.fyi/results/acid/acid3/test.html?run_id=4837850072481792): 1,025 pixels with a largest difference of 255, inside 16–93, 20–53. Mozilla [expects the failure](https://github.com/mozilla-firefox/firefox/blob/main/testing/web-platform/meta/acid/acid3/test.html.ini), and Chromium's [expectations](https://github.com/chromium/chromium/blob/main/third_party/blink/web_tests/TestExpectations) list the page as `Failure Timeout` although Chrome 159 passed it in the reference run.

A fix is not small. It needs:

- A record of visited addresses, which Servo does not keep. It has to include a navigation in an iframe, as in this test. What it records and who may read it is a privacy decision. Chrome [partitions it](https://chromestatus.com/feature/5101991698628608) by top-level site and frame origin.
- A visited state on links. `:link` now matches every link. It must stop matching a visited one, and a link must be restyled when its address becomes visited after the link was styled. Here the link exists before the iframe loads.
- Stylo's visited styles turned on, so each link also gets the style it would have as a visited link.
- Painting that takes the colour properties `:visited` may change from that second style. Layout reads every colour from the primary style today.
- Script-visible values that stay unvisited: `getComputedStyle`, `matches` and `querySelector` must answer as if no link were visited.

## Acid2: smooth sampling of the eyes

Every differing pixel is in the eyes, only in the green channel, by one or two levels. Nothing outside the eyes differs.

The eyes are a red box covered by two copies of a 2×2 image with two yellow and two transparent pixels. The second copy is shifted by one pixel and both have `background-attachment: fixed`. Together they should cover the red completely. Both pictures get this slightly wrong, on different pixels. In the eye box the reference has 493 pixels with green 254 and 325 with green 253 in every run. The test page has 84 or 407 pixels with green 254, which gives the two totals in the table. The error cannot be seen.

Servo passes each layer to WebRender as a [repeating image](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/components/layout/display_list/mod.rs#L1987-L1996) with smooth sampling. WebRender 0.70.1 draws it with [`ps_quad_repeat.glsl`](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/res/ps_quad_repeat.glsl#L80-L109), which finds the place in the tile from `fract(local_uv)` and samples the texture bilinearly. A sample a rounding error to one side of a pixel centre then takes 1/256 from the neighbouring pixel. Here that neighbour is transparent, so the yellow loses one level of alpha and the red beneath shows through. Where both layers are affected the difference is two levels.

The evidence:

- With `image-rendering: pixelated` on the two layers of both pages, test and reference match in every pixel.
- [A reduced page](../bench/tile-sampling.html) has 512 pixels one level off on both `base` and `svgimagesize`, and none with `?pixelated`. The series did not cause this. The reduction is brittle: it needs the fixed attachment, a left border and margin on the box, and two earlier boxes whose side borders differ.
- The upstream nightly in the [reference run](https://wpt.fyi/results/acid/acid2/reftest.html?run_id=6250295030710272), Servo `4f6d8c08f` on Ubuntu 22.04, differs in 1,490 pixels by at most 2 in the same box.
- The count moves with things that should not matter to the eyes: the run, a screenshot from `--output` in place of WebDriver (775 pixels), and the installed fonts (377 with only Liberation). The cause of that variation was not found.

This is a precision limit in the renderer, of the kind upstream covers with a tolerance. Firefox uses the same renderer, and Mozilla [allows this test](https://github.com/mozilla-firefox/firefox/blob/main/testing/web-platform/meta/acid/acid2/reftest.html.ini) `maxDifference=0-1;totalPixels=0-825` with hardware WebRender. It needs no tolerance with WebRender's software backend, where [`needsTextureLinear`](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/swgl/src/swgl_ext.h#L553-L589) drops the linear filter for an image that is drawn at its own size close to pixel centres. Chromium expects the test to fail on two Windows configurations. Servo's pictures here exceed Mozilla's tolerance, with a largest difference of 2 and 996 pixels or more. The test file declares no tolerance, and this runner applies no expectation files, so the result stays `FAIL`.

### The fix

`unscaledimages` does in WebRender's frame building what its software backend does while drawing. [`prepare_image_quads`](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/src/prim_store/image.rs#L508) asks for the image with nearest sampling, as `image-rendering: pixelated` does, when every texel covers exactly one device pixel:

- the transform from the image to the device is only a scale and an offset,
- the first tile starts on a whole device pixel,
- a tile is as many device pixels wide and high as the image has texels, and
- a tile and its gap together are a whole number of device pixels.

Each check allows 1/1536 of a pixel, and the last divides that by the number of repetitions, so no sample is more than 1/512 of a texel from the middle of its texel. An 8-bit result cannot show that much. The picture is then what exact bilinear sampling would give, so this follows `image-rendering: auto` and is not listed as a [specification difference](specification-differences.md). An image that is scaled, turned or on a part of a pixel is sampled as before. So is a WebGL canvas, which WebRender reads from an external texture, and an image too large for one texture.

The option is `sample_unscaled_images_nearest` in `WebRenderOptions`, off by default. Servo sets it from the preference `gfx_unscaled_images_nearest_enabled`, which is on by default and read when the renderer starts, like the other `gfx` preferences beside it.

Four things follow from keeping these images in the textures that are sampled without interpolation:

- Those textures were made for the few small images that ask for `pixelated`. They are 512 pixels wide where the linear ones are 2,048, and WebRender starts to evict from a kind of texture when a third of one is in use. While the option is on they get the size of the linear ones, which is 16 MB for the first in place of 1 MB.
- WebRender [stops caching linear gradients](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/src/prepare.rs#L1100-L1102) once its shared linear textures hold 10 MB, and counted only those textures. While the option is on both kinds count, so that the switch comes about where it did. It can still move: an image 513 to 1,024 pixels wide shares a linear texture, but gets a texture of its own when sampled without interpolation.
- An image that one frame paints both scaled and unscaled is uploaded to both kinds of texture, and two shared textures in place of one can split a batch of draws. Neither was measured.
- Everything else that WebRender caches takes another place in the linear textures. [One page](#the-page-that-lost-its-pass) depends on that place, until the next entry.

A first version did neither of the first two. In a run of 5,625 pages four `gradient-powerless-hue` pages then failed that pass without the patch. They paint gradients and no image. Alone, each fails with and without the patch, and `gradient-powerless-hue-hsl.html` has 5,065 pixels one level off on both. That fits the switch: a cached gradient is copied from a texture as an image is, and one that is not cached is computed for each pixel, so these pages pass only once the process holds 10 MB. It was not traced further. With both changes, the sequence of 249 pages that reproduced the failure differs only in Acid2.

This is the first patch to WebRender. The replay takes the crate from [its repository](https://github.com/servo/webrender/tree/d399b904fdce7bab553fb6514204790155a7fb07) at the commit that was published as 0.70.1, and the patch points its sibling crates at the registry so that Servo and WebRender share their types.

### What the fix was checked with

All on Linux x86_64 with Mesa's software renderer, `opfssync` against `unscaledimages`:

- [The reduced page](../bench/tile-sampling.html) has no pixel off, where `opfssync` has 512. With the preference off its screenshot is the same as from `opfssync`.
- Acid2 passes with the WPT runner in six of six runs alone and in both long runs below. `opfssync` fails it in all four, by 996 or 1,490 pixels alone. The Acid3 picture still differs in 767 pixels and its numbered tests still score 100 of 100.
- [`unscaled-images.py`](../bench/unscaled-images.py) paints 31 cases with both builds. All 12 cases that are scaled, turned or spaced by part of a pixel are unchanged and still differ from their `pixelated` pictures. Of 19 cases at the image's own size, 18 are unchanged, among them an empty image, one of 1×1, gaps between tiles, a transform that only moves, and positions and sizes that layout rounds to whole pixels. All 31 match `opfssync` with the preference off, and 15 changes from script give the picture of a fresh load.
- The case that changed is a box of 3,000,000 pixels scrolled to its far corner. `opfssync` paints greys there, because the position in the tile no longer fits a 32-bit float. `unscaledimages` paints the black and white pixels of the image, as both do with `pixelated`.
- The saved comparison ran 5,626 pages with reference pictures, from `css/css-backgrounds`, `css/css-images`, `css/css-borders`, `css/css-masking`, `css/css-transforms`, `css/filter-effects`, `css/css-view-transitions`, `css/CSS2`, `html/canvas`, `html/rendering`, `html/semantics`, `svg` and `acid`. It was run twice on each build. Acid2 went from `FAIL` to `PASS` both times and `css/css-backgrounds/background-size-042.html` from `PASS` to `FAIL` both times. `border-image-repeat-space-9.html` and `gradient-button.html` each changed once between two runs of one build.

#### The page that lost its pass

`background-size-042.html` paints a gradient inside a box whose side borders are black and whose top and bottom borders are transparent. One failing run has 79 pixels that differ and the other 40, each by one level, 127 against 128. All are on the diagonals of the top left and bottom right border corners, where black covers half a pixel. None is in the gradient, and the page has no image.

WebRender [draws such a corner once](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/src/prim_store/borders.rs#L223) into a place in a linear texture and then copies it from there. Which of the two levels a half-covered pixel gets depends on that place. The patch does not touch this path. It moves images out of the linear textures, so the corners of this page land elsewhere.

- Screenshots of the page and of its reference taken alone are equal, and the same on both builds.
- The 156 and 159 pages that ran before it in the same process were run again in that order in one process. The page passes on both builds after either list.
- [A smaller page](../bench/border-corner.html) paints one such box after `?fill=N` other boxes. On `base`, 0 of the 40 diagonal pixels of its top left corner are the darker level after 2, 3, 4, 6, 7 or 8 other boxes, 1 after none, 1 or 5, and 26 after 21. Its top right corner has 40, or 37 after 5 or 6. `opfssync` and `unscaledimages` give the same counts as `base` for every N tried.

So the result of this page already depends on what the process painted before it, on the unpatched pin too. The next entry removes that. See [Border corners](#border-corners).

No Mac or GPU run was made. A GPU rounds a sample position differently from Mesa's software renderer, so the pixel counts above may not hold there. The change itself does not depend on the renderer: with nearest sampling the result no longer depends on how a position within 1/512 of a texel centre is rounded.

## Border corners

Stage 1775, `borderpixelcentres`, follows `unscaledimages`. It removes the fault that cost [`background-size-042.html`](#the-page-that-lost-its-pass) its pass. The fault is in the unpatched pin.

### Why a corner varies

WebRender draws each corner and edge of a border once, into a place in a cache texture, with [`cs_border_solid.glsl`](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/res/cs_border_solid.glsl#L133-L177) or [`cs_border_segment.glsl`](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/res/cs_border_segment.glsl#L344-L356). For each pixel the shader works out the distance to the line where the two sides of a corner meet, and to the curves of a rounded corner, and turns it into a share of the colour. It measures from `vPos`, a position that the renderer interpolates between the corners of the piece.

Where two borders of the same width meet, that line runs through the middle of every pixel on the corner's diagonal. Each of those is half covered, which is 127.5 of 255. The interpolated position is not exactly the middle of the pixel. The rounding error is too small to show anywhere else, but here its sign decides between 127 and 128, and it depends on where in the texture the piece is drawn. That place depends on what the cache holds, so on what the process painted in the frames before.

Measured with [`border-corner.py`](../bench/border-corner.py), which paints [a box](../bench/border-corner.html) with such corners after several numbers of other boxes:

- On `unscaledimages`, as on `base`, the top left corner has 0, 1 or 26 of its 40 diagonal pixels at the darker level, depending on the number of other boxes. The top right has 37 or 40.
- A trial kept such a corner where it is sampled without interpolation, as `unscaledimages` keeps an image, and changed nothing else. The box still depended on the other boxes, in 7 pixels where it had been 25. So the copy out of the cache is not what varies.
- With the position corrected, all four corners have all 40 at the darker level after every number of other boxes. Adding the trial to that changed no pixel in nine cases that were compared, so the entry does not include it.

### The border fix

Both shaders now measure from `floor(vPos) + 0.5`. A piece is drawn on whole pixels of the texture: [its rectangle starts at the origin of its task](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/src/border.rs#L925-L927), and [the task starts on a whole pixel](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/src/render_target.rs#L522). So in the piece's own coordinates the middle of every pixel is a whole number and a half, and the rounding error is far less than half a pixel. The shader then gets what exact interpolation would have given it.

This applies to every piece these two shaders draw: corners and edges, rounded or not, in each border style. It changes nothing about how a border should look, so it has no preference and is not listed as a [specification difference](specification-differences.md).

### What the border fix was checked with

All on Linux x86_64 with Mesa's software renderer, `unscaledimages` against `borderpixelcentres`:

- `border-corner.py` paints 22 cases with both builds, each after 0, 1, 2, 5, 13, 21 and 28 other boxes. 18 are shown at the size WebRender draws them: four colours, rounded and elliptical corners, widths of 1 to 88 pixels, a box that is all border, dashed, dotted, double, groove and outset, moved by whole and by half pixels, scaled by two, half transparent, scrolled, and no border. On `unscaledimages` 10 of the 18 depend on the number of other boxes, in up to 159 pixels. On `borderpixelcentres` none does.
- No pixel of any case differs between the builds by more than one level. Eight cases are the same on both.
- Twelve changes from script give the picture of a fresh load.
- The other four cases are stretched or turned when they are copied from the cache: scaled by 1.5, rotated, in perspective, and a border of 3,000 pixels, which WebRender draws smaller than it is shown. The rotated one still depends on the other boxes in 3 pixels and the one in perspective in 2, where they were 21 and 37. That was not traced. The copy is sampled smoothly there.
- The saved comparison ran the 5,626 pages of `unscaledimages`, twice. `background-size-042.html` passes both times, where `unscaledimages` fails it both times. Acid2 passes both times and the Acid3 screenshots are the same files as before.
- `border-image-repeat-space-9.html` also passes both times. It is not counted as a gain. It passed in one of the two runs of `unscaledimages` and in neither of `opfssync`. It paints an image border, which these shaders do not draw, and in two of the earlier runs the page and its reference had each other's screenshot. The saved comparison is against the run of `unscaledimages` in which it passed. No other page differs from that run.

### What is left for borders

- No Mac or GPU run was made. The corrected position does not depend on the renderer. Which level a half-covered pixel gets still rests on how the renderer rounds 127.5, which was not measured on a GPU.
- WebRender's own reference tests were not run. The replay does not build `wrench`.
- A copy that is stretched or turned still depends on its place in the cache, as above.
- `border-image-repeat-space-9.html` still changes from run to run of one build. Its cause was not traced.
- Gradients and the other things that WebRender draws into its cache were not looked at.

## Platforms

The saved full runs are from macOS on aarch64 and keep only the status. [The Linux reports](../results/linux/README.md) include neither page. Three focused pairs recorded on Linux include the Acid3 picture, `fontconfigaliases`, `alternatefamilies` and `objectimageurl`, and it fails before and after in each. The pairs of `unscaledimages` and `borderpixelcentres` are the only ones that include Acid2.

No Mac picture was compared. The Acid3 cause is in selector matching and applies on every platform, though the count depends on the font. For Acid2, surfman gives headless Servo Mesa's software renderer on Linux and the GPU on macOS, so the count there may differ, with or without the fix. To check on a Mac, with `out` and `wpt` as in the [replay instructions](../README.md#replay-a-patch) and the stage to check in place of `svgimagesize`:

```sh
printf '/acid/acid2/reftest.html\n/acid/acid3/test.html\n' > "$out/acid.txt"
"$out/servo/.venv/bin/python" scripts/servo_wpt.py --out "$out" --wpt "$wpt" \
  --stage svgimagesize --urls "$out/acid.txt" --report "$out/acid.json" \
  --raw-log "$out/acid.raw.log"
python3 scripts/servo_pictures.py "$out/acid.raw.log" --out "$out/acid-pictures"
```
