# WebGL data from pages

A page's process sends its WebGL commands to one thread, which draws for all pages in the browser's own process. OpenGL gets a pointer to the data of a texture, and works out from the size, format and type how much to read. The thread passed these on as the page had sent them. If the page's process sent less data than they say, OpenGL read past the end, and the browser crashed.

Scripts can't do that, as the page's own process checks what they ask for. A process that has been taken over skips those checks. This follows the [entries for other broken data](broken-data-from-pages.md), and is a side path of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). It is the pending entry `webgldatasizes`, after `legacytexels` and `texsuboffset`.

## What the thread checks now

| Command | Check | Otherwise |
|---|---|---|
| Uploads to 2D and 3D textures, whole or in part | The data is as long as the size, format, type and row alignment need. The type for OpenGL is the one that the length was worked out for. | The command is dropped. |
| Uploads from a pixel buffer, and read-backs into one | A buffer is bound. Without one, OpenGL takes the offset for a pointer. OpenGL itself checks the length of the buffer. | The command is dropped. |
| `readPixels` | The format and type are known, and neither side is longer than the largest texture or renderbuffer. | The page gets no answer. |
| `getBufferSubData` | OpenGL has made the range of the buffer readable. | The page gets no answer. |
| `clearBufferfv`, `clearBufferiv` and `clearBufferuiv` | There are four values for a color, and one for depth or stencil. | The command is dropped. |
| `pixelStorei` | Only the four parameters for read-backs in WebGL 2. The others come with each upload. | The command is dropped. |
| Copies to alpha and luminance textures, from `legacytexels` | Neither side is empty, negative or longer than the largest texture or renderbuffer. | OpenGL gets the command as it is, and rejects it. |

All sizes are multiplied and added with checks for overflow. The context goes on after a dropped command.

Two of these also concern pages that did nothing wrong:

- `getBufferSubData` ended the page's script thread if the browser had no answer, for example because OpenGL was out of memory. The page now gets an `OUT_OF_MEMORY` error.
- The browser panicked if a page's process ended after it had announced the data of a buffer, but before it had sent it. The command is now dropped.

Compressed textures needed no change. OpenGL is told how much data there is, and compares that with the size.

**What it depends on.** The length is worked out from the same values that OpenGL gets in the same command. The row alignment is one of them. OpenGL keeps the other parameters for uploads between commands: row length, image height and what to skip. They are zero whenever an upload with data runs, as only uploads from a buffer set them, and set them back. So `pixelStorei` no longer sets them. The sender can't make the data shorter afterwards, because of [`sealedmemory`](sealed-shared-memory.md). It can still change the bytes, which only changes the picture.

Flipping the rows of a 3D texture used to treat all of its images as one. Scripts can't ask for that yet, but the command allows it. Each image is flipped on its own now.

## Tried with wrong commands

A local build changed the commands of a frame, beside a page on another site that kept drawing with WebGL and read the result back. That page had to go on. The change to the sender isn't in this repository.

| Wrong command | Cases | Before | After |
|---|---:|---|---|
| Upload with too large a size, another type, or row lengths set before it | 3 | The browser ends | Goes on |
| Upload whose size overflows, with too many images, or with an alignment of 0 | 3 | Goes on | Goes on |
| Upload from a pixel buffer without one, 2D and 3D | 2 | The browser ends | Goes on |
| `readPixels` into a pixel buffer without one | 1 | The browser ends | Goes on |
| `readPixels` of 20,000 × 20,000 pixels | 1 | Goes on, with 1.7 GB of memory | Goes on, with 235 MB |
| `readPixels` with a size that overflows | 1 | Goes on | Goes on |
| `readPixels` with an unknown format | 1 | The other page stops | Goes on |
| `getBufferSubData` past the end of the buffer | 1 | The browser ends | Goes on |
| `getBufferSubData` of half the address space | 1 | The other page stops | Goes on |
| `clearBufferfv` without values | 1 | The browser ends | Goes on |
| Copy to an alpha texture with a huge or a negative size | 2 | The other page stops | Goes on |

"The other page stops" means that WebGL stops for all pages. The page that sent the wrong command may lose its script thread, when it waits for an answer that doesn't come.

## Checks

Before is the series through `blankframecanvas`, with `legacytexels` and `texsuboffset`.

| Check | Result |
|---|---|
| Unit tests of `servo-webgl` | All 8 pass. The new ones cover the lengths, also of sizes whose product overflows, data that is a byte short, other types, and flipped 3D textures. |
| WebGL pages in WPT, 31 pages | No differences |
| WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom`, 14,356 pages in one process | Five differ once. In 12 repeats on each build, four give the same results. `caption-orthogonal-margin-in-table-block-axis.html` varies on both, with 8 failures before and 9 after. |
| The same, with separate processes | Four differ once. In 12 repeats, three give the same results. `event-listener-not-fully-active-navigated.html` varies on both, with 5 failures before and 3 after. |
| 2,099 Khronos WebGL pages, without most of `deqp` | Two differ once. In 12 repeats, both give the same results on both builds. |
| 97 large `deqp` pages for textures | 94 give the same results. Three ran out of time once, after only. |
| `servo_fuzz.py --relayout`, 300 pages of each of the nine kinds from seed 26000 | The same six fail on both builds: `idb-26025`, `layout-26083`, `svg-26104`, `svg-26195`, `canvas-26270` and `dom-26287`. |

The three `deqp` pages have over a million subtests each, and take 45 to 57 seconds of the 60 they get. With more time they pass four times out of four on each build:

| Page | Before | After |
|---|---:|---:|
| `basic_teximage3d_2d_array_02.html` | 53.9–57 s | 54.8–57.1 s |
| `teximage2d_pbo_cube_01.html` | 44.7–48.6 s | 45–46.7 s |
| `texstorage2d_format_cube_01.html` | 51.8–56.6 s | 51.8–53.1 s |

## Timings

Medians over 16 rounds on a 4-core Linux container, with [`inv-webgl.html`](../bench/compare/pages/inv-webgl.html). The last column compares the build before with a copy of itself, to show what differs by chance. The [results](../bench/compare/webgldatasizes) have every round.

| Work | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| Texture, 2048 × 2048, RGBA | 19 ms | 18.8 ms | 1.01 (0.959–1.03) | 0.998 |
| The same, RGB | 20.8 ms | 20.5 ms | 1 (0.952–1.08) | 0.991 |
| The same, 4 bits each | 8.76 ms | 8.95 ms | 0.994 (0.939–1.05) | 1 |
| The same, RGBA, rows flipped | 31.1 ms | 30.4 ms | 0.991 (0.971–1.05) | 1.02 |
| Also multiplied by alpha | 46.3 ms | 46.2 ms | 1.02 (0.96–1.06) | 1.03 |
| 5,000 updates of 4 × 4 pixels | 140 ms | 143 ms | 0.967 (0.951–1.01) | 0.977 |
| 3D texture, 128 × 128 × 128 | 9.53 ms | 9.78 ms | 0.978 (0.937–1) | 0.965 |
| Buffer, 16 MB | 18.9 ms | 19.2 ms | 1 (0.938–1.03) | 1 |
| 5,000 buffer updates of 64 bytes | 162 ms | 168 ms | 0.983 (0.935–1.01) | 1 |
| `getBufferSubData`, 16 MB | 18.1 ms | 17.8 ms | 1.02 (0.975–1.07) | 1.03 |
| 100 × `readPixels`, 300 × 200 | 59.1 ms | 59.4 ms | 1 (0.958–1.05) | 1 |
| 1,000 × `readPixels`, one pixel | 118 ms | 124 ms | 0.962 (0.943–1.09) | 1.01 |

An earlier run of 12 rounds had `readPixels` of 300 × 200 pixels 4% slower. That didn't show up again.

Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 1.007, and 0.988 with the copy.
