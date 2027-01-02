# Label preparation probe

This probe reuses `scripts/servo_browser.py`. It does not run a native build or
claim browser speedups. `run.py` obtains the shared advisory `fcntl.flock` for
one browser launch and releases it afterward. Output directories must be new.

The Python entry points locate the repository by searching their ancestors for
both `scripts/servo_browser.py` and `servo/pins.json`. This supports installation
at `servo/bench/svg-labels`. Pass `--repo PATH` to select an explicit checkout.
Run the commands below from the repository root; uppercase binary, identity,
stage and directory names are placeholders for your owned build outputs.

For fresh comparisons, use optimized builds with GStreamer and libwebrtc.
[Pass both flags](../../README.md#replay-a-patch) when building and
verify both backends in each build record. If either is missing, stop the
comparison. Use fresh profiles and synthetic capture devices. The archived
timings used dummy media. Keep them separate from new measurements.

Use a Python environment containing Pillow, and an optimized binary with the
existing `svgkeptdrawings` and `svgdirectspeed` stages already applied to the
baseline. The measured baseline also includes `paintonlystyles`; the full
source-tree identities, not stage names alone, define the comparison. Keep exact source/build identities in a JSON file and pass it using
`--identity`. The script also records the binary, fixture, and runner SHA-256.

For the measured before/after pair, prefer `pair.py`. It runs a fresh baseline
and candidate launch adjacent to each other for each case. Odd rounds use
before/after; even rounds use after/before and reverse the case order. Both
sides receive identical settings. Every launch still obtains and releases the
native lock inside `run.py`; do not acquire that lock around `pair.py` itself.

```
python servo/bench/svg-labels/pair.py BASELINE PATCHED work/paired-labels --before-identity work/labels-before-build.json --after-identity work/labels-after-build.json
python servo/bench/svg-labels/compare.py work/paired-labels/before work/paired-labels/after work/paired-labels/comparison.json
```

The output has standard `before/` and `after/` folders accepted by `compare.py`.
`pair.json` records the launch order, exact commands and input hashes; the
`launches/` folder preserves each invocation's original identity/results and
runner log. The canonical per-case outputs are moved into the corresponding
side's folder. The orchestrator rejects fixture, runner or identity changes
mid-run and verifies each child binary hash. Python process startup remains
outside measured timings. `--plan-only` prints the schedule without reading a
binary or starting any child process.

Each benchmark/gallery browser uses a short `/private/tmp/skim-label-*` symlink
to its owned output's `tmp/` directory, avoiding macOS IPC socket path limits.
The symlink is removed after that browser exits; browser temporary data remains
under the case output until ordinary cleanup.

Defaults are the same 0/1/10/100/1000 matrix and three rounds as `run.py`.
For the redraw control use a new output directory with
`--n 200 --modes unchanged,noop-fill,fill-all,group-transform,transform-all`;
repeat that command with `--kind rect` for rectangles. `--variant bidi` and
`--variant nested` run separate text controls. Individual unpaired runs remain
available for diagnostics:

```
python servo/bench/svg-labels/run.py BASELINE out-before --identity baseline-identity.json
python servo/bench/svg-labels/run.py PATCHED out-after --identity patched-identity.json
python servo/bench/svg-labels/compare.py out-before out-after comparison.json
```

The default is 0, 1, 10, 100, and 1000 labels, seven samples after four warmups,
three independent browser launches per case. Even-numbered rounds reverse the
case order. Run the same commands with `--variant bidi` and `--variant nested`
for the two text controls. Suggested redraw-specific cases:

```
python servo/bench/svg-labels/run.py BINARY out-redraw --n 200 --modes unchanged,noop-fill,fill-all,group-transform,transform-all
python servo/bench/svg-labels/run.py BINARY out-rects --n 200 --kind rect --modes unchanged,noop-fill,fill-all,group-transform,transform-all
```

Metrics have distinct meanings:

- `setter_ms` measures only the requested DOM setters.
- `sync_flush_ms` includes synchronous layout/hit-test work after the setters;
  it is not exclusively SVG preparation.
- `preparation.direct` contains the existing `svg-direct` messages, whose `us`
  measures `draw_elements`. `preparation.raster` contains `svg-raster` messages.
  `log_byte_ranges` brackets each sample with the log file size immediately
  before its mutation and after its completed screenshot. Console markers are
  only reading aids: Servo sends them asynchronously to the embedder, so they
  cannot reliably bound script-process preparation messages. Check raw logs for
  multiple draws; a zero-call no-op is expected, not a zero-microsecond draw.
- `diagnostic_counts`, if present within a preparation record, came from an
  explicitly instrumented build. The measured production builds do not emit
  these optional clone/parse counters; absence is not a measured zero.
- `initial_preparation` retains those same log arrays through the first
  screenshot, before any warmup mutation. Compare its total `direct` time on
  each independent launch to detect fresh-layout overhead from extra cache keys.
- `host_to_screenshot_ms` ends when WebDriver returns a screenshot after the
  mutation. It includes WebDriver, synchronization, raster/compositor, capture,
  and encoding costs. It is a render-completion measure, not display-presentation
  latency, and is not interchangeable with the synchronous timers.

The final state is captured after the incremental changes and again after
navigating to a page that applies the same state before initial layout. Exact
RGB pixel differences and all label client rectangles are retained.
`compare.py` retains each launch median and individual correctness comparisons;
it does not hide losses in an aggregate. If screenshots differ, inspect where
and reduce the case on the unpatched source pin before attributing the loss.

`wpt-controls.txt` lists 31 files verified in both the pinned WPT source and
`servo/results/reference.tsv.gz`. The source also contains
`svg/text/reftests/text-font-in-several-svgs.html` and
`svg/text/reftests/text-path-transformed-accelerated-animation.html`, which are
absent from the selected inventory; run those only as separately labeled
controls, not selected-inventory score claims. They cover bidi/combining marks, nested tspans, font loading,
textLength, paths, transformations, gradients, inherited baseline, selection,
empty/extreme/crash cases, and dynamic mutations. Text fallback is exercised by
the bidi fixture but not proved exhaustively. The separate `font.py` control checks local web-font arrival after recoloring;
per-tspan selection/style changes remain bounded regression coverage rather
than an exhaustive text implementation proof. The WPT text-measurement cases
are regression controls for this rendering benchmark.

## Mutation gallery

`gallery.html` defines 56 cases with two mutation states each. `gallery.py`
captures both incremental states, then navigates fresh with each state applied
before first layout and checks exact pixels and geometry. The first state
usually warms a retained red label; the second then changes another dependency.
It covers inherited/stylesheet/inline style fill, currentColor, multiple text
nodes, empty/tiny/large text, textLength and positioning lists, selection, spans,
bidi/combining marks, paths, gradients/patterns, strokes, alpha/opacity, color
emoji, font changes, animation, viewport changes, and hide/restore. One case
replaces the text node with the original string, adds an empty raw style attribute to force fallback, and returns to original blue
after a red paint, catching a stale serialized-source key. The opacity `.999`
case guards an exact-opaque check. These are local focused controls, not a WPT
support score.

```
python servo/bench/svg-labels/gallery.py BASELINE work/gallery-before
python servo/bench/svg-labels/gallery.py PATCHED work/gallery-after --control work/gallery-before
```

Use `--cases` with comma-separated names to repeat or minimize a failure.
These are self-contained system-font cases, so they do not exhaust web-font
loading or every platform's emoji fallback. All captures are saved; review each
nonzero difference and compare the same case on the unpatched pin if needed.

Two focused representation controls are `text-to-cdata` and
`text-to-cdata-terminator`. The latter creates an empty CDATA section in an XML
document, assigns `]]>` through CharacterData, and replaces a painted ordinary
Text with identical string data while keeping its red fill. The existing
serializer escapes ordinary Text but writes CDATA data raw; this tests whether
a string-only retained key crosses those representations. These checks make no
claim that the existing invalid-CDATA serialization behavior is correct.

```
python -B servo/bench/svg-labels/gallery.py BASELINE work/cdata-before --cases text-to-cdata,text-to-cdata-terminator
python -B servo/bench/svg-labels/gallery.py PATCHED work/cdata-after --cases text-to-cdata,text-to-cdata-terminator --control work/cdata-before
```

`font.py` is a separate late-font control. It renders with fallback, recolors
red, then loads the copied local `fonts/Ahem.ttf` through an awaited `FontFace`
ArrayBuffer. It compares the loaded red label and a subsequent green label
against fresh documents that do not create text until the same font is loaded.
No network request is made. The font source pin, unchanged font SHA-256, WPT
license, binary/source identity and fixture hashes are retained. A ten-second
load limit bounds a missing API or unresolved font. The control rejects a run
where loading did not alter any pixels, since that would not test invalidation.

```
python -B servo/bench/svg-labels/font.py BASELINE work/font-before --identity work/labels-before-build.json
python -B servo/bench/svg-labels/font.py PATCHED work/font-after --identity work/labels-after-build.json --control work/font-before
```

Use Python 3.10 or newer with Pillow. The shared
Browser helper uses `TemporaryDirectory(ignore_cleanup_errors=...)`, which
requires Python 3.10 or newer. For a bounded smoke check, use `pair.py` with
`--n 1 --modes fill-one,text-one --rounds 1 --repeats 3` (four launches).

## Focused WPT controls

Use the repository's canonical `scripts/servo_wpt.py` with the same 31 URLs for
both stage-named binaries. Build/replay both registered stages first, and keep
exact source and binary identities with the resulting reports. `BASE_STAGE`,
`PATCH_STAGE`, `REPLAY` and `WPT` below are placeholders for those registered
stages and the owned replay/WPT directories:

```sh
python scripts/servo_wpt.py --media-stack gstreamer --webrtc libwebrtc --out REPLAY --wpt WPT --stage BASE_STAGE --urls servo/bench/svg-labels/wpt-controls.txt --process-mode process-per-site --processes 2 --report before.json --raw-log before-raw.log
python scripts/servo_wpt.py --media-stack gstreamer --webrtc libwebrtc --out REPLAY --wpt WPT --stage PATCH_STAGE --urls servo/bench/svg-labels/wpt-controls.txt --process-mode process-per-site --processes 2 --report after.json --raw-log after-raw.log
```

Use the same harness, media/backend, environment and process settings on both
sides. Pass `--harness h2flow` only when using the corresponding pinned WPT
harness checkout. The canonical runner resolves the registered stage's binary;
it does not accept an arbitrary binary path or an `--optimized` flag. Retain
any exact adapter used for custom optimized builds with the measurement
evidence rather than silently substituting a different binary.

Use an owned WPT checkout, metadata/cache and nonoverlapping port configuration.
On a shared machine, hold `/private/tmp/skim-perf-native-work.lock` with
`fcntl.flock` around each native WPT job. Review every assertion transition and
existing failure. These focused results never update the full support score.
