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

## When a page ends before its answer

This is the pending entry `webglanswers`, after `webgldatasizes`. It needs no attacker.

A page waits for the answer to calls such as `readPixels`, `getError` or `getParameter`. If its process ended in the meantime, for example because the system was out of memory, the answer couldn't be sent. The WebGL thread took that for a fault of its own and panicked. From then on no page had WebGL, and a page that asked for it lost its script thread.

The thread now drops an answer that nobody waits for. That goes for all 77 places that send one. Nothing else reads these answers, so nothing depends on whether they arrived.

[`killed-pages.py --send webgl`](../bench/killed-pages.py) replaces a frame on another site every 0.7 seconds, while the frame reads back a canvas of 2,000 × 2,000 pixels. It also kills the processes of frames at random times. Four runs of 60 seconds each, with seeds 4 to 7:

| | Before | After |
|---|---|---|
| Runs in which WebGL stopped for all pages | 4 of 4 | 0 of 4 |
| Processes killed in the whole run | 7 to 15 | 25 to 30 |
| Most memory of all processes | 602 to 751 MB | 2,977 to 3,335 MB |

**What stays.** The browser needs more memory after than before, as WebGL goes on. It seems to keep the canvases of killed processes, because only the page itself asks to remove them, judging from the code.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, in one process | Four differ once. In 12 repeats on each build they give the same results. |
| The same, with separate processes | Five differ once. In 12 repeats, three give the same results. `inline-block-baseline-with-block-in-inline-001.html` fails 11 times before and 12 after. `caption-orthogonal-margin-in-table-block-axis.html` varies on both, with 5 failures before and 9 after. In the 12 repeats for `webgldatasizes`, the build that is before here had 9 failures with it in one process. |
| 2,099 Khronos WebGL pages, without most of `deqp` | No differences |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | The same four fail on both builds: `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287`. `idb-26025` and `svg-26104` failed before and passed after. In five smaller runs on each build, `idb-26025` failed once before and never after, and `svg-26104` twice before and once after, so both vary. |

Medians over 12 rounds. Before has `webgldatasizes`. The [results](../bench/compare/webglanswers) have every round.

| Work | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| Texture, 2048 × 2048, RGBA | 16.9 ms | 16.8 ms | 1.01 (0.977–1.06) | 1.01 |
| The same, RGB | 17.9 ms | 17.6 ms | 1.03 (0.993–1.07) | 1.02 |
| The same, 4 bits each | 7.95 ms | 7.91 ms | 1.03 (0.936–1.07) | 1.04 |
| The same, RGBA, rows flipped | 26.5 ms | 26.9 ms | 0.99 (0.974–1.03) | 0.983 |
| Also multiplied by alpha | 42 ms | 41.8 ms | 1.01 (0.981–1.01) | 0.996 |
| 5,000 updates of 4 × 4 pixels | 136 ms | 134 ms | 1.01 (0.994–1.04) | 1.01 |
| 3D texture, 128 × 128 × 128 | 8.98 ms | 8.93 ms | 1 (0.959–1.02) | 0.983 |
| Buffer, 16 MB | 17.4 ms | 17.4 ms | 1.02 (0.974–1.05) | 0.999 |
| 5,000 buffer updates of 64 bytes | 153 ms | 154 ms | 0.973 (0.951–0.995) | 0.984 |
| `getBufferSubData`, 16 MB | 16.2 ms | 16.4 ms | 0.988 (0.943–1.03) | 0.989 |
| 100 × `readPixels`, 300 × 200 | 50.9 ms | 52.5 ms | 1.01 (0.905–1.1) | 1.01 |
| 1,000 × `readPixels`, one pixel | 94.7 ms | 93.9 ms | 1.01 (0.901–1.05) | 0.951 |

5,000 buffer updates look about 3% slower here. Over 12 more rounds, with fresh copies of both builds, they are at 0.998 (0.959–1.07). The first run also had 18 MB more memory after. With the fresh copies it is 322 MB, against 329 before, so that was chance too.

Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 1.002, and 0.991 with the copy.

## Names with a NUL

This is the pending entry `webglnames`, after `webglanswers`. Any page could do this, where WebGL 2 is on. It is off by default in Servo, and on with the experimental features.

OpenGL takes names as C strings, which end at the first NUL character. The library for the calls panics on a name with a NUL inside. The page's own process rejected such names for six calls, but not for `transformFeedbackVaryings`. One call then stopped the thread that draws WebGL for all pages.

`transformFeedbackVaryings` now gives an `INVALID_VALUE` error if a name has a character that GLSL doesn't have. That is the check that the other calls use, but for its limit on the length and on the start of the name. The thread also cuts all names at the first NUL, as a page that has been taken over skips the first check.

The patch adds `transform-feedback-varying-names.html` to Servo's own tests, and a unit test for the thread. The page fails before and passes after. `bindAttribLocation`, `getAttribLocation`, `getUniformLocation`, `getUniformIndices`, `getUniformBlockIndex` and `getFragDataLocation` already gave the error, and a NUL in the source of a shader did no harm.

| Check | Result |
|---|---|
| Unit tests of `servo-webgl` | All 9 pass |
| WPT on the same 14,356 pages, in one process | Three differ once. In 12 repeats on each build they give the same results. |
| The same, with separate processes | Three differ once. In 12 repeats, two give the same results. `caption-orthogonal-margin-in-table-block-axis.html` fails once before and never after. |
| 2,099 Khronos WebGL pages, without most of `deqp` | Four differ once. In 12 repeats all four pass on both builds. One ran right after `too-small-buffers.html`, whose last draw has over four billion points and keeps the WebGL thread busy for minutes. With `context-lost-restored.html` the browser ended, which [`busycanvases`](#a-canvas-that-is-removed-as-it-is-drawn) fixes. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | The same four fail on both builds: `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287`. |

Medians over 12 rounds. Before has `webglanswers`. The [results](../bench/compare/webglnames) have every round.

| Work | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| Texture, 2048 × 2048, RGBA | 17.6 ms | 16.9 ms | 1.03 (1.01–1.04) | 0.993 |
| The same, RGB | 18.5 ms | 18 ms | 1.04 (0.983–1.07) | 1.02 |
| The same, 4 bits each | 8.07 ms | 8 ms | 1 (0.968–1.02) | 0.971 |
| The same, RGBA, rows flipped | 27.8 ms | 27.4 ms | 1.02 (1.01–1.04) | 1.02 |
| Also multiplied by alpha | 43.5 ms | 43.5 ms | 1 (0.981–1.05) | 1 |
| 5,000 updates of 4 × 4 pixels | 136 ms | 135 ms | 1.01 (0.984–1.02) | 1 |
| 3D texture, 128 × 128 × 128 | 9.03 ms | 8.95 ms | 1.02 (0.956–1.05) | 0.988 |
| Buffer, 16 MB | 18 ms | 17.7 ms | 1.03 (0.984–1.06) | 0.977 |
| 5,000 buffer updates of 64 bytes | 155 ms | 159 ms | 0.988 (0.98–0.997) | 0.988 |
| `getBufferSubData`, 16 MB | 16.9 ms | 17 ms | 0.989 (0.965–1.04) | 0.982 |
| 100 × `readPixels`, 300 × 200 | 51.8 ms | 51.1 ms | 1.02 (0.923–1.06) | 1.07 |
| 1,000 × `readPixels`, one pixel | 94.5 ms | 94 ms | 1.02 (0.968–1.06) | 1 |

5,000 buffer updates look about 1% slower here, and the build seemed to use 13 MB more memory. Over 12 more rounds, with fresh copies of both builds, the updates are at 1.00 (0.985–1.03), and both builds use 324 MB. In those rounds the texture with 4 bits each is at 0.961 (0.936–0.989), and the copy of the old build at 0.978. It was at 1.00 in the first ones.

Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 1.004, and 1.012 with the copy.

## A canvas that is removed as it is drawn

This is the pending entry `busycanvases`, after `failedstarts`. Any page could do this without meaning to. Servo at the pin has the same code.

WebRender takes the surface of a canvas while it draws, and gives it back afterwards. A map says which contexts are being drawn, so that the WebGL thread doesn't destroy them. The thread looked into the map, unlocked it, and destroyed the surfaces of the context a little later. If WebRender took a surface in between, there was nowhere to give it back to. The browser panicked on that, on its main thread, and ended.

The WebGL thread now keeps the map locked from the check until the surfaces are gone. WebRender keeps it locked from the entry in the map until it has the surface. So it either has the surface before the check, and the thread waits until it's back, or it finds none and draws nothing.

[`removed-webgl-canvases.html`](../bench/removed-webgl-canvases.html) removes a frame that draws a WebGL canvas every 150 ms. Eight runs of up to 60 seconds each:

| | Before | After |
|---|---|---|
| The browser ended | 8 times, after 1 to 14 seconds | Never |

**What holding the lock can hold up.** I read the code for this:

- While the WebGL thread holds the map, it sends the request to delete the image, makes the context current, destroys its WebXR layers and destroys its surfaces. It doesn't wait for another thread, and doesn't lock the map again.
- While WebRender holds it, it only takes the surface. It never waits for the WebGL thread there.
- Both lock the map first, and the surfaces after that.

A local build measured the locks in one run of that page over 60 seconds, which removed 365 contexts and started to draw canvases 38,316 times. The thread held the map for 0.1 ms in the median, and for 2.4 ms at most. Drawing waited for it for 11 ms in the whole minute, and for 2.2 ms at most.

With 60 canvases that draw in every frame, a frame takes the same time: 16.5 ms before and 16.6 ms after, in the median of ten runs of [`many-webgl-canvases.html`](../bench/many-webgl-canvases.html).

These numbers are from software rendering. A graphics card's driver may take longer to destroy a surface.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, with separate processes | Six differ once. In 12 repeats on each build, none is clearly worse: `event-listener-not-fully-active-navigated.html` fails 3 times before and 5 after, and the others that fail do so about as often on both. |
| The same in one process, earlier build | Five differ once. In 12 repeats, four give the same results, and `caption-orthogonal-margin-in-table-block-axis.html` fails 11 times before and 12 after. |
| 2,099 Khronos WebGL pages, without most of `deqp`, earlier build | Four differ once. In 12 repeats all four pass on both builds. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000, earlier build | The same four fail on both builds: `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287`. |

The earlier build has the same change, on an earlier version of `failedstarts`. The repeats and the 60 canvases ran on the final one, the 60-second runs and the timings below on the earlier one.

Medians over 12 rounds. The [results](../bench/compare/busycanvases) have every round and the other sizes.

| Work | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| Texture, 2048 × 2048, RGBA | 15.7 ms | 15.9 ms | 0.997 (0.972–1.03) | 1.03 |
| The same, RGB | 16.9 ms | 17.1 ms | 0.994 (0.975–1.04) | 1.03 |
| 5,000 updates of 4 × 4 pixels | 128 ms | 130 ms | 0.987 (0.964–1) | 1.02 |
| Buffer, 16 MB | 16 ms | 15.9 ms | 1.01 (0.981–1.06) | 0.99 |
| 5,000 buffer updates of 64 bytes | 151 ms | 148 ms | 0.999 (0.986–1.04) | 1.01 |
| 100 × `readPixels`, 300 × 200 | 36.4 ms | 34.4 ms | 1.05 (0.983–1.12) | 1.02 |
| 1,000 × `readPixels`, one pixel | 86.2 ms | 86.5 ms | 0.992 (0.979–1.04) | 1.02 |

Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 0.998, and 0.996 with a copy of the old build.

## Draws and uniforms

This is the pending entry `webgldraws`, after `busycanvases`. Scripts can't do any of this, as the page's own process checks it. A process that has been taken over skips those checks.

| Command | Check | Otherwise |
|---|---|---|
| All draws | Every attribute that is enabled has a buffer. Without one, OpenGL takes the offset for a pointer. | Nothing is drawn. |
| Draws with indices | The indices are in the bound buffer. Without one, OpenGL takes the offset for a pointer. | Nothing is drawn. |
| Reads of a uniform | There is always room for 16 values, the most that a type has. OpenGL writes all values of the uniform, but the page says how many it wants. | The page gets as many as it asked for. |
| Binding a vertex array | It exists | The command is dropped. |

WebGL has the same rule for attributes: a draw with one that is enabled and has no buffer is an error, also if the program doesn't use it.

**What it depends on.** Asking OpenGL about every attribute for each draw would be slow. The thread keeps a bit for each attribute of each vertex array, which says that it is enabled without a buffer. These are all the commands that can change it:

- Enabling or disabling an attribute, and the three commands that set its buffer. The thread asks OpenGL about that attribute again.
- Deleting a buffer. The bound vertex array loses it, so the thread asks about all of its attributes. Other vertex arrays keep a deleted buffer, and OpenGL keeps its data for them.
- Creating, binding and deleting a vertex array. Each has its own bits. Deleting the bound one leaves the one that OpenGL has from the start.

Whether the indices fit is asked for each draw, as any command that binds or fills a buffer can change it.

A local build sent the wrong commands from a frame, beside a page on another site that kept drawing. The change to the sender isn't in this repository. Each ran with WebGL 1 and WebGL 2, with the same results:

| Wrong command | Before | After |
|---|---|---|
| Draw with an attribute that has no buffer | The browser ends | Goes on |
| The same with a vertex array that was deleted and bound again | The browser ends | Goes on |
| Draw with indices and no buffer for them | The browser ends | Goes on |
| Draw with indices far behind the end of the buffer | Goes on | Goes on |
| Read one value of a 4 × 4 matrix | Goes on | Goes on |

The last two had no effect that showed here. The last one did write past the end of the value.

The patch adds `vertex-attributes-without-buffers.html` to Servo's own tests. It draws after each of the changes that the bits depend on. The builds before and after both give the right results.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, in one process, against the earlier build for `busycanvases` | Three differ once. In 12 repeats against the final one, two give the same results. `caption-orthogonal-margin-in-table-block-axis.html` varies on both, with 10 failures before and 7 after. |
| The same, with separate processes | Five differ once. In 12 repeats all give the same results. |
| 2,099 Khronos WebGL pages, without most of `deqp`, against the earlier build | One differs: `triangle.html` crashed before and passes after. On its own it passes three times out of three on both builds. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287` fail on both builds. `idb-26025` failed after and not before. It varies: in further runs it failed on this build, on the one before and on an older one. |

`idb-26025` is a layout that is wrong after a change, on some runs. It isn't explained yet.

Medians for 20,000 small draws, over 24 rounds, with [`many-webgl-draws.html`](../bench/many-webgl-draws.html):

| Work | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| `drawArrays` | 110 ms | 112 ms | 0.976 (0.945–1.04) | 0.986 |
| `drawElements` | 108 ms | 110 ms | 0.997 (0.978–1.02) | 0.975 |
| Another vertex array for each draw | 212 ms | 215 ms | 1 (0.951–1.04) | 1 |
| Three attributes set for each draw | 691 ms | 702 ms | 0.978 (0.952–1.02) | 1 |

Setting attributes for each draw may cost about 2% more, which is within what differs by chance.

Uploads and read-backs over 12 rounds don't change measurably. The [results](../bench/compare/webgldraws) have every round. Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 1.009, and 1.001 with a copy of the old build.

## Sizes and offsets

This is the pending entry `webglbuffersizes`, after `webgldraws`. The OpenGL bindings that Servo uses take sizes and offsets in buffers as signed 32-bit numbers. Servo cut larger ones to that, so that OpenGL got another number than the page had sent.

| Command | Now |
|---|---|
| `bufferData` | Above 2,147,483,644 bytes, the page gets an `OUT_OF_MEMORY` error and the buffer keeps its contents. Before, the browser tried to make it. |
| `vertexAttribPointer`, `vertexAttribIPointer` | Offsets up to the largest buffer size go to OpenGL as they are. Larger ones go as that size. |
| `getVertexAttribOffset` | Gives the offset that the page had set. It was cut to 32 bits. |
| `drawArrays` | The check that all vertices are in the buffer uses the whole offset. That was cut, too. |
| `bufferSubData`, `copyBufferSubData` | Script already checks these against the size of the buffer. The WebGL thread now also drops what doesn't fit into 32 bits. |
| `bindBufferRange` | A larger size goes as the largest one. A range with a larger offset has nothing in it, so nothing is bound. |

No buffer has anything at 2,147,483,644 bytes or later, so all offsets from there on mean the same: the draw reads nothing that is in the buffer. The limit is a multiple of four, as offsets have to be a multiple of the size of their type. OpenGL lets any allocation fail, so this limit doesn't depart from what WebGL asks for.

**What it depends on.** Script and the WebGL thread both refuse larger buffers, and that is the only way to make or grow one. The limit is one constant that both use.

The patch adds `large-buffer-offsets.html` to Servo's own tests, with offsets and sizes from just below the limit to 2⁴⁰. The build before gives 3 of its 7 results, and the one after all.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, in one process, against the build for `webgldraws` | Four differ once. In 12 repeats on each build, none fails more often after. |
| The same, with separate processes | Five differ once. In 12 repeats on each build, none fails more often after. |
| 2,099 Khronos WebGL pages, without most of `deqp` | Two differ: in each run one page crashed, but not the same one. On their own, both pass three times out of three on both builds. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287` fail on both builds. `layout-26295` failed after and not before. It varies: it fails in 3 of 10 further runs on each. |

`layout-26295` is an image that keeps an old position after a change, on some runs. It isn't explained yet.

Medians for 20,000 small draws, over 24 rounds, with [`many-webgl-draws.html`](../bench/many-webgl-draws.html):

| Work | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| `drawArrays` | 111.8 ms | 112.3 ms | 0.992 (0.976–1.01) | 1.04 |
| `drawElements` | 107.9 ms | 106.1 ms | 1.01 (0.996–1.07) | 1.02 |
| Another vertex array for each draw | 209.1 ms | 209.9 ms | 0.981 (0.944–1.06) | 1.01 |
| Three attributes set for each draw | 671.6 ms | 676.7 ms | 0.982 (0.968–1) | 0.994 |

Uploads and read-backs over 12 rounds don't change measurably. The [results](../bench/compare/webglbuffersizes) have every round. Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 0.992, and 0.988 with a copy of the old build.

## Robust contexts

This is the pending entry `robustwebgl`, after `webglbuffersizes`. A graphics driver can offer robust buffer access. A draw in such a context never reads memory outside the buffers it uses. Servo never asked for it.

- **surfman:** the patch adds a flag for the attributes of a context. With it, surfman asks the driver for a robust context. If the driver refuses, it makes the same context without.
- **Reading it back:** a driver can take the request and still not give robust access. So surfman asks the new context, and its attributes only have the flag if it says so.
- **Servo:** all WebGL contexts ask for it, and nothing else in Servo does. If one doesn't get it, Servo logs a warning, once per process.

A robust context can report a reset of the GPU in another way. surfman asks for none of these reports, so a lost context works as before.

The patch is for surfman 0.14.0, which is the first patched source from that repository. Its own tests give the same results with and without the patch: 13 pass, and 13 need a Wayland display that this machine doesn't have.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, in one process, against the build for `webglbuffersizes` | Four differ once. In 12 repeats on each build, none fails more often after. |
| The same, with separate processes | Six differ once. In 12 repeats on each build, one fails more often after: `event-listener-not-fully-active-navigated.html`, with 2 failures and none before. In 24 further runs it fails 5 times before and 6 after. It has no canvas, and varied on older builds too. |
| 2,099 Khronos WebGL pages, without most of `deqp` | Two differ: in each run one page crashed, but not the same one. That crash moves between a few pages on earlier builds too. |
| Servo's own WebGL pages | The same results |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287` fail on both builds, and no others. |

These ran with Mesa's software renderer, which gives robust access when it is asked for. What it costs on a GPU isn't measured here.

Medians for 20,000 small draws over 16 rounds, with [`many-webgl-draws.html`](../bench/many-webgl-draws.html), and for single draws with indices over 12 rounds, with [`changed-webgl-indices.html`](../bench/changed-webgl-indices.html):

| Work | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| `drawArrays` | 112.4 ms | 111.9 ms | 0.999 (0.968–1.03) | 1 |
| `drawElements` | 108.2 ms | 109.9 ms | 0.964 (0.938–1.01) | 0.98 |
| Another vertex array for each draw | 209.9 ms | 202.9 ms | 1.02 (0.975–1.07) | 0.973 |
| Three attributes set for each draw | 697.6 ms | 670 ms | 1.03 (0.998–1.08) | 1.02 |
| 600 indices, the same each time | 0.0071 ms | 0.0073 ms | 0.98 (0.969–0.991) | 1 |
| 60,000 indices, the same each time | 0.298 ms | 0.298 ms | 0.999 (0.994–1) | 0.996 |
| 60,000 indices, all changed | 0.365 ms | 0.365 ms | 1 (0.983–1.02) | 1.03 |
| 3,000,000 indices, the same each time | 14.7 ms | 14.7 ms | 1.02 (0.99–1.06) | 1 |
| 3,000,000 indices, all changed | 17.4 ms | 17.4 ms | 1.02 (0.996–1.03) | 1 |

A draw with 600 indices costs about 2% more. Uploads and read-backs over 12 rounds don't change measurably. The [results](../bench/compare/robustwebgl) have every round. Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 1, and so is the one with a copy of the old build.

## Primitive restart

This is the pending entry `webglrestart`, after `robustwebgl`. In WebGL 2, the largest value of an index type is not a vertex. It ends a strip, a fan or a loop, and starts the next one. WebGL 1 doesn't have this, so there it is an index like any other.

Servo never turned it on, and OpenGL has it off by default. Two strips in one draw were joined through whatever vertex had that number.

| OpenGL | Now, for WebGL 2 |
|---|---|
| OpenGL ES 3, OpenGL 4.3 and later, or with `GL_ARB_ES3_compatibility` | `GL_PRIMITIVE_RESTART_FIXED_INDEX` is on from the start. |
| Others | `GL_PRIMITIVE_RESTART` is on for each draw with indices, with the value for their type. |

**What it depends on.** Pages can't change either state. The value depends only on the type that the draw itself has. `drawArrays()` has no indices, so the second way turns it off again after each draw.

The patch adds `primitive-restart.html` to Servo's own tests, with strips and points for all three types, in both versions of WebGL. The build before gives 2 of its 10 results, and the one after all, in either of the two ways. Mesa took the second one with `MESA_GL_VERSION_OVERRIDE=4.1` and that extension turned off.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, with separate processes, against the build for `robustwebgl` | Seven differ once. In 12 repeats on each build, one fails more often after: `event-listener-not-fully-active-navigated.html`, with 2 failures before and 4 after. In 24 further runs it fails 6 times on each. `out-of-flow-in-inline-content-intrinsic-size-001.html` ended with an error in the run for `robustwebgl`, as WebDriver no longer found the window of the test. It passes in this run, and in all 12 repeats on each build. |
| 2,099 Khronos WebGL pages, without most of `deqp` | Two differ: in each run one page crashed, but not the same one. |
| Servo's own WebGL pages | The new page differs, and no other. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287` fail on both builds, and no others. |

**Draws with many indices are slower with Mesa's software renderer.** With primitive restart on, it compares every index with the restart value on the CPU, and splits the draw there (`prim_restart_loop` in `draw_pt.c` of Mesa 25.2.8). A GPU usually does this in hardware. That wasn't measured. Medians for one draw over 12 rounds, with [`changed-webgl-indices.html`](../bench/changed-webgl-indices.html). The last column compares an older build with a copy of itself:

| Indices | Before | After | Before/after (95% interval) | Old/copy |
|---|---:|---:|---|---:|
| 600, the same each time | 0.0073 ms | 0.0078 ms | 0.93 (0.913–0.95) | 1 |
| 600, all changed | 0.0363 ms | 0.0369 ms | 0.991 (0.953–1.01) | 1 |
| 60,000, the same each time | 0.298 ms | 0.353 ms | 0.846 (0.829–0.852) | 0.996 |
| 60,000, all changed | 0.365 ms | 0.428 ms | 0.838 (0.815–0.865) | 1.03 |
| 3,000,000, the same each time | 14.7 ms | 18.2 ms | 0.81 (0.775–0.824) | 1 |
| 3,000,000, all changed | 17.4 ms | 20.7 ms | 0.832 (0.81–0.851) | 1 |

So these draws take 17–24% longer from 60,000 indices on, and up to 8% with 600. WebGL 2 asks for this.

20,000 small draws over 16 rounds, and uploads and read-backs over 12, don't get measurably slower. The [results](../bench/compare/webglrestart) have every round. Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 0.992, and 1 for an older build against a copy of itself.

## Checked draws

This is the pending entry `webgldrawchecks`, after `webglrestart`. If a context has no robust buffer access, the WebGL thread now checks each draw itself. It skips a draw that would read outside of its buffers. In a context with robust access, nothing changes.

| What | How it is checked |
|---|---|
| Vertices | Each enabled attribute that the program uses has to have all of them in its buffer, from its offset and with its stride. |
| Instances | The same, for attributes with a divisor. |
| Indices | All have to be in the index buffer, and the largest one has to be a vertex that all attributes have. In WebGL 2, the value for primitive restart doesn't count. |
| Pointers and bindings | A pointer that OpenGL would refuse is not passed on, so the check never knows another state than OpenGL has. The same goes for using a buffer for both indices and other data, which WebGL doesn't allow. |

**Copies of the indices.** Reading an index buffer back would wait for the GPU, so the check keeps a copy of each one. It also keeps the largest index of up to 4,096 ranges per buffer. A scene with 1 million triangles has 3 million indices, so its copy takes 12 MB if they have 32 bits each. The copy goes away with its buffer, or with its context.

**What it depends on.** These change what a draw reads:

- `bufferData()`, `bufferSubData()` and `copyBufferSubData()`. The copy and the ranges that are kept change with them. After `bufferData()`, OpenGL is asked for the size, as it can fail.
- Binding and deleting buffers. A vertex array that isn't bound keeps a buffer that gets deleted.
- Vertex arrays, with their pointers, divisors and enabled attributes.
- Linking, using and deleting programs. A program in use keeps working if it fails to link again.

**Errors.** WebGL lets such a draw either read something harmless or give an `INVALID_OPERATION` error. A draw that is skipped gives the error. Only the WebGL thread knows about it, so `getError()` has to ask it and wait for the answer. It only does so in contexts with the check, and only if there was a draw since the last answer. Errors that script found itself still come first.

`dom_webgl_robust_access_enabled` is on by default. Without it, Servo doesn't ask for robust access, so the check runs with any driver.

The patch adds `checked-draws.html` to Servo's own tests, which runs without robust access.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, with separate processes, against the build for `webglrestart` | Two differ once. In 12 repeats on each build, `event-listener-not-fully-active-navigated.html` fails 4 times both before and after, and `moveBefore-iframe-crash.html` never fails. |
| 2,099 Khronos WebGL pages, without most of `deqp` | Two differ. In each run one page crashed, but not the same one. Earlier builds have this too. |
| The same, with the check for all contexts | Four differ. `angle-instanced-arrays-out-of-bounds.html` passes seven tests that it failed before. `too-small-buffers.html` has one draw of 4 billion points. Its `getError()` now waits for that, for longer than the page may take with a software renderer. `uninitialized-test-2.html` timed out, but takes 9.5 to 10 s of its 10 s on earlier builds too. The other is the crash from before. |
| Servo's own WebGL pages, with and without the check | The new page differs, and no other. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287` fail on both builds, and no others. |

**What the check costs, in contexts that need it.** Medians against the build before, over 16 rounds for the small draws, 12 for the indices and 7 for `getError()`:

| Work | Before | With the check | Before/after (95% interval) |
|---|---:|---:|---|
| 20,000 small draws, `drawArrays` | 111 ms | 111 ms | 1.01 (0.949–1.04) |
| 20,000 small draws, `drawElements` | 107 ms | 109 ms | 0.97 (0.923–1.05) |
| The same, with three attributes set for each | 691 ms | 693 ms | 0.997 (0.951–1.03) |
| 5,000 small draws, each followed by `getError()` | 40 ms | 341 ms | 0.114 (0.105–0.122) |
| 60,000 indices, the same each time | 0.358 ms | 0.359 ms | 1.01 (0.99–1.04) |
| 60,000 indices, all changed each time | 0.434 ms | 0.445 ms | 0.96 (0.931–0.993) |
| 3,000,000 indices, the same each time | 18.5 ms | 18.4 ms | 1.02 (0.991–1.05) |
| 3,000,000 indices, all changed each time | 21.8 ms | 23.6 ms | 0.923 (0.905–0.948) |
| Memory for 64 index buffers of 4 MiB | 440 MB | 691 MB | |

The largest cost in time is `getError()`, at about 0.06 ms for each call that follows a draw. It used to answer without asking the WebGL thread. The copies take as much memory as the index buffers.

**In contexts with robust access,** the same draws, uploads, read-backs and memory don't change measurably. Two uploads look slower. 5,000 small `bufferSubData()` calls take about 2.5% longer, but so they do in a copy of the build before. An RGB texture takes 18 ms instead of 17.5, and nothing in the patch explains that. The [results](../bench/compare/webgldrawchecks) have every round. Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 0.992, and 0.999 for a copy of the build before.

## Uniform buffers

This is the pending entry `uniformranges`, after `webgldrawchecks`. A uniform block reads its values from a buffer, or from a range of one. WebGL 2 asks for an `INVALID_OPERATION` error if a block isn't all there.

| Case | Before | Now |
|---|---|---|
| Which binding a block reads | Taken from the list of uniforms, at the number of the binding. Often no binding was checked. | Kept with the block. Linking sets it back to 0, as in OpenGL. |
| A range that starts later than its length | Refused, though it is valid | Drawn |
| A range that ends after the buffer | Not checked | The block has to be in the part that is in the buffer. |
| A buffer that gets smaller after its range was bound | Not checked | Checked for each draw |
| After the error | The draw went on. | Nothing is drawn. |

Without robust buffer access, the WebGL thread checks the same for itself, with the state that OpenGL has.

**What it depends on.** The size of the buffer, the range, the binding of each block and the program. The check reads all of them for each draw and keeps no result, so there is nothing to clear.

The patch adds `uniform-buffer-ranges.html` to Servo's own tests, with all five ways to draw. The build before gives none of its 4 results, and the one after all.

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, with separate processes, against the build for `webgldrawchecks` | Four differ once. In 12 repeats on each build, one fails more often after: `caption-orthogonal-margin-in-table-block-axis.html`, with 4 failures before and 6 after. The build for `webglrestart` fails it 7 times. |
| 2,099 Khronos WebGL pages, without most of `deqp` | `large-uniform-buffers.html` passes a test that it failed before. Three others differ. Two are the page that crashed in each run, which isn't the same one. `uninitialized-test-2.html` timed out, but takes 9.5 to 10 s of its 10 s on earlier builds too. |
| The same, with the thread's check for all contexts | The same page passes. Nothing else differs from the build before with its check, apart from `uninitialized-test-2.html`, which now passed. |
| Servo's own WebGL pages, with and without the thread's check | The new page differs, and no other. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287` fail on both builds. `idb-26025` failed only after. It has no canvas, and failed now and then on every build: an image failed to load between the two layouts that the script compares. |

Medians over 16 rounds. [`many-uniform-block-draws.html`](../bench/many-uniform-block-draws.html) makes small draws that read a uniform block, and [`many-webgl-draws.html`](../bench/many-webgl-draws.html) 20,000 without one:

| Work | Before | After | Before/after (95% interval) |
|---|---:|---:|---|
| The same block for each draw | 117 ms | 114 ms | 1.03 (1–1.07) |
| Another range for each draw | 218 ms | 202 ms | 1.02 (0.97–1.12) |
| `drawArrays` | 113 ms | 112 ms | 1.01 (0.959–1.03) |
| `drawElements` | 107 ms | 110 ms | 0.974 (0.955–1.01) |
| `drawArrays`, with another vertex array for each | 200 ms | 202 ms | 1 (0.949–1.07) |

With the thread's check, draws that read the same block each time take about 3% longer: 116 ms instead of 113, or 0.968 (0.929–0.985). The others don't change measurably, and neither do uploads and read-backs. The [results](../bench/compare/uniformranges) have every round. Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 1, and 0.999 for an older build against a copy of itself.

## Canvases of ended processes

This is the pending entry `endedcanvases`, after `uniformranges`. The browser's process keeps the contents of all canvases, for 2D and WebGL. A page asks it to delete them, which it can't do if its process crashed or was killed. They stayed until the browser closed, with their buffers and textures.

Each canvas now belongs to the process that asked for it. When the constellation finds that a process has ended, it tells both canvas threads, and they delete what belonged to it.

**The order of messages:**

- **WebGL** has one channel. The process is gone before the message is sent, so everything that it sent comes first.
- **2D canvases** get their commands on one channel, and requests for new ones on another. A command for a canvas that is gone is dropped. If a canvas was made for a process that can't get the answer any more, it is deleted at once.
- **A frame that waits for a canvas** doesn't wait for one that is deleted.
- **A WebGL canvas that WebRender is still using** is deleted as soon as it is done, as for any other canvas.

With one process for everything, no process ends before the browser does, so nothing changes.

**With `--sandbox` on Linux,** a page's process has its own numbering for processes. Its id then doesn't match the one that the browser knows, so its canvases stay, as before. That mode shows no page at all on the machine used here, with or without this patch, so it isn't tested.

[`ended-canvases.py`](../bench/ended-canvases.py) opens 40 pages in a row, each with a process of its own and a large canvas. It either kills the process or removes the frame. This is what the browser keeps for each of the last 29:

| Page | Before | After |
|---|---:|---:|
| Killed, with a WebGL canvas | 76.7 MB | 0.1 MB |
| Killed, with a 2D canvas | 31.6 MB | 0 MB |
| Killed, without a canvas | 0.1 MB | 0 MB |
| Removed, with a WebGL canvas | 0.6 MB | 0.1 MB |
| Removed, with a 2D canvas | 0 MB | 0 MB |

One open file stays for each killed process, before and after, even without a canvas. This patch doesn't change that. The next entry, [`endedreporters`](multiprocess.md#memory-reports-after-a-crash), closes it.

| Check | Result |
|---|---|
| Processes killed at random while they draw and make canvases, for 60 s from each of three seeds | The browser keeps going and shows the next page, before and after. All processes together had up to 3,230 MB before and 640 MB after. |
| WPT on the same 14,356 pages, against the build for `uniformranges` | Five differ once with separate processes, and four in one process. In 12 repeats on each build, one fails more often after: `event-listener-not-fully-active-navigated.html`, with 3 failures before and 5 after. It fails 4 times on each of the two builds before those, and has no canvas. |
| 2,099 Khronos WebGL pages, without most of `deqp` | The same as before, apart from the one page that crashes in each run, which isn't the same one. |
| Servo's own WebGL pages | No differences. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287` fail on both builds, and no others after. |

Small draws, uploads, read-backs and large index buffers don't change measurably. The [results](../bench/compare/endedcanvases) have every round. Speedometer 3 ran for five rounds, over 32 suites. The geometric mean of before/after is 0.985, and 0.999 for an older build against a copy of itself. It hardly uses canvases, and nothing else in the patch runs unless a process ends.

## Together with uploads from a buffer

`texsubbuffer` was made by itself after `webglnames`. So it ran once in a build with the entries from `webgldatasizes` to `cutoffuploads`:

| Check | Result |
|---|---|
| [`texsubbuffer.html`](../bench/texsubbuffer.html) | 51 of 51 pass: with one process, with separate processes, and with the preference for robust access off. |
| Its [72 Khronos pages](../bench/texsubbuffer.txt) | No page is worse than in the build without `texsubbuffer`. The first 36 ran on both builds. Of the others, those that didn't fully pass ran on both. |
| `tex-unpack-params.html` | Ended with an error before. Now it finishes, and 931 of 986 pass. |
| `tex-unpack-params-with-flip-y-and-premultiply-alpha.html` | Ended with an error before. Now it finishes, and 765 of 767 pass. |
| `basic_texsubimage2d_cube_04.html` and `texsubimage2d_align.html` | Time out on both builds. |
| `teximage2d_pbo_params.html` | 104,094 of 104,106 pass on both builds. |

Run these pages with one browser at a time. Some take 3 to 5 GB, and have over a million results, so the reports of a few pages take hundreds of MB.
