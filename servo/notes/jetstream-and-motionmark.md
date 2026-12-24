# JetStream 3 and MotionMark

With the series through stage 1504, `svgcsstransform`, Servo runs all of JetStream 3 and scores 93.5. Chrome 159 scores 176.3 on the same machine, about 1.9 times as much. Unpatched Servo has no score, because it stops at one of the tests.

MotionMark also runs to the end with the series and not in unpatched Servo. Its timing isn't finished, so this note has no figures for it yet.

## JetStream 3

Higher is better. The score is the median of the complete runs.

| Browser | Score | Complete runs | Spread | Score on the 76 shared tests |
|---|---:|---|---:|---:|
| Servo with the series | 93.5 | 79.7, 93.5, 98.8, 87.9, 97.7 | 8.6% | 93.4 |
| Unpatched Servo | none | | | 93.0 |
| Chrome 159 | 176.3 | 169.4, 165.8, 176.3, 179.5, 192.8 | 5.9% | 182.1 |

The spread is the standard deviation divided by the mean. The last column is the geometric mean of each test's median, over the tests that all three browsers finished. There the two Servo builds differ by far less than their runs do, so the series makes no measurable difference to the total.

[The saved results](../results/benchmarks.json) have every test. `python3 scripts/servo_benchmarks.py --table` prints them.

### Failures

| Build | Test | How often | Cause |
|---|---|---|---|
| Unpatched | `transformersjs-bert-wasm` | In the one full run, and when run alone in the nightly build of 22 December | `LinkError: shared memory is disabled`. Servo turns shared WebAssembly memory off. The series turns it on: see [the atomics note](atomics.md) |
| Unpatched | `bomb-workers` | One round of five | `too much recursion`. Cause not found |

JetStream stops at the first test that fails, so the first failure ends an unpatched run after 7 of the 77 tests. The five unpatched rounds leave that test out. The series finished all five of its rounds, which is too few to say that `bomb-workers` can't fail there too.

### Where the time goes

Chrome is faster on 75 of the 77 tests. Its largest leads are `doxbee-async` (15.6 times), `doxbee-promise` (11.5), `async-fs` (8.0), `WSL` (4.2) and `espree-wtb` (3.6). The first three make heavy use of promises. Servo is faster on `js-tokens` and `gaussian-blur`.

`regexp-octane` scores 192 with the series and 353 without it. The runs of each build agree to within 8%, so this looks like a real slowdown. `j2cl-box2d-wasm` is also lower, 91 against 159, but its runs with the series vary by 28%. None of these has been traced to a cause.

## MotionMark

The unpatched nightly build of 22 December finishes seven of the eight tests. `Suits` fails because Servo has no `createSVGTransform`, which the series adds. The series finishes all eight.

## How it was measured

* Five rounds. Each ran the whole benchmark once in each browser, in a fresh browser. The browser order changed every round.
* An Intel Xeon at 2.10 GHz with four cores and 16 GB of memory, in the cloud, with no GPU and nothing else running.
* Both Servo builds come from `replay_servo.py --build --optimized` at the pin `875075355c13`. The nightly build uses other compiler settings and wasn't timed.
* JetStream at `3ed0cccc7602`, served from a local clone with the cross-origin isolation headers its own server sends. Chrome for Testing 159.0.8154.112.
* A run takes about four to five minutes in Servo and over two in Chrome.

```sh
git clone --depth 1 https://github.com/WebKit/JetStream.git .runs/ext/JetStream
python3 scripts/replay_servo.py --out .runs/series --build --optimized
python3 scripts/replay_servo.py --out .runs/base --through base --build --optimized
python3 scripts/servo_benchmarks.py --suite jetstream --rounds 5 --out .runs/rounds.jsonl \
    --browser series=SERIES --browser base=UNPATCHED --browser chrome=CHROME \
    --skip base=transformersjs-bert-wasm
python3 scripts/servo_benchmarks.py --suite jetstream --out .runs/whole.jsonl --browser base=UNPATCHED
python3 scripts/servo_benchmarks.py --save .runs/rounds.jsonl .runs/whole.jsonl
```

The `stage` in the saved file was added by hand. The script doesn't write it yet.

Compare these scores with each other, not with scores from other machines.

## Not checked

* Firefox and Safari.
* The build from `download.servo.org`, which the proxy refuses. The nightly build came from GitHub.
