# Builds with a compiler profile

Chrome, Firefox and Safari ship builds that the compiler optimized with a recording of real use. It then inlines and lays out the code that ran, and keeps the rest small. Servo's `release` settings don't do that, so a comparison of speed with other browsers has this difference in it. [`servo_profiled.py`](../../scripts/servo_profiled.py) makes such a build of a stage:

```sh
git clone https://github.com/WebKit/Speedometer.git .runs/ext/speedometer
git -C .runs/ext/speedometer checkout a9ba16a2e6536c0d0aa44d3af271154d96ba12d0
python3 scripts/servo_profiled.py --out OUT --through STAGE
```

It builds with counters, runs Speedometer, and builds again. Each build takes about 20 minutes on four cores, and the two directories take 13 GB. The result is `OUT/profiled/STAGE-profiled`.

## What it gives

Speedometer 3 on a Linux container with four cores, against the same source with the release settings alone. Time is the geometric mean over the 20 default suites.

| Recorded | Rounds and iterations | Time | Score |
|---|---|---:|---:|
| All 20 suites | 2 of 4 | 0.92 | 6.3 to 6.8 |
| All 20 suites | 3 of 4 | 0.89 | 6.4 to 7.1 |
| The 12 to-do lists | 3 of 4 | 0.87 | 5.7 to 6.6 |
| All 20 suites, by the script | 3 of 4 | 0.86 | 5.0 to 5.8 |

The machine drifts between runs, so compare only within a row. The first two rows time the same two builds, with stages through `unchangedtransitions` parked on `initialbodycolor`. The script built `avifsignature`, and each of the 20 suites got faster.

**It helps code that it has not seen.** With only the to-do lists recorded, the other eight suites take 0.90 of the time: the news sites 0.86, TipTap 0.85, the charts 0.89 to 0.99, Perf-Dashboard 0.92 and CodeMirror 0.96. The recorded ones take 0.86.

## What to know

* **All processes count.** A page runs in a process of its own. A recording of the main process alone has no counts for scripts and layout, and the compiler takes them for unused code. That build was 9% slower than one without a profile. The script checks for it.
* **Link-time optimization doesn't add to it.** With `lto = "thin"` as well, the time was 0.95 instead of 0.89.
* **SpiderMonkey is not part of it.** It comes from the published library. [A profile gave JetStream about 1%](javascript-speed.md).
* **Counters are written as they count,** because Servo is killed at the end of a run. LLVM can't do that for the values of indirect calls and copies, so the profile leaves those out. The first three rows still had them, from a debugger that wrote the files. The script's build gains as much without.
* **On a Mac the gain is about the same.** On the Mac Studio, stage 3,192 (`popupopener`) scores 33.6 instead of 30.0, the medians of five rounds, and takes 0.89 of the time. jQuery and the ES5 to-do list gain the most, about 20%. React-Stockcharts-SVG (1.04) and CodeMirror (1.01) gain nothing.
* **The scores on the dashboard don't use it.** They time `--optimized` builds.
