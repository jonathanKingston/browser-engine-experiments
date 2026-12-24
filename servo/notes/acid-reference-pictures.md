# Why the Acid2 and Acid3 pictures fail

`acid/acid2/reftest.html` and `acid/acid3/test.html` compare a finished page with a reference picture. Both fail in every saved full run. Each has one cause, and neither comes from the patch series: Servo never matches `:visited`, and WebRender's smooth sampling of a repeated 2×2 image is off by one colour level on some pixels. Both are in the unpatched pin and in upstream Servo's own [expected results](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/tests/wpt/meta/acid/acid3/test.html.ini). The pending entry [`unscaledimages`](../pending/unscaledimages) removes the Acid2 difference on Linux. [The fix](#the-fix) below says what it does and what is still unchecked.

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
- Everything else that WebRender caches takes another place in the linear textures. [One page](#the-page-that-lost-its-pass) depends on that place.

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

WebRender [draws such a corner once](https://github.com/servo/webrender/blob/d399b904fdce7bab553fb6514204790155a7fb07/webrender/src/prim_store/borders.rs#L223) into a linear texture and then copies it from there with smooth sampling, so the corner has the fault of the eyes of Acid2: a rounding error in the sample position moves a pixel on the diagonal by one level, and the error depends on where in the texture the corner is. The patch does not touch this path. It moves images out of the linear textures, so the corners of this page land elsewhere.

- Screenshots of the page and of its reference taken alone are equal, and the same on both builds.
- The 156 and 159 pages that ran before it in the same process were run again in that order in one process. The page passes on both builds after either list.
- [A smaller page](../bench/border-corner.html) paints one such box after `?fill=N` other boxes. On `base`, 0 of the 40 diagonal pixels of its top left corner are the darker level after 2, 3, 4, 6, 7 or 8 other boxes, 1 after none, 1 or 5, and 26 after 21. Its top right corner has 40, or 37 after 5 or 6. `opfssync` and `unscaledimages` give the same counts as `base` for every N tried.

So the result of this page already depends on what the process painted before it, on the unpatched pin too. A fix would treat a cached corner that is drawn at its own size as this patch treats an image. That is a second change, and it is not in this entry.

No Mac or GPU run was made. A GPU rounds a sample position differently from Mesa's software renderer, so the pixel counts above may not hold there. The change itself does not depend on the renderer: with nearest sampling the result no longer depends on how a position within 1/512 of a texel centre is rounded.

## Platforms

The saved full runs are from macOS on aarch64 and keep only the status. [The Linux reports](../results/linux/README.md) include neither page. Three focused pairs recorded on Linux include the Acid3 picture, `fontconfigaliases`, `alternatefamilies` and `objectimageurl`, and it fails before and after in each. The pair of `unscaledimages` is the only one that includes Acid2.

No Mac picture was compared. The Acid3 cause is in selector matching and applies on every platform, though the count depends on the font. For Acid2, surfman gives headless Servo Mesa's software renderer on Linux and the GPU on macOS, so the count there may differ, with or without the fix. To check on a Mac, with `out` and `wpt` as in the [replay instructions](../README.md#replay-a-patch) and the stage to check in place of `svgimagesize`:

```sh
printf '/acid/acid2/reftest.html\n/acid/acid3/test.html\n' > "$out/acid.txt"
"$out/servo/.venv/bin/python" scripts/servo_wpt.py --out "$out" --wpt "$wpt" \
  --stage svgimagesize --urls "$out/acid.txt" --report "$out/acid.json" \
  --raw-log "$out/acid.raw.log"
python3 scripts/servo_pictures.py "$out/acid.raw.log" --out "$out/acid-pictures"
```
