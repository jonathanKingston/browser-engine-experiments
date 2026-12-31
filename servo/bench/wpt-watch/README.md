# Three upstream WPT pages on a pinned Servo build

This opt-in check leaves the normal WPT checkout, inventory, expectations and
support scores alone. [cases.json](cases.json) identifies the exact upstream
commits, Git blobs and SHA-256 digests. The runner copies the serving files
and writes a three-page manifest in a new directory. It uses WPT's own
testharness, testdriver and Servo product.

## Results

| Upstream page and author | Stage 3211 | Stage 3213 |
| --- | ---: | ---: |
| [WebGL 2 half-float upload after getExtension](https://github.com/web-platform-tests/wpt/commit/8e98dd38bf7b3eae89f412659e33e1df361820d1) · Maxim Gorin | 3/3 | 3/3 |
| [Select picker and :open after hiding](https://github.com/web-platform-tests/wpt/commit/5967c3ce7f835c31e52b70f2e44d758095873353) · Ankur Sethi | 0/4 | 0/4 |
| [Fullscreen options getter](https://github.com/web-platform-tests/wpt/commit/9aa0ce30538b3ceae3d8a9e85ed319fcfc159f7b) · Andres Regalado Rosas | 2/2 | 2/2 |

Counts are passing subtests per run. All three pages completed with harness
status `OK`. Two runs on 3213 and one on 3211 agreed. Replaying with
[run.py](run.py) once on each stage matched the subtest names, outcomes
and failure messages.

The WebGL page checks rendering to a 2D texture and sampling 2D and 3D
textures with `RGBA16F` and `HALF_FLOAT`. The WebGL and picker pages add seven
subtests to this comparison. The fullscreen page adds an assertion that the `navigationUI`
getter ran during argument conversion. Its pinned version also passed 2/2
on 3213.

On the picker page the first failure was `:open` still matching after
disabling the select. The next three cases failed their initial closed-state
check. In a separate 3213 diagnostic, one case per fresh page, disabling,
calling `blur()`, focusing a button and removing the select each left
`:open` true after the animation frame. Only the original page runs here.
These headless checks cannot establish the state of a visible native menu
or identify which change introduced the behavior.

The fixtures retain their upstream contents and credits. Copyright ©
web-platform-tests contributors, [BSD 3-Clause](../../harness/LICENSE.wpt).
The export includes WPT's [original license](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/LICENSE.md).

## Reproduce

Use a Python 3.11 environment with Servo's WPT dependencies. Start at the
experiment repository root. Set `H2` to a dedicated [h2flow](../../harness/)
checkout and `SERVO` and `BINARY` to absolute paths for the matching Servo
source tree and executable. The export reads the recorded Git tree, including
the staged harness patch. To prepare a dedicated checkout if needed, use
`python3 scripts/replay_servo_harness.py --harness h2flow --out "$H2"`
with a new destination.

Use Git with the `builtin_objectmode` attribute. The export skips 16 symbolic
links in `tools/third_party/websockets` to reproduce the measured set of
3,458 support files.

```sh
set -eu
runner="$PWD/servo/bench/wpt-watch/run.py"
work=$(mktemp -d)
mkdir "$work/wpt"
git -C "$H2" archive 12e99620beb9a973f9dfe0a70f2d718eca103845 -- \
  tools resources common images fonts wpt LICENSE.md \
  fullscreen/api/element-request-fullscreen-options.html \
  ':(exclude,attr:builtin_objectmode=120000)' | tar -x -C "$work/wpt"

# Prepare only. Download and verify three files at their individual commits.
python3 -B "$runner" --wpt "$work/wpt" --fetch --out "$work/input"

# With local WPT ports free, reuse the verified files offline.
cd "$SERVO"
TZ=UTC RAYON_NUM_THREADS=3 python3 -B "$runner" --wpt "$work/wpt" \
  --source "$work/input/tests" --out "$work/run" --binary "$BINARY"
```

Use a fresh output directory for each run. For an offline check, replace
`--fetch` with `--source DIR` containing the three files at their WPT paths.
The runner checks the pinned fullscreen blob and that the two new paths
are absent from the export, then verifies the upstream files. The support digest
covers each relative path, a NUL byte and the binary SHA-256 of its contents,
in [copy order](run.py). The manifest SHA-256 must match the measured one.

The last command **exits 1 on these builds** because the picker assertions
fail. Inspect `$work/run/wptreport.json` and `$work/run/raw.log`. A completed
page can still have failing assertions. The runner uses one headless worker,
multiprocess Servo, 800 × 600, temporary storage, experimental web features
and the build's `resources/wpt-prefs.json`. It disables manifest updates and
downloads and selects just the three testharness URLs in `urls.txt`.

## Measured inputs and separate controls

Optimized standalone Servo, dummy media and libwebrtc, Apple M5 Max,
arm64 macOS 27.0.1. Both builds used Servo
`158dd1a9887feeb86dae5d533e8e57273a1ee848`, external WPT
`c154e12b61df783fb65da501f1b414c4a35db3bb` and the
[recorded h2flow server tree](../../harness/h2flow.json).

| Stage | Servo tree | Binary SHA-256 |
| --- | --- | --- |
| 3211 `blankframecanvas` | `79c2be134807bbe7bfefa9ceffcfc7676ea7f3a6` | `15863895970e30788962e516b30b5b582232592f8ab68ef5891d315b687b0d10` |
| 3213 `texsuboffset` | `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e` | `6980de245edab37225203e219b1114606739df84fb799b3e7c93fe3c9f7e995c` |

In a separate run on 3213 the existing pinned
`service-workers/cache-storage/cache-match.https.any.js` passed 25/25 and
`cache-matchAll.https.any.js` passed 16/16 in each of window, dedicated
worker, shared worker and service worker, **164/164** in total. Stage 1044
(`cachematch`) already included both methods. The test files match the
blobs in the upstream Servo [match](https://github.com/servo/servo/commit/09b3a83587e2b4e839a91bbc884fc61d8de8c5cd)
and [matchAll](https://github.com/servo/servo/commit/6f8af73de2ef69667ee59c36e7b43876c743b2aa)
changes. These controls stay outside this fixture. The results cover those
files only and do not establish full API equivalence.
