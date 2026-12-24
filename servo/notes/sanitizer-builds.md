# Sanitizer builds

This spike asked whether Servo with this series can run under AddressSanitizer and ThreadSanitizer, and what they report. Both work on Linux x86-64. Measured on 23 and 24 December 2026 at `svgcsstransform`, the last stage at the time, on a virtual machine with four cores and 15 GB of memory.

**AddressSanitizer reported no memory error**, with the series on 3,874 pages or without it on 3,531. A deliberate use after free was caught through both page runners, so the runs could have seen one.

**ThreadSanitizer reported seven distinct problems** with the series and five without, on the same 180 fuzz pages. They come down to the same four causes in both builds. All four are in code that the series does not change.

[`results/sanitizer.json`](../results/sanitizer.json) has the counts.

## AddressSanitizer

| Pages | Series | Unpatched pin |
| --- | --- | --- |
| Generated fuzz pages: seeds 0–99 of nine kinds | 900 pages, 0 reports | 900 pages, 0 reports |
| WPT's own crash tests | 2,269 pages, 0 reports | 2,269 pages, 0 reports |
| WPT, one page that crashed or timed out in the last full run from each directory | 309 pages, 0 reports | Not run |
| WPT, [the multiprocess sample](../bench/multiprocess-urls.txt) without the pages above | 396 pages, 0 reports | 362 pages, 0 reports |

| Kind | Series | Unpatched pin |
| --- | ---: | ---: |
| Use after free | 0 | 0 |
| Overflow | 0 | 0 |
| Any other memory error | 0 | 0 |
| Leaks at exit, one small page | 7 | 7 |

The series ran 343 more WPT pages than the pin, 2,974 against 2,631. The list of 309 pages that crashed or timed out did not run on the pin, because the series had no report there to compare. The other 34 are the end of the multiprocess sample. I stopped it early on the pin, which lacks the Cache API that those pages need, and each waits a minute for it.

Without the series, 97 of the 900 fuzz pages end in an ordinary Rust panic: 66 in `messageport.rs`, 26 in `idbtransaction.rs`, two in euclid, two in Vello and one in `document.rs`. With it, none do. A panic is a controlled stop, not a memory error, so the counts leave them out.

Two WPT pages are recorded as `CRASH` with the series, and eight on the pin. None printed a sanitizer report. The series' two printed no panic either, and both are known:

* `adoption-agency-pagehide-reentrant-write.html` hangs the WebDriver server. It does so when run alone, and it passes on the pin. It is the loss listed under [removed frames](removed-frame-unload.md).
* `multiple-append-mutated-in-unload.https.html` reloads its iframe forever. The pin does it too.

### Leaks

Both page runners stop the browser, and leaks are only counted at a clean exit. So I loaded one small page with `-x` and `ASAN_OPTIONS=detect_leaks=1`, twice on each build. Every run lost 48,877 bytes in 35 allocations, from seven places. The largest is Stylo's style sharing cache. The others are Stylo's bloom filter, rayon's registry, fontconfig's font list, script's event loop and two around SpiderMonkey. They are allocated once for each thread or process, so they do not show that memory grows as pages load.

Servo lists the two Stylo leaks as intentional in `support/suppressed_leaks_for_asan.txt`. They still show, because the entries name `__init` and the compiler now calls that function `__rust_std_internal_init_fn`.

## ThreadSanitizer

Seeds 0–19 of the nine kinds, 180 pages on each build. The columns count the pages that show a problem.

| Kind | Where | Series | Unpatched pin | What it is |
| --- | --- | ---: | ---: | --- |
| Data race | SpiderMonkey's `JitOptions`, set in `Runtime::new_with_parent` | 2 | 3 | Real, see below. Three reports on the series and one on the pin. |
| Data race | tokio's I/O driver, two reports | 77 | 84 | Probably false. ThreadSanitizer cannot follow every way tokio synchronizes. Not confirmed. |
| Lock order | surfman, creating an EGL context | 180 | 180 | Two locks taken in both orders. Not seen to deadlock. |
| Lock order | SQLite, opening a database file | 10 | 15 | The same. |

SpiderMonkey keeps its JIT settings in one global for the whole process. Servo sets them each time a worker starts, while other threads run script and read them. The values written are the same each time, so I expect no visible effect, but it is undefined behavior in C++. `Runtime::new_with_parent` could set them once. It is upstream code, in `components/script/runtime/script_runtime.rs`.

Whether a race shows depends on timing, so small differences in these counts mean nothing. tokio, surfman, SQLite and mio have the same versions in both builds.

Two sources of false reports are switched off in [`tsan-suppressions.txt`](../bench/tsan-suppressions.txt). Mesa is not built with the sanitizer. SQLite checks that it is initialized before taking its lock.

## Run it

You need clang 19 or later with its compiler-rt, because a sanitizer build compiles SpiderMonkey instead of downloading it. On Ubuntu 24.04 that is `clang-20`, `libclang-20-dev`, `libclang-rt-20-dev` and `llvm-20`, with the packages Servo itself needs. `rustup` fetches `rust-src`, since the standard library is rebuilt too.

```sh
export RUSTUP_TOOLCHAIN=1.99.1
out=.runs/servo
stage=svgcsstransform
python3 scripts/replay_servo.py --out "$out" --through "$stage" --build --sanitizer asan --jobs 4

python3 scripts/servo_fuzz.py --binary "$out/servo/target/release/$stage-asan" \
    --out .runs/fuzz --count 100 --jobs 2 --timeout 60

python3 scripts/servo_sanitizer.py --list crash > .runs/crash.txt
"$out/servo/.venv/bin/python" scripts/servo_wpt.py --out "$out" --wpt .runs/wpt --sanitizer asan \
    --stage "$stage" --urls .runs/crash.txt --timeout-multiplier 2 --processes 4 \
    --report .runs/crash.json --raw-log .runs/crash.raw

python3 scripts/servo_sanitizer.py --sanitizer asan --stage "$stage" \
    --fuzz .runs/fuzz --wpt .runs/crash.raw --save
```

`--list timeout` prints the pages that crashed or timed out. `--sanitizer tsan` runs the other sanitizer. Two reports count as one if they are of the same kind and agree on their first two frames in browser code.

Run the control first. Build [`sanitizer-control.c`](../bench/sanitizer-control.c) as it says, load it into both runners, and expect one use after free from each. For WPT, set `CONTROL_DELAY_MS=2500` so that a page is running by then.

## Time and space

| Step, on four cores | Time |
| --- | --- |
| Replay the series | 8 m 37 s |
| Build, AddressSanitizer, from nothing, unpatched pin | 20 m 42 s |
| Build, ThreadSanitizer, from nothing, series, beside a WPT run | 20 m 47 s |
| 900 fuzz pages, two at a time | 4 m 54 s (pin 6 m 23 s, beside a build) |
| 2,269 crash tests, four browsers, timeouts doubled | 9 m 55 s (pin 14 m 47 s, partly beside a build) |
| 396 pages of the multiprocess sample, normal timeouts | 1 m 15 s |
| 309 pages that time out, normal timeouts | 18 m 56 s |
| 180 fuzz pages, ThreadSanitizer, three at a time | 2 m 35 s |

A target directory takes 11 to 13 GB, and the browser 1.2 to 1.7 GB. A scheduled job that builds the series with AddressSanitizer and runs the fuzz pages, the crash tests and the sample would take about 50 minutes. The pages that time out add 19 minutes, nearly all of it waiting. ThreadSanitizer would add a build and three minutes.

Pages run close to normal speed, so the timeouts need little or no help. `servo_wpt.py` multiplies them by four with `--sanitizer`, as wptrunner does for some of Firefox's tests, and each page that hangs then costs 40 seconds or more. Pass `--timeout-multiplier` for lists that hold many.

## What got in the way

* `mach build --with-asan` passes the sanitizer to C code by target. On x86-64 Linux the build scripts have the same target, and WebRender's fails to link. `replay_servo.py` writes a small compiler wrapper that leaves build scripts alone. Upstream has the same fault.
* `components/allocator/Cargo.toml` tries to leave jemalloc out of sanitizer builds, but tests for `sanitizer` where the compiler sets `sanitize`. jemalloc is still compiled, though not used.
* The fuzzer stopped the browser before the sanitizer had printed its stack. It now waits.
* Two checkouts that share a target directory can mix. Cargo names a workspace crate by its relative path and trusts file times, so the first series build picked up an unpatched crate. Build both stages in one `--out`, as the command above does, or keep the directories apart.

## How other browsers use them

These come from the projects' own configuration on GitHub.

* **Firefox** ([test platforms](https://github.com/mozilla-firefox/firefox/blob/main/taskcluster/test_configs/test-platforms.yml), [builds](https://github.com/mozilla-firefox/firefox/blob/main/taskcluster/kinds/build/linux.yml)): its Linux AddressSanitizer build runs the full Linux test set and web-platform-tests. Its ThreadSanitizer build runs a large set of its own and web-platform-tests. Windows has an AddressSanitizer build too, and there are fuzzing builds with each. I found no UndefinedBehaviorSanitizer build in those files.
* **Chrome** ([memory builders](https://github.com/chromium/chromium/blob/main/infra/config/subprojects/chromium/ci/chromium.memory.star), [fuzzing builders](https://github.com/chromium/chromium/blob/main/infra/config/subprojects/chromium/ci/chromium.fuzz.star)): builders for AddressSanitizer with leak checks, MemorySanitizer, ThreadSanitizer and UndefinedBehaviorSanitizer run unit and browser tests. Separate Blink builders run the web tests, which include web-platform-tests, for memory errors, leaks and uninitialized reads. The fuzzing builds use the same four.

## Not checked

* Web-platform-tests under ThreadSanitizer.
* A full WPT run. These lists are under 3% of the 128,648 pages in the last one.
* The list of pages that crashed or timed out, on the pin.
* MemorySanitizer, which `mach` has no option for.
* Code that is not built with the sanitizer: Mesa, fontconfig, FreeType from the system and the C library beyond the calls that the sanitizer intercepts. JIT code is not covered either.
* Media. These builds use the dummy media backend, not GStreamer.
* Memory that a page leaks while it runs.
