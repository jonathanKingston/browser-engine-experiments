# JetStream 3 and MotionMark

With the series through stage 1504, `svgcsstransform`, Servo runs all of JetStream 3 and scores 93.5. Chrome 159 scores 176.3 on the same machine, about 1.9 times as much. Unpatched Servo has no score, because it stops at one of the tests.

MotionMark also runs to the end with the series and not in unpatched Servo. Its scores here don't say how fast Servo draws, because this machine has no GPU. They need a real computer with a GPU and a display.

## JetStream 3

Higher is better. The score is the median of the complete runs.

| Browser | Score | Complete runs | Spread | Score on the 76 shared tests |
|---|---:|---|---:|---:|
| Servo with the series | 93.5 | 79.7, 93.5, 98.8, 87.9, 97.7 | 8.6% | 93.4 |
| Unpatched Servo | none | | | 93.0 |
| Chrome 159 | 176.3 | 169.4, 165.8, 176.3, 179.5, 192.8 | 5.9% | 182.1 |

The spread is the standard deviation divided by the mean. The last column is the geometric mean of each test's median, over the tests that all three browsers finished. There the two Servo builds differ by far less than their runs do, so the series makes no measurable difference to the total.

The machine's own speed changes during the day. Two later rounds of the series, without one test, scored 77 and 75. Compare only runs from the same rounds.

[The saved results](../results/benchmarks.json) have every test. `python3 scripts/servo_benchmarks.py --table` prints them.

### Failures

| Build | Test | How often | Cause |
|---|---|---|---|
| Unpatched | `transformersjs-bert-wasm` | In the one full run, and when run alone in the nightly build of 22 December | `LinkError: shared memory is disabled`. Servo turns shared WebAssembly memory off. The series turns it on: see [the atomics note](atomics.md) |
| Both | `bomb-workers` | Run alone, once in 20 in each build. In whole runs, once in unpatched Servo | `too much recursion`. It isn't the series, but [a race in SpiderMonkey](javascript-speed.md#a-race-that-looks-like-too-much-recursion) |

JetStream stops at the first test that fails, so the first failure ends an unpatched run after 7 of the 77 tests. The five unpatched rounds leave that test out. The series finished all five of its rounds, but `bomb-workers` can end a run of either build.

### Where the time goes

Chrome is faster on 75 of the 77 tests. Its largest leads are `doxbee-async` (15.6 times), `doxbee-promise` (11.5), `async-fs` (8.0), `WSL` (4.2) and `espree-wtb` (3.6). The first three make heavy use of promises, where [Firefox is far behind Chrome too](javascript-speed.md). Servo is faster on `js-tokens` and `gaussian-blur`.

No slowdown from the series has been traced. Two tests are worth a look:

| Test | Rounds above, series and unpatched | Same tests in both builds, two rounds | Run alone, ten rounds |
|---|---:|---:|---:|
| `regexp-octane` | 192 and 353 | 259 and 298 | 303 and 354 |
| `j2cl-box2d-wasm` | 91 and 159 | 114 and 143 | 98 and 100 |

The first column isn't a fair comparison. The series had already run `transformersjs-bert-wasm` in the same page, and the unpatched build had left it out. With the same tests in both, `regexp-octane` is about 13% slower rather than half the speed. An earlier version of this note called the larger gap a real slowdown. `richards-wasm`, which looked 46% faster with the series, is within 8% on the same tests.

## MotionMark

Higher is better. Every browser aims for 60 frames per second, and a score is how much a test can draw at that rate.

| Browser | Score | Complete runs | Spread | Score on the 7 shared tests |
|---|---:|---|---:|---:|
| Servo with the series | 390 | 299, 412, 412, 390, 98 | 42% | 373 |
| Unpatched Servo | none | | | 386 |
| Chrome 159 | 1,117 | 1,090, 1,124, 1,175, 1,117, 914 | 9.2% | 1,209 |

| Test | Series | Unpatched | Chrome |
|---|---:|---:|---:|
| `Multiply` | 251 | 264 | 2,806 |
| `Canvas Arcs` | 1,001 | 1,033 | 946 |
| `Leaves` | 213 | 193 | 931 |
| `Paths` | 3,520 | 3,209 | 3,121 |
| `Canvas Lines` | 4,099 | 4,024 | 4,919 |
| `Images` | 47 | 58 | 337 |
| `Design` | 28 | 33 | 295 |
| `Suits` | 368 | fails | 561 |

`Suits` is the one failure. Unpatched Servo has no `createSVGTransform`, and [`svgfactory`](../patches/0419-svgfactory.patch) and later patches add it. The nightly build of 22 December fails in the same place.

### Why this is not a score for the dashboard

* **There is no GPU.** Servo's headless mode asks for a software renderer, and Chrome reports SwiftShader, which is one too. The figures measure how fast the processor fills pixels. On a real computer the GPU does most of that, so neither the scores nor the gap between the browsers carries over.
* **The page picks another target in Servo.** MotionMark measures the frame rate and aims for it. It finds 120 in Servo and 60 in Chrome, because Servo starts frames from [a timer of 8 ms](https://github.com/servo/servo/blob/875075355c13/components/paint/refresh_driver.rs), not from the display. With its own targets, one run gave the series 4.9 and Chrome 1,003. The table fixes 60 for all of them.
* **Servo's score isn't steady.** In the last round the machine was slower. Chrome lost 18%. Servo's three canvas tests lost 90% or more, and its other five lost about 30 to 45%. At a target of 120 the canvas tests score about 0.5, so they can miss that target with almost nothing to draw.

The scores can still compare two Servo builds in the same rounds on the same machine. The two here are alike.

A score worth publishing needs:

* A physical computer with a GPU and a 60 Hz display, with nothing else running.
* A window on the screen, not headless mode, in every browser.
* The same target for all, which `--fps 60` sets.
* Servo drawing in step with the display. On desktop it has only the timer.

## How it was measured

* Five rounds. Each ran the whole benchmark once in each browser, in a fresh browser. The browser order changed every round.
* An Intel Xeon at 2.10 GHz with four cores and 16 GB of memory, in the cloud, with no GPU and nothing else running.
* Both Servo builds come from `replay_servo.py --build --optimized` at the pin `875075355c13`. The nightly build uses other compiler settings and wasn't timed.
* JetStream at `3ed0cccc7602`, served from a local clone with the cross-origin isolation headers its own server sends. Chrome for Testing 159.0.8154.112.
* MotionMark at `cb20f44c86a4`, at its medium size in a 1024×768 window.
* A JetStream run takes about four to five minutes in Servo and over two in Chrome. A MotionMark run takes about five in each.
* The last MotionMark round was repeated, because other work ran on the machine during the first attempt. That attempt gave the series 241, unpatched Servo 287 and Chrome 834. The medians of the series and Chrome are the same with either.

```sh
git clone --depth 1 https://github.com/WebKit/JetStream.git .runs/ext/JetStream
git clone --depth 1 https://github.com/WebKit/MotionMark.git .runs/ext/MotionMark
python3 scripts/replay_servo.py --out .runs/series --build --optimized
python3 scripts/replay_servo.py --out .runs/base --through base --build --optimized
python3 scripts/servo_benchmarks.py --suite jetstream --rounds 5 --out .runs/rounds.jsonl \
    --browser series=SERIES --browser base=UNPATCHED --browser chrome=CHROME \
    --skip base=transformersjs-bert-wasm
python3 scripts/servo_benchmarks.py --suite jetstream --out .runs/whole.jsonl --browser base=UNPATCHED
python3 scripts/servo_benchmarks.py --stage svgcsstransform --save .runs/rounds.jsonl .runs/whole.jsonl
```

For MotionMark, use `--suite motionmark` and `--skip base=Suits`. Add `--alone --only '^bomb-workers$'` to run one test in a browser of its own. For a fair comparison of single tests, use `--skip` for every browser and not for one.

Compare these scores with each other, not with scores from other machines.

## Not checked

* Safari. [The note on JavaScript speed](javascript-speed.md) compares Firefox.
* A machine with a GPU, and any system but Linux.
* Why Servo's canvas tests miss 120 frames per second.
* The build from `download.servo.org`, which the proxy refuses. The nightly build came from GitHub.
