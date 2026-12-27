# Broken data from a page's process

With separate processes, pages send images, fonts, canvases and messages to the browser's own process. A page's process can end at any moment. It can also be taken over, and then it can send anything. Neither should end the browser or stop the other pages. This is a side path of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139): its next part sends long display lists through shared memory, so receiving it has to be safe first.

[`sealedmemory`](sealed-shared-memory.md) comes first. It keeps a page from making shared memory shorter while the browser reads it. These pending entries follow, in this order:

| Entry | What went wrong | What happens now |
|---|---|---|
| `unmappablememory` | The browser's thread for incoming messages panicked on memory that is larger than its address space. | That memory counts as empty. |

## Memory that can't be mapped

The seal keeps memory from getting shorter, but the sender can still make it longer, up to 8 EiB. The memory doesn't have to exist for that. `ipc-channel` maps what it receives in the thread that receives messages for all pages, and an assertion there ended that thread when the mapping failed.

The memory now arrives empty, as it does without a seal. An error would stop the router along with all of its other channels. The same goes if the size can't be read.

Copying the handle to such memory maps it again, so the copy can be empty too, if there is no room for a second mapping.

## Checks

Before is `sealedmemory` on the series through `blankframecanvas`.

| Check | Entry | Result |
|---|---|---|
| Tests of `ipc-channel` | `unmappablememory` | All pass. Two are new, and fail with the old assertion. None covers a size that can't be read. |
| WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom`, 14,356 pages in one process | `unmappablememory` | Five differ once. All of them vary on both builds or pass in every repeat. |
| `servo_fuzz.py --relayout` with separate processes, 3,600 pages from seed 24000 | `unmappablememory` | The same five fail as before: `edit-24116`, `canvas-24270`, `layout-24297`, `svg-24329` and `canvas-24396`. |
