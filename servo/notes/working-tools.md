# Tools from the working machines

Small scripts that several patches were built and measured with. They used to exist only on the machines that did the work. None of them runs in CI, and none changes a score.

## Landing patches

Both need the checkouts of `replay_servo.py --out OUT`.

* [`fast_replay.py`](../bench/landing/fast_replay.py) applies the whole series in about 20 seconds instead of one stage at a time, and compares the last trees with `pins.json`. It skips the trees in between, so a landing still needs `land_servo.py`.
* [`try_order.py`](../bench/landing/try_order.py) finds an order in which the pending entries apply, and names the files in the way for the rest. Entries that apply can still affect each other, so build and test them together.

## Changing SVG charts

Screenshots in WPT wait for images, so no test shows a chart that is missing for a few frames. These need Linux with `Xvfb`, `xdotool`, `ffmpeg`, Pillow and NumPy.

* [`chart.html`](../bench/svg-redraw/chart.html) is a bar chart that fades on hover. [`busy.html`](../bench/svg-redraw/busy.html) adds 4,000 paths, so each drawing takes long.
* [`hover.py`](../bench/svg-redraw/hover.py) moves a real mouse across the chart, records the screen and prints a directory of frames. [`count.py`](../bench/svg-redraw/count.py) counts the frames without the chart, and [`change.py`](../bench/svg-redraw/change.py) how often a bar changed.
* [`latency.py`](../bench/svg-redraw/latency.py) measures the time from a mouse move to the change on the screen.

`EXTRA_PREFS=name=value,…` passes preferences to Servo. The results are in [the note on direct drawing](svg-direct-drawing.md) and [the one on the last drawing](svg-last-drawing.md).

## Memory

* [`track.py`](../bench/memory/track.py) logs the memory of the browser and of each page process. A page runs in a process of its own, so the main process alone says little.
* [`lows.py`](../bench/memory/lows.py) prints the low points of that log. Compare those over 30 minutes or more. Opening `about:memory` again and again adds memory itself.

## An unfinished patch

[`keyframe-groups`](../bench/keyframe-groups) lets an animation have several keyframes at one offset with different easing or composite operations. It lost nothing in 876 pages, but no page passes from it alone. `KeyframeEffect-getKeyframes.tentative.html` also needs specified values in filters, no custom properties in keyframes, and generated 0% and 100% keyframes for missing properties. The Stylo half was made on 2026-12-25 and no longer applies to the end of the series. [Issue 809](https://github.com/jonathanKingston/browser-engine-experiments/issues/809) lists the page.
