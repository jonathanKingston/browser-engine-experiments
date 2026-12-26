# Speedometer and JetStream scores by stage

[`results/speedometer.json`](../results/speedometer.json) has a Speedometer 3 run for each timed stage, and `results/jetstream.json` has the JetStream 3 runs once there are any. The dashboard charts both. Each run compares browsers on one Mac on the same day: the series up to that stage, unpatched Servo on the same pin (in Speedometer only), Chrome, Firefox and Safari's engine. The first Speedometer runs have no Chrome or Firefox.

## Add a run

Do this after a batch of stages lands, on the same Mac as the runs before it. Nothing else should be running.

```sh
git clone https://github.com/WebKit/Speedometer.git .runs/ext/speedometer
git -C .runs/ext/speedometer checkout a9ba16a2e6536c0d0aa44d3af271154d96ba12d0
git clone https://github.com/WebKit/JetStream.git .runs/ext/JetStream
git -C .runs/ext/JetStream checkout 3ed0cccc7602113e29229b7aba5a8c238522c03a
python3 scripts/replay_servo.py --out OUT --through base --build --optimized
python3 scripts/replay_servo.py --out OUT --through STAGE --build --optimized
for SUITE in speedometer jetstream; do
    # Unpatched Servo can't load JetStream on a Mac.
    BASE="--browser base=OUT/servo/target/release/base-optimized"
    [ $SUITE = jetstream ] && BASE=
    python3 scripts/servo_benchmarks.py --suite $SUITE --rounds 5 --out .runs/STAGE-$SUITE.jsonl $BASE \
        --browser series=OUT/servo/target/release/STAGE-optimized \
        --browser safari=webkit \
        --browser chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
        --browser firefox=/Applications/Firefox.app/Contents/MacOS/firefox
    python3 scripts/servo_benchmarks.py --history .runs/STAGE-$SUITE.jsonl --stage STAGE
done
```

`base` only needs a new build when the Servo pin moves. Give `replay_servo.py` the `--pin` of an older stage to build that one. A second run of a stage replaces the first.

If the time against unpatched Servo rises, look at the suites that the dashboard lists for that run, then time the stages in between. [The older note](speedometer-baseline.md) has examples.

## Method

* **Whole runs.** Each round starts a new browser. Speedometer runs its 20 default suites, ten iterations each, as [browserbench.org](https://browserbench.org/Speedometer3.1/) does. The score is Speedometer's own. The older note ran 32 suites one at a time, so its times don't compare with these.
* **Order.** The browsers take turns, and a different one goes first in each round.
* **An idle machine.** Before each browser starts, the script waits until the load is below 15% of the cores.
* **Builds.** Servo has its own release settings, and runs with `--headless --window-size=1024x768 --temporary-storage --enable-experimental-web-platform-features`.
* **Chrome and Firefox.** Both are the installed releases, run headless with a new profile. The dashboard shows their versions, because a browser that updates between two runs can move its line.
* **A compiler profile.** Chrome, Firefox and Safari ship builds that the compiler optimized with a recording of real use, and `--optimized` doesn't. A build made with such a recording can run in the same rounds, as `--browser profiled=PATH`. It gets a line of its own, and the series' line stays without a profile. The recording is of Speedometer, so its gain there is larger than on other pages.
* **JetStream.** It only gives scores, so a test's time is 5000 divided by its score, which reverses its own rule. A round that fails is left out. Unpatched Servo can't load it on this Mac: some of its script files never arrive, and it stops with `this.updateCounter is not a function`. It opened 250 to 430 connections to the server, and the series opened 6 or 7. The likely reason is that unpatched Servo has no limit on connections, which `connectionlimit` adds, but no build on either side of that stage was tried. The times are against Safari's instead.
* **Safari.** The system's WebKit runs in [a small web view](../bench/safari/webview.swift), not in the Safari app, so the score can differ from Safari's own. It draws to a window behind the others, and the other browsers to none.
* **The time against unpatched Servo** is the geometric mean over the suites, for each pair of rounds. It leaves out `Editor-CodeMirror`, because [unpatched Servo fails in it](speedometer-baseline.md#editor-codemirror-cant-be-compared) and skips most of the work. The scores include that suite, which flatters unpatched Servo by about 2%.
* **Suites that moved.** The dashboard lists a suite when its median time changed by at least 5% since the run before and none of the rounds overlap.

## With Chrome and Firefox

Medians of five rounds on 2026-12-26, on the same Mac, with Chrome 159, Firefox 162.0.2 and Safari 27.0.1:

| Benchmark | Stage | Series | Unpatched | Firefox | Safari | Chrome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Speedometer | 2978, `avifsignature` | 24.3 | 27.2 | 52.9 | 56.1 | 65.3 |
| Speedometer | 2994, `unchangedtransitions` | 28.1 | 27.0 | 53.4 | 57.9 | 66.2 |
| Speedometer | 3192, `popupopener` | 30.0 | 27.4 | 53.5 | 58.3 | 66.5 |
| JetStream | 2994, `unchangedtransitions` | 282 | can't load it | 331 | 487 | 517 |

* **With a compiler profile** stage 3192 scores 33.6, and takes 0.89 of the time of the plain build. [The note on such builds](profiled-builds.md) has more.
* **The run at 2978 was disturbed.** Other programs slowed its last two rounds, and Chrome's fifth never started. Repeat it.
* **Slower since stage 2030:** only `Perf-Dashboard`, from 41 to 44 ms at 3192, and 50 at 2978. `selectwidestoption` made each drop-down work out the style of every option, and `optionlabels` has most of that time back. `Charts-chartjs` is faster than at 2030 by now. `Charts-observable-plot` didn't change: it was already slow at the first timed stage. [Issue 805](https://github.com/jonathanKingston/browser-engine-experiments/issues/805) follows them.
* **Not timed yet:** [issue 818](https://github.com/jonathanKingston/browser-engine-experiments/issues/818) has the list.

## The first Speedometer runs

Eight stages, five rounds each, on a Mac17,14 (M5 Max, macOS 27.0.1) on 2026-12-25. No round failed. All series builds use the current Servo pin and are compared with the same unpatched build, so the older points are not what those stages scored on the day they landed.

| Stages | Last stage | Score against unpatched | Time against unpatched |
| ---: | --- | ---: | ---: |
| 1301 | `svgctm` | 0.92 | 1.11 |
| 1450 | `sourcepath` | 0.89 | 1.12 |
| 1561 | `quirksbodyscroll` | 0.92 | 1.08 |
| 1605 | `timerclear` | 0.93 | 1.07 |
| 1756 | `topanchormode` | 0.90 | 1.09 |
| 1875 | `svgserializelate` | 0.95 | 1.04 |
| 2008 | `hyphensproperty` | 0.94 | 1.04 |
| 2030 | `firstletterfloat` | 0.95 | 1.03 |

* **Now:** the series scores 25.9, unpatched Servo 27.2 and Safari's engine 59.6.
* **Slowest suites at `firstletterfloat`,** against unpatched Servo: `React-Stockcharts-SVG` takes 1.32 times as long, and `Charts-observable-plot` and jQuery 1.19. Lit takes 0.82.
* **Noise:** the same build timed twice differs by 0.4% in score and 0.2% in time. The worst single suite, `Perf-Dashboard`, differs by 6%.
* **A doubtful point:** a macOS malware scan ran during `quirksbodyscroll`. Repeat that one first.
* **Earlier stages:** 100, 250 and 394 don't compile on the current pin, and stages 419 to 1300 can't finish `React-Stockcharts-SVG`.
