# Servo, Chrome and Firefox page timings

`perfrun.py` serves local pages and loads each one in a fresh headless browser
for every sample. It records what the page reports, wall time and peak memory
as JSON lines. The same page runs unchanged in Servo, Chrome and Firefox
because pages report through synchronous XHR to the local server. Run
everything from the repository root with Python 3.9 or newer. The script does
not build or download browsers.

```sh
python3 servo/bench/compare/perfrun.py --jobs servo/bench/compare/jobs-mb.json \
    --browser head=historyobjects --browser base=/path/to/servo/target/release/servoshell \
    --browsers head,base,chrome,firefox --rounds 3 --out .runs/compare/mb.jsonl
python3 servo/bench/compare/summarize.py .runs/compare/mb.jsonl --browsers head,chrome,firefox,base
```

`--browser NAME=PATH` names a Servo build. A bare executable name resolves
under `.runs/servo-current/servo/target/release/`. Chrome and Firefox come
from `PATH`, as `google-chrome` and `firefox`, unless `--browser chrome=PATH`
or `--browser firefox=PATH` gives another executable. Firefox gets a fresh profile
with [`firefox-user.js`](firefox-user.js), which turns off telemetry and
updates and keeps full timer precision. Servo runs with `--headless
--enable-experimental-web-platform-features`. `NAME@y1` adds `-y 1`, and
`--servo-arg` passes more flags. Every browser gets a 1024×768 window and an
environment with only `PATH`, `HOME` and `TMPDIR`.

Rounds interleave browsers within each job, so slow drift affects them all
alike. `summarize.py` prints the median of every metric per browser and the
ratio of the first browser to each of the others.

## Pages and jobs

The server mounts four directories:

| Path | Directory | Contents |
|---|---|---|
| `/p/` | `servo/bench/compare/pages` | microbenchmarks (`mb-*`) and the issue repros (`inv-*`) |
| `/gen/` | `.runs/compare/pages` | sample sites written by `gen_pages.py` (needs the `markdown` package) |
| `/bench/` | `servo/bench` | the existing Servo benches, for `jobs-servobench.json` |
| `/ext/` | `.runs/ext` | external pages, fetched as below |

```sh
mkdir -p .runs/ext && cd .runs/ext
curl -sSLo whatwg-html-source.html https://raw.githubusercontent.com/whatwg/html/main/source
curl -sSLo ecma262-spec.html https://raw.githubusercontent.com/tc39/ecma262/main/spec.html
git clone --depth 1 --filter=blob:none --sparse https://github.com/WebKit/WebKit.git webkit
git -C webkit sparse-checkout set PerformanceTests/Bindings PerformanceTests/CSS \
    PerformanceTests/DOM PerformanceTests/Layout PerformanceTests/Parser PerformanceTests/resources
git clone --depth 1 https://github.com/WebKit/Speedometer.git speedometer
```

The sample sites take their words from `servo/README.md`, so they change when
it does. Compare results made from the same pages.

Each job has an `id`, a `url` and a `timeout` in seconds. `done` says when
the sample ends: `load` (the default), `done` for pages that call
`__done()`, or a regular expression matched against console lines. `probe:
true` runs the injected restyle, relayout, hit-test and scroll probes after
load. `idle_cpu: N` measures the browser's CPU use for N seconds after the
page finishes.

Microbenchmark pages use [`bench-lib.js`](pages/bench-lib.js). `B.measure`
reports the median of repeated operations, each ending in a forced layout.
`B.once` times a single operation. `B.frames` reports frame intervals. Page
parameters come from the query string.

| Job file | What it covers |
|---|---|
| `jobs-pages.json` | sample sites and the WHATWG and ECMA-262 specifications, with probes |
| `jobs-mb.json` | DOM, style, layout, text, canvas and animation microbenchmarks |
| `jobs-inv.json` | the issue repros below, at several sizes |
| `jobs-extra.json` | idle and animation CPU use |
| `jobs-prof.json` | long single-operation runs for `--profile-dir` |
| `jobs-servobench.json`, `jobs-webkit.json`, `jobs-speedometer.json` | existing Servo benches, WebKit PerformanceTests and Speedometer 3 suites |

[The Speedometer 3 baseline](../../notes/speedometer-baseline.md) compares the series with unpatched Servo.

| Page | Measures |
|---|---|
| `inv-setattr.html` | attribute changes while looping over a live collection (#92) |
| `inv-listnum.html` | list markers after one change, checked by eye with `?op=remove_first` and the other operations it lists (#94) |
| `inv-listops.html` | the cost of inserting, moving or removing list items (#134) |
| `mb-contentvis.html` | `content-visibility: hidden` and `auto` (#107) |
| `inv-canvas.html` | canvas drawing after a blurred shadow (#131) |
| `inv-webgl.html` | sending data to WebGL textures and buffers, and reading it back |
| `inv-container.html` | resizing a container by query outcome (#132) |
| `inv-hit.html` | `elementFromPoint` against document size (#133) |
| `inv-insertrule.html` | `insertRule` and the next style flush (#135) |
| `inv-has-text.html` | text and attribute changes under `:has()` rules (#136) |
| `inv-incr.html` | one DOM change against document size (#139) |
| `inv-inline.html` | many inline boxes in one paragraph or `<pre>` (#147) |
| `inv-transitions.html`, `inv-cssanim-seq.html` | starting transitions, alone and after animations |

Issue numbers refer to this repository.

## Profiles

`--profile-dir DIR` wraps each Servo run in `perf record -F 1999 --call-graph
dwarf` and writes `DIR/NAME-JOB-SAMPLE.perf.data`. Set `PERF` if `perf` is not
on `PATH`. Use `jobs-prof.json` so that the repeated operation outweighs the
page build. A plain release build unwinds well enough. Servo's `profiling`
Cargo profile adds line numbers.

```sh
python3 servo/bench/compare/perfrun.py --jobs servo/bench/compare/jobs-prof.json \
    --only prof-incr-text --browser head=historyobjects --browsers head --rounds 1 \
    --profile-dir .runs/compare/profiles --out .runs/compare/prof.jsonl
```

## What the numbers mean

Results are milliseconds of `performance.now()` inside the page unless the
name says otherwise. `rss_mb` is the peak proportional set size of the
browser's process group. `wall_*` values are seconds from launch. Headless
Servo paints with software OpenGL when there is no GPU, so its animation and
paint CPU use overstates what a GPU machine would see. Use a quiet machine and
at least three rounds.
