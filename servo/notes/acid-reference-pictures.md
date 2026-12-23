# Why the Acid2 and Acid3 pictures fail

`acid/acid2/reftest.html` and `acid/acid3/test.html` compare a finished page with a reference picture. Both fail in every saved full run. Each has one cause, and neither comes from the patch series: Servo never matches `:visited`, and WebRender's smooth sampling of a repeated 2×2 image is off by one colour level on some pixels. Both are in the unpatched pin and in upstream Servo's own [expected results](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/tests/wpt/meta/acid/acid3/test.html.ini).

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

Servo passes each layer to WebRender as a [repeating image](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/components/layout/display_list/mod.rs#L1987-L1996) with smooth sampling. WebRender 0.70.1 computes the place in the tile as `fract(local_uv) * uv_size + v_uv_bounds.xy` in `res/brush_image.glsl` and samples the texture bilinearly. A sample a rounding error to one side of a pixel centre then takes 1/256 from the neighbouring pixel. Here that neighbour is transparent, so the yellow loses one level of alpha and the red beneath shows through. Where both layers are affected the difference is two levels.

The evidence:

- With `image-rendering: pixelated` on the two layers of both pages, test and reference match in every pixel.
- [A reduced page](../bench/tile-sampling.html) has 512 pixels one level off on both `base` and `svgimagesize`, and none with `?pixelated`. The series did not cause this. The reduction is brittle: it needs the fixed attachment, a left border and margin on the box, and two earlier boxes whose side borders differ.
- The upstream nightly in the [reference run](https://wpt.fyi/results/acid/acid2/reftest.html?run_id=6250295030710272), Servo `4f6d8c08f` on Ubuntu 22.04, differs in 1,490 pixels by at most 2 in the same box.
- The count moves with things that should not matter to the eyes: the run, a screenshot from `--output` in place of WebDriver (775 pixels), and the installed fonts (377 with only Liberation). The cause of that variation was not found.

This is a precision limit in the renderer, of the kind upstream covers with a tolerance. Firefox uses the same renderer, and Mozilla [allows this test](https://github.com/mozilla-firefox/firefox/blob/main/testing/web-platform/meta/acid/acid2/reftest.html.ini) `maxDifference=0-1;totalPixels=0-825` with hardware WebRender. Chromium expects the test to fail on two Windows configurations. Servo's pictures here exceed Mozilla's tolerance, with a largest difference of 2 and 996 pixels or more. The test file declares no tolerance, and this runner applies no expectation files, so the result stays `FAIL`.

A fix belongs in WebRender, which the series does not patch. When a tile is painted at its own size on whole device pixels, the repeat shader could sample at exact pixel centres, or without interpolation. Servo cannot choose that itself with `image-rendering`, because layout does not know the final transform or zoom, and an image that is scaled must stay smooth. Any change needs checking on a GPU as well as on the software renderer used here.

## Platforms

The saved full runs are from macOS on aarch64 and keep only the status. [The Linux reports](../results/linux/README.md) include neither page. Three focused pairs recorded on Linux include the Acid3 picture, `fontconfigaliases`, `alternatefamilies` and `objectimageurl`, and it fails before and after in each. No Linux pair includes Acid2.

No Mac picture was compared. The Acid3 cause is in selector matching and applies on every platform, though the count depends on the font. For Acid2, surfman gives headless Servo Mesa's software renderer on Linux and the GPU on macOS, so the count there may differ. To check on a Mac, with `out` and `wpt` as in the [replay instructions](../README.md#replay-a-patch):

```sh
printf '/acid/acid2/reftest.html\n/acid/acid3/test.html\n' > "$out/acid.txt"
"$out/servo/.venv/bin/python" scripts/servo_wpt.py --out "$out" --wpt "$wpt" \
  --stage svgimagesize --urls "$out/acid.txt" --report "$out/acid.json" \
  --raw-log "$out/acid.raw.log"
python3 scripts/servo_pictures.py "$out/acid.raw.log" --out "$out/acid-pictures"
```
