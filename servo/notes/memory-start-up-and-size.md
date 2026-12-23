# Memory, start-up and size

All three can be measured for Servo with the series. [`scripts/servo_footprint.py`](../../scripts/servo_footprint.py) does it, and [the saved run](../results/footprint/README.md) has every median and range.

| Median | Series | Unpatched | Chrome 159 | Firefox 162 |
|---|---:|---:|---:|---:|
| Peak memory, blank page | 206 MB | 197 MB | 388 MB | 500 MB |
| Peak memory, text page | 346 MB | 339 MB | 431 MB | 515 MB |
| Peak memory, image page | 470 MB | 468 MB | 457 MB | 518 MB |
| Peak memory, script page | 335 MB | 326 MB | 489 MB | 569 MB |
| Launch to first paint of a blank page | 116 ms | 114 ms | 224 ms | not reported |
| Launch to second animation frame | 90 ms | 90 ms | 219 ms | 1,126 ms |
| Main binary | 240 MB | 212 MB | 312 MB | 192 MB |
| Main binary without symbols | 175 MB | 157 MB | 312 MB | 192 MB |
| Files beside it | 2 MB | 2 MB | 99 MB | 156 MB |
| Everything as a gzip tarball | 75 MB | 67 MB | 175 MB | 130 MB |

The series, through `svgcsstransform`, adds 12% to the binary without symbols, 9 MB to a blank page and nothing measurable to start-up. The extra memory is mapped files: the part that is not files is 72 MB against 71 MB.

## What each figure counts

**Memory** is the proportional set size (PSS) of all the browser's processes together, read from `/proc` about every 65 ms. A page of memory that several processes share counts once. The peak runs from launch until five seconds after the load event. `peak_private_mb` in the saved run leaves out mapped files, such as the binary itself. It is nearer to Chrome's private footprint.

The harness's own `rss_mb` is also a PSS sum. It has three gaps for this use: it reads four times a second, stops at the load event, and counts one process group, which misses Chrome's two crash handlers (about 2 MB).

The pages are generated, and `run.json` holds a digest of them:

- blank
- text: 1,000 paragraphs of 80 words
- images: 48 pictures of 960×640 shown at 240×160
- script: 60,000 records, sorting, a number grid and a 2,000-row table

**Start-up** is from launch to the first paint of a page with only a background colour. The page reports its own first paint. Memory is not read in these runs, because reading it slows the browser. The first launch of each browser is dropped, so the binary is already in the file cache. Launch means the browser's own start: this machine's Chrome begins through a launcher that takes about 12 ms, which is left out.

I checked the reported time against the screen. With real windows on Xvfb, the page's colour reached the framebuffer within 12 ms of the reported first paint in Servo and Chrome.

**Size** covers what `./mach package -r` ships for Servo, and the unpacked release for the others.

## How steady they are

- **Memory:** the middle 90% of 10 loads spans 1% to 8% of the median. In resampling, the median of one load was within 5% of the full median 95% of the time, for every page and browser. Three loads are enough.
- **Start-up:** the middle 90% of 30 starts spans 19% to 33%. The median needs 11 to 23 starts to be within 5%. Use 30. A second set of 20 starts gave 114, 114 and 234 ms for the series, unpatched Servo and Chrome.
- **Size:** it does not vary for one build. I did not build twice to see whether the bytes repeat.

A change of 5% in memory shows. In start-up, a change under about 10% needs more starts.

## Repeat the run

It needs Linux, the build prerequisites in [the README](../README.md#replay-a-patch), and Chrome. Firefox is optional. On 4 cores each build took 9 to 14 minutes and the run about 23 minutes. Leave the machine idle, and run one browser at a time: two copies of a browser share pages, so each reads low.

```sh
export RUSTUP_TOOLCHAIN=1.99.1
out=$PWD/.runs/servo-footprint
python3 scripts/replay_servo.py --out "$out" --through base
(cd "$out/servo" && ./mach bootstrap --yes --skip-lints --skip-nextest)
export LIBCLANG_PATH=$(llvm-config --libdir)
for stage in base svgcsstransform
do
  python3 scripts/replay_servo.py --out "$out" --through "$stage" --build --optimized
  (cd "$out/servo" && ./mach package -r)
  mv "$out/servo/target/release/servo-tech-demo.tar.gz" "$out/$stage.tar.gz"
done
release="$out/servo/target/release"
python3 scripts/servo_footprint.py --run .runs/footprint.json --browsers servo,base,chrome,firefox \
    --browser servo="$release/svgcsstransform-optimized" --browser base="$release/base-optimized" \
    --browser firefox=FIREFOX/firefox --package firefox=FIREFOX \
    --package servo="$out/svgcsstransform.tar.gz" --package base="$out/base.tar.gz" \
    --package chrome=CHROME_DIRECTORY
python3 scripts/servo_footprint.py --save .runs/footprint.json
python3 scripts/servo_footprint.py --table
```

Paste the table into [`results/footprint/README.md`](../results/footprint/README.md). A test fails while the two differ. `--save` refuses builds without release settings, missing samples and failed ones.

A tracked figure should come from one fixed machine. Compare the series with the unpatched pin from the same run, not with an older run on another machine.

## Memory on the recorded sites

Memory can be read during the page-load runs of [`servo_pageload.py`](../../scripts/servo_pageload.py). In a trial on the Wikipedia recording, Servo peaked at 587 MB in one process, and Chrome at 529 and 524 MB in 11. ChromeDriver's own 43 MB must be left out: it leads the process group.

The reading should have rounds of its own. In the trial, both browsers' load times were well above the saved ones. The trial did not separate the cost of reading from other differences, such as a cold file cache.

## What to keep in mind

- **Processes:** Servo runs as one process here, while Chrome and Firefox isolate sites. With `--multiprocess`, two loads of each page peaked at 215–217 MB blank, 356–357 MB text, 586–609 MB images and 351 MB script. The image page costs over 100 MB more in that mode. I did not look for the cause.
- **Interface:** headless Servo draws no browser interface. Chrome and Firefox start much more, such as profile and extension services. With a window, Servo took 174 ms to first paint and Chrome 317 ms (4 starts).
- **New profiles:** every start makes a new profile. That is a first run, which costs Firefox the most. I did not time starts with a used profile.
- **Codecs:** Servo has the dummy media backend, so GStreamer is missing from its size. It also uses system libraries such as FontConfig and FreeType, which are not counted.
- **Release settings:** upstream's `production` Cargo profile optimizes for size with full link-time optimization. `--optimized` uses the plain `release` profile, so an official build should have another size and speed. I did not build it.
- **Graphics:** there is no GPU here, and painting is in software.

## Found in Servo

- `performance.timeOrigin` counts from the start of the machine's monotonic clock, not from 1970. `Performance::TimeOrigin` subtracts `CrossProcessInstant::epoch()`. The unpatched pin does this, and no patch in the series changes it. The script uses `Date.now()` instead.
- The multiprocess image page above.

## How others track these

**Firefox**

- [Are We Slim Yet](https://github.com/mozilla-firefox/firefox/blob/ea99c8e596d9ea298bab30943a18d7a01238ab69/testing/awsy/awsy/process_perf_data.py) opens recorded pages in up to 30 tabs. It reads memory at start, with tabs open and with them closed. Its resident figure is the main process plus the unshared memory of the others.
- [Talos](https://github.com/mozilla-firefox/firefox/blob/ea99c8e596d9ea298bab30943a18d7a01238ab69/testing/talos/talos/test.py) `ts_paint` times process start to first paint over 20 starts, drops the first and takes the median.
- [Builds](https://github.com/mozilla-firefox/firefox/blob/ea99c8e596d9ea298bab30943a18d7a01238ab69/testing/mozharness/mozharness/mozilla/building/buildbase.py) report the installer size and alert on a change of 100 KiB.

**Chrome**

- [`system_health.memory_*`](https://github.com/chromium/chromium/blob/4efbc39efe6524ba01cbfc86b7c82cbd8efb9116/tools/perf/benchmarks/system_health.py) runs each story three times. The private footprint on Linux is [anonymous memory plus swap](https://github.com/chromium/chromium/blob/4efbc39efe6524ba01cbfc86b7c82cbd8efb9116/services/resource_coordinator/memory_instrumentation/queued_request_dispatcher.cc).
- [`startup.mobile`](https://github.com/chromium/chromium/blob/4efbc39efe6524ba01cbfc86b7c82cbd8efb9116/tools/perf/benchmarks/startup_mobile.py) makes 10 launches of each kind on Android. Desktop users report the time to the first non-empty paint.
- [A size bot](https://github.com/chromium/chromium/blob/4efbc39efe6524ba01cbfc86b7c82cbd8efb9116/docs/speed/binary_size/android_binary_size_trybot.md) fails a change that adds 16 KB to the 32-bit Android package. Desktop alerts [generally fire at about 100 KB](https://github.com/chromium/chromium/blob/4efbc39efe6524ba01cbfc86b7c82cbd8efb9116/docs/speed/binary_size/metrics.md).

**Upstream Servo** sends [its file sizes](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/.github/workflows/bencher.yml) to bencher.dev on each push. It tracks memory [only on HarmonyOS](https://github.com/servo/servo/blob/875075355c13ed501ee9018ed0ba992d526addb6/support/hitrace-bencher/runs.json). I found no start-up figure there.

## Not checked

- Official Servo nightlies. GitHub access in this session covers this repository only, so I could not fetch one to compare sizes.
- macOS and Windows. The script reads `/proc`.
- A start with a cold file cache, several tabs, and memory after closing a page.
