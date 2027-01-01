# Shared memory that a page can't shrink

Pages send images, canvases and fonts to the browser's own process in shared memory. On Linux that memory is a file without a name, and the sender keeps a handle to it. `ipc-channel` maps the memory at the size that it has on arrival. If the sender then makes the file shorter, reading the part that was cut off ends the reader with a `SIGBUS`. So a page process that has been taken over could end the whole browser. The pending entry `sealedmemory` closes that way. [Other broken data](broken-data-from-pages.md) could end it too, and some still can. A later entry for [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139) [sends long display lists the same way](shared-display-lists.md), for every frame, so this one goes first.

## What changes

- New shared memory gets the seal `F_SEAL_SHRINK`. After that, no process can make it shorter, or take the seal away.
- Received memory without the seal counts as empty. That covers memory that a changed page process made itself, and ordinary files.

The size comes from the kernel, not from a message. It can only grow after the seal is there, and the mapping keeps the size from its arrival.

An error would have been the usual answer to bad memory. But a router that gets an error stops, along with all of its other channels, so one page could silence the others that way.

The sender can still change the contents while they are read. Whoever needs them to stay the same has to copy them first. This entry doesn't change that.

## Other systems

- **macOS** isn't affected, judging from the code: the memory is sent as a virtual copy, so the receiver has its own from then on. This wasn't tested on a Mac.
- **Windows** has no seals here, and wasn't looked into.
- **Other systems that use the Unix code**, such as FreeBSD, stay as they were.

## Checks

Before is the series through `blankframecanvas`.

| Check | Result |
|---|---|
| Tests of `ipc-channel` | All 97 pass, and one is ignored as before. Three are new: sent memory can't shrink, and memory without the seal and a file both arrive empty. Those three fail without the change. |
| WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom`, 14,356 pages | Six differ once. |

The six pages ran 12 more times on each build:

| Page | Fails before | After |
|---|---:|---:|
| `caption-orthogonal-margin-in-table-block-axis.html` | 8 | 5 |
| `scroll-marker-in-display-none-column-crash.html` | 6 | 4 |
| `moveBefore-range-iframe-crash.html` | 1 | 2 |
| `scroll-marker-focus-scroll-crash.html` | 0 | 0 |
| `flexbox-align-self-baseline-horiz-001a.xhtml` | 0 | 0 |
| `flexbox-align-self-horiz-001-table.xhtml` | 0 | 0 |

That run has everything in one process, where nothing is sent. These checks ran with separate processes, on builds with this entry and the one for display lists:

| Check | Result |
|---|---|
| The same WPT pages | Five differ once. In 12 more runs on each build they fail about as often before as after. |
| `servo_fuzz.py --relayout`, 3,600 pages from seed 24000 | The same five fail before and after: `edit-24116`, `canvas-24270`, `layout-24297`, `svg-24329` and `canvas-24396`. |
| `webdriver-tabs.py` | All 52 runs give the expected result, before and after. |

## Timings

Medians over 12 rounds on a 4-core Linux container. The third build is a copy of the first, to show what differs by chance. The [results](../bench/compare/sealedmemory) have every round.

| Page | Measure | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Canvas, 800px | 2,000 images | 50.2 ms | 51.4 ms | 0.996 (0.924–1.05) | 0.931 |
| Canvas, 800px | 5,000 rectangles | 9.82 ms | 10.2 ms | 0.942 (0.909–1.04) | 0.961 |
| Canvas, 1600px | 2,000 images | 53.1 ms | 53.8 ms | 0.986 (0.935–1.01) | 0.971 |
| 2,000 sections | Frame after a change of text | 23 ms | 22.5 ms | 1.02 (0.967–1.11) | 1.04 |
| 2,000 sections | Memory | 384 MB | 385 MB | 1 (0.996–1) | 1 |

Speedometer 3 over five rounds has a geometric mean of 1.004 for before/after across 32 suites, and 0.996 for the copy. `Perf-Dashboard` is the only one whose interval is below 1, at 0.965 (0.923–0.994). Its copy is at 0.984 (0.956–1.04).
