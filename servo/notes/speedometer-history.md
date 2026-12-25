# Speedometer scores by stage

[`results/speedometer.json`](../results/speedometer.json) has a Speedometer 3 run for each timed stage, and the dashboard charts them. Each run compares three browsers on one Mac on the same day: the series up to that stage, unpatched Servo on the same pin, and Safari's engine.

## Add a run

Do this after a batch of stages lands, on the same Mac as the runs before it. Nothing else should be running.

```sh
git clone https://github.com/WebKit/Speedometer.git .runs/ext/speedometer
git -C .runs/ext/speedometer checkout a9ba16a2e6536c0d0aa44d3af271154d96ba12d0
python3 scripts/replay_servo.py --out OUT --through base --build --optimized
python3 scripts/replay_servo.py --out OUT --through STAGE --build --optimized
python3 scripts/servo_benchmarks.py --suite speedometer --rounds 5 --out .runs/STAGE.jsonl \
    --browser series=OUT/servo/target/release/STAGE-optimized \
    --browser base=OUT/servo/target/release/base-optimized --browser safari=webkit
python3 scripts/servo_benchmarks.py --save .runs/STAGE.jsonl --stage STAGE
```

`base` only needs a new build when the Servo pin moves. Give `replay_servo.py` the `--pin` of an older stage to build that one. A second run of a stage replaces the first.

If the time against unpatched Servo rises, look at the suites that the dashboard lists for that run, then time the stages in between. [The older note](speedometer-baseline.md) has examples.

## Method

* **Whole runs.** Each round starts a new browser and runs Speedometer's 20 default suites, ten iterations each, as [browserbench.org](https://browserbench.org/Speedometer3.1/) does. The score is Speedometer's own. The older note ran 32 suites one at a time, so its times don't compare with these.
* **Order.** The browsers take turns, and a different one goes first in each round.
* **An idle machine.** Before each browser starts, the script waits until the load is below 15% of the cores.
* **Builds.** Servo has its own release settings, and runs with `--headless --window-size=1024x768 --temporary-storage --enable-experimental-web-platform-features`.
* **Safari.** The system's WebKit runs in [a small web view](../bench/safari/webview.swift), not in the Safari app, so the score can differ from Safari's own. It draws to a window behind the others, and Servo to none.
* **The time against unpatched Servo** is the geometric mean over the suites, for each pair of rounds. It leaves out `Editor-CodeMirror`, because [unpatched Servo fails in it](speedometer-baseline.md#editor-codemirror-cant-be-compared) and skips most of the work. The scores include that suite, which flatters unpatched Servo by about 2%.
* **Suites that moved.** The dashboard lists a suite when its median time changed by at least 5% since the run before and none of the rounds overlap.

## The first runs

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
