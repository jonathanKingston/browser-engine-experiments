# Broken data from a page's process

With separate processes, pages send images, fonts, canvases and messages to the browser's own process. A page's process can end at any moment. It can also be taken over, and then it can send anything. Neither should end the browser or stop the other pages. This is a side path of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139): its next part [sends long display lists through shared memory](shared-display-lists.md), so receiving it has to be safe first.

[`sealedmemory`](sealed-shared-memory.md) comes first. It keeps a page from making shared memory shorter while the browser reads it. These pending entries follow, in this order:

| Entry | What went wrong | What happens now |
|---|---|---|
| `unmappablememory` | The browser's thread for incoming messages panicked on memory that is larger than its address space. | That memory counts as empty. |
| `receivedmemorylimits` | The browser copied memory of any size, and took it for granted that it fits the image. | Sizes are checked before the copy, and updates of missing images are skipped. |
| `unfinishedmessages` | A message that broke off or named a wrong size stopped all pages. | Only that message is lost. |

## Memory that can't be mapped

The seal keeps memory from getting shorter, but the sender can still make it longer, up to 8 EiB. The memory doesn't have to exist for that. `ipc-channel` maps what it receives in the thread that receives messages for all pages, and an assertion there ended that thread when the mapping failed.

The memory now arrives empty, as it does without a seal. An error would stop the router along with all of its other channels. The same goes if the size can't be read.

Copying the handle to such memory maps it again, so the copy can be empty too, if there is no room for a second mapping.

## Memory of the wrong size

Memory that can be mapped can still be far too large to copy. Memory of 64 TiB ended the browser, as it had no room for the copy. Image data with too few bytes stopped the thread that draws the canvases of all pages. The browser now checks these sizes first:

| Data | What is accepted | Otherwise |
|---|---|---|
| Images to paint | At least what their size and format need, and at most 4 GiB | A transparent pixel takes the place of the image. |
| Pictures for a canvas, such as image data | Exactly what their size needs | A transparent pixel takes the place of the picture. `putImageData` then draws nothing. |
| Fonts | Up to 2 GiB, and not empty | The font isn't added, and its text isn't painted. |
| Pieces of an upload | Up to 16 GiB | The upload fails. |

A page can also ask to update an image that the browser doesn't have, or no longer has. WebRender panicked then, which ended the browser. The browser now remembers the images that it added, and skips such an update.

## Unfinished messages

This one needs no attacker. `ipc-channel` sends a message of more than about 200 KB in pieces. All page processes send to the browser through copies of one sender. If a page's process was killed halfway through a long message, the browser closed that channel, and no page could reach it any more.

[`killed-pages.py --send messages`](../bench/killed-pages.py) replaces a frame on another site every 0.7 seconds, while the frame posts texts of 20 MB to its parent. It also kills the processes of frames at random times. Four runs of 60 seconds each:

| | Before | After |
|---|---:|---:|
| Processes killed until all pages stopped | 1, 2, 2, 3 | – |
| Processes killed in the whole run | – | 55, 55, 56, 58 |

Broken messages did more harm:

- A claimed size that is too large to allocate, or smaller than the first piece, made the thread panic that receives messages for all pages. So did a long message without the channel for its other pieces.
- After the first piece, the thread waited for the rest and received nothing else. A sender that stopped there without closing kept it waiting for ever.
- The thread reserved memory for all of the claimed size at once. A few thousand messages that each claim nearly all of the machine's memory would use up the address space, judging from the code.

Now a set of receivers never waits for a sender. It keeps an unfinished message aside, watches the channel for its other pieces, and goes on. A broken message is dropped. The browser reserves up to 64 MiB for a message at first, and more only as its pieces arrive. Reserved memory costs nothing until data is written to it.

Two earlier versions passed their tests and still stopped the other pages in the browser. The first one closed the channel of a broken message, which all pages share. The second one looked at every unfinished message whenever another message arrived, which takes too long with 10,000 of them. Now the system tells which of them have new data.

**What it depends on.** Messages from one sender have to stay in order. A sender only starts the next message once the system has all the pieces of the one before. So before the receiver passes on a message, it looks for the rest of the unfinished ones from the same channel. Any that is still unfinished then is from another sender, and has no order to keep. The same goes for the end of the channel.

Messages on different channels can overtake each other, even from one sender. That was so before: when a channel had a message, the receiver took everything from it before it looked at the next channel.

**What stays.** Code that receives from a single channel still waits for the other pieces, and gets an error for a broken message. It waits for that one sender anyway.

## What a page that has been taken over can still do

A local build changed what page processes send, for a frame beside a page on another site. That page had to go on. The change to the sender isn't in this repository. These cases ran:

| What the frame sent | Cases | Before the three entries | After |
|---|---:|---|---|
| Shared memory grown to 1 TiB, 64 TiB, 128 TiB or 8 EiB after it was filled, for a canvas, image data, an image, a font, an upload and a display list, and a page without any | 28 | 18 stop the other page or end the browser | All go on |
| Half of the data, for image data, an image, a font, an upload, a display list, WebGL textures and buffers, and WebGPU | 10 | Image data stops the canvas thread of all pages | WebGL needs [`webgldatasizes`](webgl-data-from-pages.md). The others go on. |
| A font or an image with its contents overwritten, all of them or from byte 300 or 20,000 | 6 | All go on | All go on |
| A message with a size that is too large or too small, without its channel, or that ends or stays halfway | 5 | All stop the other page | All go on |
| A message whose contents can't be read | 1 | Goes on | Goes on |
| 3,000 unfinished messages, with 1 or 64 handles each | 2 | The first one stops the other page | Both go on |
| 10,000 unfinished messages that each claim nine tenths of the machine's memory | 1 | Not run | Goes on |
| An update of an image that never existed, or that was deleted in one of two ways | 3 | All end the browser, on an earlier build of these entries without that check | All go on |

**What can still end the browser, or stop something for all pages:**

- **Broken display lists.** WebRender's thread that builds scenes panics on [some of them](shared-display-lists.md).
- **Commands for a canvas that doesn't exist.** The canvas thread panics, judging from the code. It draws the canvases of all pages.
- **WebGL commands.** Not all of them are checked yet. [`webgldatasizes`](webgl-data-from-pages.md) checks those that pass data with a size.
- **Upload messages whose contents can't be read.** The browser's code for request bodies panics on them, judging from the code, in the thread that receives messages for all pages.
- **All of the browser's open files.** A page can use them up with handles, in finished or unfinished messages. Then other pages can't open new channels.

- **Large data within the limits**, such as a few images of 4 GiB, or an upload in pieces of 16 GiB. The page's memory can be mostly empty and cost nothing, but the browser's copy is real. If there is no room for it, the browser ends or the system stops it.
- **Messages without a pause.** The thread that receives messages for all pages takes what is there until nothing is left. A page that posts to its parent in an endless loop can keep it busy. It stopped the other page in 3 of 7 runs before these entries, and in 2 of 9 with them, so these entries neither cause nor fix that. No attacker is needed for this.

**What only uses up memory:**

- **Unfinished messages.** Each holds about 200 KB, and up to 64 handles, until its sender ends. Nothing limits their number but the browser's open files. 3,000 of them took the browser from 214 to 838 MB, and 10,000 to 2.3 GB.

A limit on unfinished messages would let one page use it up and stop the long messages of the others, so there is none. All of a page's unfinished messages are dropped as soon as its process ends.

## Checks

Before is `sealedmemory` on the series through `blankframecanvas`.

| Check | Entry | Result |
|---|---|---|
| Tests of `ipc-channel` | `unmappablememory` | All pass. Two are new, and fail with the old assertion. None covers a size that can't be read. |
| Tests of Servo | `receivedmemorylimits` | All pass. The new ones cover the sizes of images, among them sizes whose product overflows, of pictures for a canvas, and the limit itself. The parts for fonts, uploads, `putImageData` and missing images were only tried in the browser. |
| Tests of `ipc-channel` | `unfinishedmessages` | All 110 pass, and one is ignored as before. The tests for messages ran 700 more times without a failure, and 100 times after the last change, to the memory reserved at first. Without the change, seven of those for broken and unfinished messages fail or hang. The last three weren't run without it. |
| WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom`, 14,356 pages in one process | `unmappablememory` | Five differ once. All of them vary on both builds or pass in every repeat. |
| The same | `receivedmemorylimits` | Two differ once. `moveBefore-iframe-crash.html` varies on both builds, and `scroll-marker-focus-scroll-crash.html` passes in every repeat. |
| The same | `unfinishedmessages` | None differ from `receivedmemorylimits`. With separate processes, six differ once. All of them vary on both builds or pass in every repeat. |
| WPT for images, canvases, fonts and requests, 4,065 pages with separate processes | All three | Two differ. `at-font-face-font-matching.html` fails 12 of 12 times on each build, and `initial_color_alpha_false.html` passes in every repeat. |
| `servo_fuzz.py --relayout` with separate processes, 3,600 pages from seed 24000 | Each | The same five fail as before: `edit-24116`, `canvas-24270`, `layout-24297`, `svg-24329` and `canvas-24396`. With `receivedmemorylimits`, `canvas-24277` failed once too, as `canvas-24270` had used up the memory and the system ended both. It passes 6 more times on each build. |

Some of the pages that differed ran more often, on the build before these entries and with each of them. Failures:

| Page | Runs | Before | `receivedmemorylimits` | `unfinishedmessages` |
|---|---|---:|---:|---:|
| `caption-orthogonal-margin-in-table-block-axis.html` | 120 | 85 | 84 | 89 |
| `event-listener-not-fully-active-navigated.html`, with separate processes | 46 or 47 | 11 | 12 | 13 |
| `moveBefore-range-iframe-crash.html` | 10 | 10 | 10 | 10 |
| `scroll-marker-in-display-none-column-crash.html` | 10 | 10 | 10 | 10 |

The last two hang depending on the page before them in the same browser. The ten runs had the same order and one browser. In some other orders both pass every time. With several browsers at once, the order is up to chance, which is why they come and go in the long runs. `moveBefore-iframe-crash.html` does the same.

## Timings

Medians over 12 rounds on a 4-core Linux container. All builds ran in the same rounds. The last column compares the build with `sealedmemory` to a copy of itself, to show what differs by chance.

Speedometer 3 ran for five rounds, over 32 suites. The copy has a geometric mean of 1.03 there.

### `unmappablememory`

Before has `sealedmemory`. The [results](../bench/compare/unmappablememory) have every round.

| Page | Measure | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Canvas, 800px | 2,000 images | 42.8 ms | 47.2 ms | 0.923 (0.886–0.989) | 0.967 |
| Canvas, 800px | 5,000 rectangles | 7.88 ms | 7.81 ms | 0.979 (0.903–1.06) | 1.01 |
| Canvas, 800px | 100 rectangles with shadows | 12.1 ms | 12.3 ms | 0.977 (0.9–1.03) | 0.98 |
| Canvas, 1600px | 2,000 images | 47.5 ms | 48.5 ms | 1 (0.914–1.06) | 0.968 |
| Canvas, 1600px | 5,000 rectangles | 9.34 ms | 9.84 ms | 0.94 (0.864–0.995) | 0.993 |
| Canvas, 1600px | 100 rectangles with shadows | 15.8 ms | 16.2 ms | 0.963 (0.917–1) | 0.941 |
| 1,000 sections | Frame after a change of text | 12.3 ms | 12.1 ms | 0.989 (0.891–1.15) | 1.04 |
| 1,000 sections | Frame after a change of color | 15.1 ms | 15.2 ms | 0.995 (0.966–1.04) | 1.03 |
| 2,000 sections | Frame after a change of text | 20.4 ms | 20.2 ms | 0.998 (0.972–1.02) | 1 |
| 2,000 sections | Frame after a change of color | 28 ms | 28 ms | 0.999 (0.994–1.02) | 1.01 |
| 8,000 sections | Frame after a change of text | 98 ms | 97.9 ms | 0.997 (0.957–1.02) | 0.985 |
| 8,000 sections | Frame after a change of color | 113 ms | 113 ms | 1 (0.974–1.01) | 1.01 |

Two of the canvas rows have an interval below 1. In an earlier run of 12 rounds they were at 1.03 (0.891–1.09) and 1.02 (0.975–1.06), so nothing here was slower in both.

Speedometer 3 has a geometric mean of 1.00 for before/after. No suite has an interval below 1.

### `receivedmemorylimits`

Before has `unmappablememory`. The [results](../bench/compare/receivedmemorylimits) have every round.

| Page | Measure | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Canvas, 800px | 2,000 images | 47.2 ms | 45 ms | 1.05 (0.98–1.1) | 0.967 |
| Canvas, 800px | 5,000 rectangles | 7.81 ms | 8.04 ms | 0.973 (0.917–1.03) | 1.01 |
| Canvas, 800px | 100 rectangles with shadows | 12.3 ms | 11.8 ms | 1.05 (1.03–1.08) | 0.98 |
| Canvas, 1600px | 2,000 images | 48.5 ms | 50.8 ms | 0.986 (0.902–1.06) | 0.968 |
| Canvas, 1600px | 5,000 rectangles | 9.84 ms | 11.3 ms | 0.976 (0.935–1.01) | 0.993 |
| Canvas, 1600px | 100 rectangles with shadows | 16.2 ms | 15.2 ms | 1.07 (1.05–1.15) | 0.941 |
| 1,000 sections | Frame after a change of text | 12.1 ms | 11.5 ms | 1.03 (1.01–1.14) | 1.04 |
| 1,000 sections | Frame after a change of color | 15.2 ms | 15.3 ms | 1.01 (0.952–1.04) | 1.03 |
| 2,000 sections | Frame after a change of text | 20.2 ms | 20.5 ms | 1.01 (0.921–1.11) | 1 |
| 2,000 sections | Frame after a change of color | 28 ms | 27.9 ms | 1.01 (0.987–1.03) | 1.01 |
| 8,000 sections | Frame after a change of text | 97.9 ms | 97.2 ms | 1.01 (1.01–1.03) | 0.985 |
| 8,000 sections | Frame after a change of color | 113 ms | 112 ms | 1 (0.985–1.02) | 1.01 |

Nothing here is slower. Rectangles with shadows were 5 to 8% faster in this run on all canvases, and 2 to 6% in an earlier one. The reason wasn't traced.

Speedometer 3 has a geometric mean of 1.00 for before/after. `TodoMVC-Svelte` and `TodoMVC-JavaScript-ES5-Complex-DOM` have an interval below 1. Over 24 more rounds they are at 1.01 (0.984–1.09) and 0.999 (0.971–1.02), so that was chance.

This build first seemed to use 13 MB more memory. Fresh copies of both builds use the same, 283 to 285 MB with 100 sections.

### `unfinishedmessages`

Before has `receivedmemorylimits`. The [results](../bench/compare/unfinishedmessages) have every round.

| Page | Measure | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Canvas, 800px | 2,000 images | 45 ms | 46.1 ms | 1 (0.907–1.06) | 0.967 |
| Canvas, 800px | 5,000 rectangles | 8.04 ms | 7.78 ms | 1.04 (1.01–1.09) | 1.01 |
| Canvas, 800px | 100 rectangles with shadows | 11.8 ms | 11.3 ms | 1.03 (1–1.19) | 0.98 |
| Canvas, 1600px | 2,000 images | 50.8 ms | 48.1 ms | 1.05 (0.982–1.11) | 0.968 |
| Canvas, 1600px | 5,000 rectangles | 11.3 ms | 9.93 ms | 1.09 (1.04–1.18) | 0.993 |
| Canvas, 1600px | 100 rectangles with shadows | 15.2 ms | 15.3 ms | 0.986 (0.916–1.04) | 0.941 |
| 1,000 sections | Frame after a change of text | 11.5 ms | 13 ms | 0.93 (0.873–0.977) | 1.04 |
| 1,000 sections | Frame after a change of color | 15.3 ms | 15.5 ms | 1.01 (0.912–1.03) | 1.03 |
| 2,000 sections | Frame after a change of text | 20.5 ms | 19.8 ms | 1.01 (0.958–1.05) | 1 |
| 2,000 sections | Frame after a change of color | 27.9 ms | 27.8 ms | 1.01 (0.982–1.02) | 1.01 |
| 8,000 sections | Frame after a change of text | 97.2 ms | 97.8 ms | 0.982 (0.969–1.01) | 0.985 |
| 8,000 sections | Frame after a change of color | 112 ms | 111 ms | 1.01 (0.994–1.03) | 1.01 |

One row is slower, the change of text with 1,000 sections. Over 24 other rounds it is at 1.01, with 0.994 for a copy of the old build.

An earlier version reserved at most 4 MiB at first. With 8,000 sections, whose display list is about 22 MB, frames then took 109 ms instead of 93, because the buffer had to grow and move. That is why it reserves 64 MiB now.

Speedometer 3 has a geometric mean of 1.00 for before/after. No suite has an interval below 1.

Messages alone, on a set of receivers as in the browser. Medians over 12 rounds with [`longmessages.rs`](../bench/compare/unfinishedmessages/longmessages.rs):

| Size | Before | After | Before/after | Before/copy |
|---:|---:|---:|---:|---:|
| 100 kB | 35.4 µs | 33.8 µs | 1.05 | 1.03 |
| 300 kB | 128 µs | 123 µs | 0.949 | 1.06 |
| 1 MB | 777 µs | 743 µs | 1.03 | 0.981 |
| 4 MB | 3.56 ms | 3.59 ms | 0.998 | 0.989 |
| 20 MB | 22.8 ms | 23.3 ms | 0.964 | 1 |
| 100 MB | 183 ms | 187 ms | 0.987 | 1.01 |

The benchmarks of `ipc-channel`, over six rounds, show one clear cost. Creating a set of receivers takes 2.1 µs instead of 0.74, as it now has a second poll for unfinished messages. Of the other 42, the slowest are sending 512 KiB on a single channel, 258 µs instead of 216, and removing a closed receiver from a set, 6.9 µs instead of 5.6.
