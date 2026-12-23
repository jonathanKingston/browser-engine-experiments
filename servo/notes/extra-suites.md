# WebGL, WebGPU and real pages

A first measurement of three suites outside the shared WPT list, and which of them are worth running again. It is a report. It adds no Servo patches, and its results are not part of the WPT score, the priority counts or the dashboard.

Measured on 2026-12-23.

| Suite | Recommendation | Time per browser | What it finds that the WPT list does not |
| --- | --- | --- | --- |
| WebGL, outside `deqp` | Run regularly, with each full run | 14–17 minutes | WebGL 1 and 2 behavior. The scored list has no page under `/webgl/`. |
| WebGL, `deqp` | Rarely, and on its own | About 2 hours in each Servo build | Low-level GLES 3 conformance, but timeouts dominate and the control is too weak here to trust. |
| WebGPU sample | Now and then, and after a WebGPU change | 9–13 minutes | WebGPU behavior and crashes. The scored list has no page under `/webgpu/`. |
| Real pages | Not as a separate run of live pages. Add the layout check to the recorded sample. | About 3 minutes for 10 pages in three browsers | Layout differences and script errors on whole pages. |

## Setup

* Servo at `875075355c`, unpatched and with the series through `querytransition`. Both used the usual quick release build, headless, on Ubuntu 24.04 x86-64 with 4 cores and 15 GB of memory. Chromium 159.0.8154.112 ran the same pages.
* No graphics card. In WebGL both engines drew with Mesa’s llvmpipe, Chromium through ANGLE. In WebGPU Servo used Mesa’s lavapipe. Chromium only offered its own SwiftShader, so that comparison also compares two drivers.
* We use none of Servo’s own expectations for these suites. They switch off all of `deqp` and most of `conformance2/textures`.
* A page passes when it finishes with `OK` and every assertion passes, as in the main score. The tables count pages that passed every run. Khronos pages can pass without testing anything when an extension is missing.

## WebGL

The Khronos suite as Servo carries it (`tests/wpt/webgl/tests`, Khronos commit `eeeb0204fc`): 2,923 pages, of which 2,099 are outside `deqp`. We ran every page once, then ran the 544 that failed in any browser twice more.

| Folder | Pages | Chromium | Unpatched | Patched |
| --- | ---: | ---: | ---: | ---: |
| `conformance/canvas` | 18 | 18 | 17 | 17 |
| `conformance/context` | 21 | 21 | 19 | 19 |
| `conformance/extensions` | 52 | 50 | 44 | 44 |
| `conformance/glsl` | 305 | 305 | 299 | 299 |
| `conformance/offscreencanvas` | 12 | 10 | 7 | 7 |
| `conformance/programs` | 12 | 12 | 10 | 10 |
| `conformance/reading` | 3 | 2 | 2 | 2 |
| `conformance/renderbuffers` | 7 | 7 | 5 | 5 |
| `conformance/rendering` | 44 | 43 | 41 | 41 |
| `conformance/textures` | 162 | 160 | 144 | 145 |
| `conformance/uniforms` | 29 | 27 | 28 | 28 |
| `conformance2/attribs` | 8 | 8 | 7 | 7 |
| `conformance2/context` | 9 | 9 | 6 | 6 |
| `conformance2/extensions` | 30 | 26 | 24 | 24 |
| `conformance2/glsl3` | 58 | 56 | 52 | 52 |
| `conformance2/misc` | 8 | 7 | 6 | 6 |
| `conformance2/offscreencanvas` | 8 | 6 | 6 | 6 |
| `conformance2/programs` | 4 | 4 | 2 | 2 |
| `conformance2/query` | 3 | 2 | 2 | 2 |
| `conformance2/reading` | 5 | 4 | 4 | 4 |
| `conformance2/renderbuffers` | 10 | 10 | 6 | 6 |
| `conformance2/rendering` | 50 | 49 | 33 | 33 |
| `conformance2/state` | 4 | 4 | 3 | 3 |
| `conformance2/textures` | 924 | 923 | 497 | 497 |
| `conformance2/transform_feedback` | 9 | 9 | 3 | 3 |
| `conformance2/uniforms` | 8 | 7 | 6 | 6 |
| `conformance2/vertex_arrays` | 2 | 2 | 1 | 1 |
| `conformance2/wasm` | 18 | 18 | 16 | 16 |
| 12 other folders | 276 | 276 | 276 | 276 |
| **All outside `deqp`** | **2,099** | **2,075** | **1,566** | **1,567** |

* **The series changes no WebGL drawing.** It loses no page. It gains `texture-srgb-upload.html`, which skips itself because neither build can play its video here. Unpatched Servo hangs on it.
* **518 pages fail every time in both builds and pass every time in Chromium.** 389 of them stop at one gap. `texSubImage3D` and `copyTexSubImage3D` are commented out in Servo’s `WebGL2RenderingContext.webidl`, and `texImage3D` takes only arrays, not images, canvases or videos. Some of those pages will fail on something else once that is filled.
* In both builds `unwritten-output-defaults-to-zero.html` crashes in some runs. `out-of-bounds-uniform-array-access.html` also varies in unpatched Servo.
* One page that crashes Chromium’s GPU process makes it refuse WebGL to later pages. `servo_extra.py` passes the two switches that stop this. Without them the control lost dozens of pages.

### `deqp`

`deqp` is a separate 824-page block of low-level GLES 3 conformance. We ran all 824 once in each browser, then ran the 16 pages whose result differed between the two Servo builds three more times each.

| Folder | Pages | Chromium | Unpatched | Patched |
| --- | ---: | ---: | ---: | ---: |
| `deqp/data` | 64 | 48 | 54 | 59 |
| `deqp/functional` | 759 | 426 | 154 | 153 |
| `deqp/framework` | 1 | 1 | 1 | 1 |
| **All `deqp`** | **824** | **475** | **209** | **213** |

First-run pass counts. The rest is mostly pages that never finish: in `deqp` Chromium timed out on 228 and crashed on 119, and each Servo build timed out on about 220 and crashed on 25.

* **Chromium passes only 475 of the 824, 58%.** Software rendering on four cores is too slow for much of `deqp`, so most of the gap is the time limit, not an engine fault. With the control that weak, a Servo failure here rarely points to a Servo bug.
* **The series neither gains nor loses a page.** Sixteen pages give a different verdict between the two builds, but every one is a page flapping between `OK` and `TIMEOUT` across the four runs; none is a real change, and `--changed` counts all sixteen as mixed.
* **It is slow.** `deqp` took about two hours of compute in each Servo build, and as long again in Chromium, against the 14 to 17 minutes for the other 2,099 pages.

So `deqp` earns a place only as an occasional run of its own, reported separately and never folded into the WebGL number above. Repeat any difference before trusting it.

## WebGPU

The WebGPU suite as Servo carries it (`gpuweb/cts` commit `3b327ebc44`) is one page with 3,184 variants, 16 of them examples. The sample takes up to 40 from each group, chosen by a hash of the address, and ran twice in each browser. It needs `dom_webgpu_enabled`.

| Group | In the suite | Sampled | Chromium | Unpatched | Patched |
| --- | ---: | ---: | ---: | ---: | ---: |
| `api,operation` | 261 | 40 | 36 | 35 | 35 |
| `api,validation` | 708 | 40 | 38 | 31 | 32 |
| `compat,api` | 32 | 32 | 32 | 29 | 29 |
| `idl,constants` | 8 | 8 | 8 | 8 | 7 |
| `idl,constructable` | 3 | 3 | 3 | 3 | 3 |
| `idl,javascript` | 16 | 16 | 16 | 16 | 15 |
| `shader,execution` | 1,079 | 40 | 36 | 30 | 30 |
| `shader,validation` | 998 | 40 | 40 | 31 | 32 |
| `util,texture` | 10 | 10 | 9 | 8 | 8 |
| `web_platform,canvas` | 26 | 26 | 25 | 1 | 1 |
| `web_platform,copyToTexture` | 17 | 17 | 12 | 2 | 2 |
| `web_platform,external_texture` | 7 | 7 | 6 | 7 | 3 |
| `web_platform,worker` | 3 | 3 | 3 | 3 | 2 |
| **All** | **3,168** | **282** | **264** | **204** | **199** |

* **62 variants always fail in Servo and always pass in Chromium.** In 14 the first error is that `OffscreenCanvas` does not accept `"webgpu"`. Others report texture formats that cannot be copied or used for a canvas, and shaders the compiler rejects.
* **The series gains one variant and loses four.** Three of the losses skipped themselves before the series added `VideoFrame`. They now show that `importExternalTexture()` does not accept one. The fourth, `cameraCapture`, now times out. We have not found why.
* **Servo sometimes crashes on a page that passes in the other run.** In an earlier sample both builds panicked with “GPUDevice should still be in devices hashmap” in `globalscope.rs`. The affected page changes from run to run, so a small change in the total means little.
* **Servo ran out of memory once in each run of the sample, in both builds,** at 11 to 13 GB. The likely cause is a page that copies canvases into textures, but we did not confirm which.

## Real pages

`scripts/servo_site_compare.py` loads each page once per browser and compares it with Chromium: whether it loads, scrolls and takes typing in a visible field, script errors Chromium does not have, and the position and size of matching elements. It signs in nowhere and submits nothing. We tried 10 pages on hosts this machine may reach.

| Page | Boxes that match, unpatched | Boxes that match, patched | Page height, patched / Chromium |
| --- | ---: | ---: | ---: |
| `www.w3.org/TR/css-flexbox-1/` | 89% | 92% | 1.00 |
| `drafts.csswg.org/css-grid-2/` | 88% | 89% | 1.00 |
| `w3c.github.io/webcodecs/` | 63% | 63% | 1.00 |
| `github.com/servo/servo` | 23% | 27% | 1.02 |
| `github.com`, Servo’s `README.md` | 14% | 15% | 1.03 |
| `pypi.org/project/requests/` | 39% | 42% | 0.86 |
| `wpt.fyi`, css-flexbox results | 97% | 98% | 1.00 |
| `www.w3.org` | 50% | 51% | 1.00 |
| `lists.w3.org`, www-style | 100% | 100% | 1.00 |
| `test.csswg.org` | – | – | – |

* Both Servo builds loaded all 10 pages without a crash. Scrolling and typing worked wherever Chromium’s did. The one extra script error, on css-grid-2, is in both builds.
* Chromium got an error on `test.csswg.org`, so there is nothing to compare. We did not look into it.
* Some hosts were blocked. GitHub’s style sheets were among them, so its two rows compare unstyled pages.
* This is one load of each page. A low match does not by itself mean a visible fault: one early difference moves everything after it. No screenshot differed in more than 6% of its pixels.

`scripts/servo_sites.py` already loads 100 popular home pages from recordings, and counts a site when Servo shows at least half of Chrome’s text. That covers loading and crashes, and a recording gives every browser the same bytes. The layout, error and typing checks here would add what it cannot see, and should read the same recordings. We therefore did not ask for wider network access. `servo/bench/site-compare/sites.txt` lists 68 further pages, most of them not home pages, in case they are worth recording.

## Commands

`DIR` is a `replay_servo.py` output directory, and `python` is `DIR/servo/.venv/bin/python`. Reports hold every assertion and can pass 500 MB for `deqp`, so keep them in `.runs/`.

```sh
python scripts/servo_extra.py webgl --out DIR --wpt WPT --stage base --urls LIST --report base.json
python scripts/servo_extra.py webgl --out DIR --wpt WPT --chrome CHROME --chromedriver DRIVER --urls LIST --report chrome.json
VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json python scripts/servo_extra.py webgpu --out DIR --wpt WPT \
    --stage querytransition --sample 40 --processes 2 --report patched.json
python3 scripts/servo_extra_results.py webgl --table chromium base querytransition
python3 scripts/servo_extra_results.py webgl --changed base querytransition
python3 scripts/servo_site_compare.py --list LIST --servo base=BINARY --servo querytransition=BINARY \
    --chrome CHROME --chromedriver DRIVER --certificate CA --out .runs/sites --summary .runs/sites.json
```

Without `--urls` or `--shard`, `servo_extra.py` runs the whole suite. The WebGL runs used four processes. Every run is saved per page in [`webgl.tsv.gz`](../results/extra/webgl.tsv.gz) and [`webgpu.tsv.gz`](../results/extra/webgpu.tsv.gz). Compare a report with its list: wptrunner once gave up with “Max restarts exceeded” and left 129 pages unrun, which we ran separately.
