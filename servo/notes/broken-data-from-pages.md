# Broken data from a page's process

With separate processes, pages send images, fonts, canvases and messages to the browser's own process. A page's process can end at any moment. It can also be taken over, and then it can send anything. Neither should end the browser or stop the other pages. This is a side path of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139): its next part [sends long display lists through shared memory](shared-display-lists.md), so receiving it has to be safe first.

[`sealedmemory`](sealed-shared-memory.md) comes first. It keeps a page from making shared memory shorter while the browser reads it. These pending entries follow, in this order:

| Entry | What went wrong | What happens now |
|---|---|---|
| `unmappablememory` | The browser's thread for incoming messages panicked on memory that is larger than its address space. | That memory counts as empty. |
| `receivedmemorylimits` | The browser copied memory of any size, and took it for granted that it fits the image. | Sizes are checked before the copy. |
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

## Unfinished messages

This one needs no attacker. `ipc-channel` sends a message of more than about 200 KB in pieces. All page processes send to the browser through copies of one sender. If a page's process was killed halfway through a long message, the browser closed that channel, and no page could reach it any more.

[`killed-pages.py --send messages`](../bench/killed-pages.py) replaces a frame on another site every 0.7 seconds, while the frame posts texts of 20 MB to its parent. It also kills the processes of frames at random times. Four runs of 60 seconds each:

| | Before | After |
|---|---:|---:|
| Processes killed until all pages stopped | 1, 2, 2, 3 | – |
| Processes killed in the whole run | – | 37, 38, 41, 43 |

Broken messages did more harm:

- A claimed size that is too large to allocate, or smaller than the first piece, made the thread panic that receives messages for all pages. So did a long message without the channel for its other pieces.
- After the first piece, the thread waited for the rest and received nothing else. A sender that stopped there without closing kept it waiting for ever.

Now a set of receivers never waits for a sender. It keeps an unfinished message aside, watches the channel for its other pieces, and goes on. A broken message is dropped.

The first version closed the channel of a broken message, and passed its tests. In the browser that stopped the other pages all the same, as they share the channel.

**What it depends on.** Messages from one sender have to stay in order. A sender only starts the next message once the system has all the pieces of the one before. So before the receiver passes on a message, it looks for the rest of the unfinished ones from the same channel. Any that is still unfinished then is from another sender, and has no order to keep. The same goes for the end of the channel.

**What stays.** Code that receives from a single channel still waits for the other pieces, and gets an error for a broken message. It waits for that one sender anyway.

## What a page that has been taken over can still do

A local build changed what page processes send, for a frame beside a page on another site. That page had to go on. The change to the sender isn't in this repository. These cases ran:

| What the frame sent | Cases | Before the three entries | After |
|---|---:|---|---|
| Shared memory grown to 1 TiB, 64 TiB, 128 TiB or 8 EiB after it was filled, for a canvas, image data, an image, a font, an upload and a display list, and a page without any | 28 | 18 stop the other page or end the browser | All go on |
| Half of the data, for image data, an image, a font, an upload, a display list, WebGL textures and buffers, and WebGPU | 10 | Image data stops the canvas thread of all pages | See WebGL below. The others go on. |
| A font or an image with its contents overwritten, all of them or from byte 300 or 20,000 | 6 | All go on | All go on |
| A message with a size that is too large or too small, without its channel, or that ends or stays halfway | 5 | All stop the other page | All go on |
| A message whose contents can't be read | 1 | Goes on | Goes on |
| 3,000 unfinished messages, with 1 or 64 handles each | 2 | The first one stops the other page | Both go on |

**What can still end the browser, or stop something for all pages:**

- **WebGL data of the wrong size.** That needs an entry of its own.
- **Broken display lists.** WebRender's thread that builds scenes panics on [some of them](shared-display-lists.md).
- **Commands for a canvas that doesn't exist.** The canvas thread panics, judging from the code. It draws the canvases of all pages.
- **Upload messages whose contents can't be read.** The browser's code for request bodies panics on them, judging from the code, in the thread that receives messages for all pages.
- **All of the browser's open files.** A page can use them up with handles, in finished or unfinished messages. Then other pages can't open new channels.

**What only uses up memory:**

- **Large data within the limits**, such as many images of up to 4 GiB, or an upload in many large pieces.
- **Unfinished messages.** Each holds about 200 KB, and up to 64 handles, until its sender ends. Nothing limits their number but the browser's open files. 3,000 of them took the browser from 214 to 806 MB.

A limit on unfinished messages would let one page use it up and stop the long messages of the others, so there is none. All of a page's unfinished messages are dropped as soon as its process ends.

## Checks

Before is `sealedmemory` on the series through `blankframecanvas`.

| Check | Entry | Result |
|---|---|---|
| Tests of `ipc-channel` | `unmappablememory` | All pass. Two are new, and fail with the old assertion. None covers a size that can't be read. |
| Tests of Servo | `receivedmemorylimits` | All pass. The new ones cover the sizes of images, among them sizes whose product overflows, of pictures for a canvas, and the limit itself. The parts for fonts, uploads and `putImageData` were only tried in the browser. |
| Tests of `ipc-channel` | `unfinishedmessages` | All 109 pass, and one is ignored as before. The new tests for messages ran 60 more times without a failure. Without the change, seven of those for broken and unfinished messages fail or hang. The last two weren't run without it. |
| WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom`, 14,356 pages in one process | `unmappablememory` | Five differ once. All of them vary on both builds or pass in every repeat. |
| The same | `receivedmemorylimits` | One differs once, `moveBefore-range-iframe-crash.html`. It varies on both builds. |
| The same | `unfinishedmessages` | One differs once, `scroll-marker-focus-scroll-crash.html`. It passes 12 more times on each build. |
| WPT for images, canvases, fonts and requests, 4,065 pages with separate processes | All three | One differs, `at-font-face-font-matching.html`. It fails 12 of 12 times on each build. |
| `servo_fuzz.py --relayout` with separate processes, 3,600 pages from seed 24000 | Each | The same five fail as before: `edit-24116`, `canvas-24270`, `layout-24297`, `svg-24329` and `canvas-24396`. |
