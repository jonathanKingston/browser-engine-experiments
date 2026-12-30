# The builder of long display lists

A small change on a large page builds the whole display list again for the next frame. This is part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). Each list started in an empty buffer, which was copied to a larger one step by step. [An earlier profile](shared-display-lists.md#what-is-left) put this at about 9% of a frame.

WebRender's `DisplayListBuilder` already reserves the size of its last list for the next one. Servo made a new builder for each frame, so that was lost. The pending entry `keptlistbuilder` keeps it when the last list had 8 MiB or more, which is about 3,000 sections on the page below.

## What it depends on

Only the size of the last list goes from one frame to the next. Everything else must be as in a new builder:

| What a builder holds | How |
|---|---|
| Items and spatial tree of the last list | `end()` moves them out, and `begin()` clears both. |
| Counters for clips, spatial nodes and clip chains | `begin()` sets them back to the values of a new builder. |
| A saved state, and the text for the debug output | `begin()` drops both. |
| Whether a list is being built | `end()` is always reached. A panic in between ends the page's thread, and the builder is then gone, as it is taken out while in use. |
| The pipeline | It never changes for a layout thread. Debug builds check this. |
| Two lists in one frame, for a view transition | They are built one after the other. |
| A list that gets shorter than 8 MiB | The builder is dropped with its reservation. |
| Not enough memory for the reservation | WebRender goes on with an empty buffer, as before. |

## Why only from 8 MiB

Two earlier versions did this for every list. The first kept the builder as it is. The second also changed WebRender to reserve the memory at the start of the next list, with some room to grow. Both made one case slower. Medians over 12 rounds, before/after (95% interval), above 1 is faster:

| Sections | Change in each frame | First | Second |
|---:|---|---|---|
| 2,000 | Text | 0.954 (0.893–0.99) | 1.01 (0.993–1.03) |
| 2,000 | Color | 0.935 (0.924–0.947) | 0.938 (0.93–0.957) |
| 8,000 | Text | 1.12 (1.1–1.14) | 1.12 (1.1–1.14) |
| 8,000 | Color | 1.06 (1.04–1.08) | 1.05 (1.03–1.06) |

With 2,000 sections, they had 42% and 62% more page faults than before. So growing the buffer mostly got memory that was already there, and the reserved buffer didn't. From 8 MiB, jemalloc has large allocations in a separate place by default and gives their memory back at once, so each step of growing needs new pages. That fits these results, but it wasn't traced.

## Timings

Medians over 12 rounds on a 4-core Linux container, with [`inv-frame.html`](../bench/compare/pages/inv-frame.html). Before is the build for `cutoffuploads`, without `shareddisplaylists`. The last column compares that build with a copy of itself. The [results](../bench/compare/keptlistbuilder) have every round. In `frames-earlier.jsonl.gz`, `old` is the first version and `after` the second.

The gain adds up with that of `shareddisplaylists`. Between two builds with all 46 entries that were pending on 30 December 2026, one of them without this one, 8,000 sections are at 1.2 (1.14–1.22) for text and 1.13 (1.1–1.18) for color ([results](../bench/compare/overflowbetweenboxes/frames.jsonl.gz)).

| Sections | Change in each frame | Before | After | Before/after (95% interval) | Before/copy |
|---:|---|---:|---:|---|---:|
| 100 | Text | 8.75 ms | 8.91 ms | 0.996 (0.965–1.02) | 0.983 |
| 100 | Color | 8.41 ms | 8.39 ms | 1 (0.999–1.01) | 1 |
| 500 | Text | 12.7 ms | 10.2 ms | 1.23 (0.938–1.47) | 1.06 |
| 500 | Color | 8.95 ms | 8.96 ms | 1 (0.994–1.01) | 0.994 |
| 1,000 | Text | 9.27 ms | 9.3 ms | 1.01 (0.935–1.03) | 0.992 |
| 1,000 | Color | 11.9 ms | 11.9 ms | 0.997 (0.986–1.01) | 1.01 |
| 2,000 | Text | 19.7 ms | 19.7 ms | 0.989 (0.961–1.11) | 0.999 |
| 2,000 | Color | 27.1 ms | 27.1 ms | 0.996 (0.984–1.01) | 0.999 |
| 2,500 | Text | 26.1 ms | 25.8 ms | 1 (0.97–1.04) | 1.01 |
| 2,500 | Color | 39.2 ms | 39.3 ms | 0.997 (0.974–1.02) | 0.992 |
| 3,000 | Text | 33.1 ms | 33.8 ms | 0.993 (0.803–1.09) | 1 |
| 3,000 | Color | 46.1 ms | 43.2 ms | 1.05 (0.822–1.21) | 0.98 |
| 4,000 | Text | 46.9 ms | 43.5 ms | 1.07 (1.02–1.22) | 1.05 |
| 4,000 | Color | 57.2 ms | 54.2 ms | 1.05 (1.03–1.1) | 1.01 |
| 8,000 | Text | 97.5 ms | 87.3 ms | 1.12 (1.09–1.12) | 0.992 |
| 8,000 | Color | 113 ms | 107 ms | 1.07 (1.03–1.11) | 1.02 |

Memory after 15 seconds, medians of five runs:

| Page | Before | After |
|---|---:|---:|
| 100 idle frames of 500 sections | 310 MB | 319 MB |
| 20 idle frames of 3,000 sections | 326 MB | 324 MB |
| 40,000 sections | 260 MB | 262 MB |
| 40,000 sections, then a single letter for one frame | 225 MB | 226 MB |
| The same for 35 more frames | 225 MB | 228 MB |
| A single letter | 189 MB | 191 MB |

The runs of the first page range from 302 to 325 MB before and from 311 to 335 MB after. Its lists are too short to be kept.

## Checks

Few test pages have such long lists. So most checks also ran on a build that keeps the builder for every list, whatever its size.

| Check | Result |
|---|---|
| [`long-display-lists.html`](../bench/long-display-lists.html), eight cases, one of them new and going across the limit | Changed and fresh pages give the same picture on all three builds, with separate processes, with one, and with `--force-ipc`. |
| WPT on the usual 14,356 pages, with separate processes | Two differ once, and four on the build that always keeps the builder. |
| The same in one process | Five and seven differ once. |
| These pages, 12 more times on each build | None changes for good. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 27000 | Before, `canvas-27021`, `svg-27091`, `mixed-27279`, `svg-27187` and `canvas-27275` fail. After, only the first two and the last do. The build that always keeps the builder also fails `svg-27187`. That page crashes in 2 or 3 of five more runs on each of the three builds. |
| Speedometer 3, five rounds over 32 suites | No clear difference: the geometric mean of before/after is 1.002, and 1.003 for the build before against a copy of itself. Four suites were below 0.96, with `TodoMVC-Svelte` at 0.843. In 24 more rounds they are at 0.979 to 1.04, and every interval includes 1. |

Failures in 12 repeats, for the pages that ever failed:

| Page | Before | After | Always kept |
|---|---:|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html`, separate processes | 7 | 11 | 10 |
| The same page, one process | 7 | 10 | 7 |
| `caption-orthogonal-margin-in-table-block-axis.html`, separate processes | 8 | 6 | 10 |
| The same page, one process | 7 | 7 | 7 |
| `event-listener-not-fully-active-navigated.html`, separate processes | 3 | 5 | 4 |
| `insertBefore-iframe-crash.html`, one process | 12 | 12 | 12 |

All of them also fail now and then on older builds.

Servo's main branch at `90d516bd` (30 December 2026) makes a new builder for every frame, as the pin does. So there is no upstream change to use instead.
