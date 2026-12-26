# How long a screenshot waits for images

Servo takes a screenshot once the page has loaded, its fonts are ready and the `reftest-wait` class is gone. It then also waits for the images that layout has requested. Images that a page asks for before `load` delay that event, so this last wait only matters for an image that a script asks for afterwards.

Upstream waits for those images without a limit. `screenshotimages` gave them three seconds from the moment the wait began, so that a server that stalls no longer stalls the screenshot. That made the result depend on the speed of the machine: an image that was still arriving after three seconds was left out.

`screenshotimagestall` starts the three seconds again whenever a part of a response arrives for one of those images, or the image cache reports on one. An image that keeps arriving is waited for, however long it takes. An image whose server sends nothing for three seconds is given up, as before. `dom_screenshot_image_timeout_ms` sets the time, and zero waits without a limit, as upstream does.

## Why not one of the others

All four were tried on Linux x86_64, on the reftests of the pinned WPT that can ask layout for an image: 7,966 pages that use `url()`, `image-set()` or a like function themselves or in a style sheet they link.

| Choice | Result |
|---|---|
| No limit, as upstream | Three pages time out that pass with a limit. They ask for a screenshot while a mask image is still loading, and delay it by 10 or 1,000 seconds: `backdrop-filter-mask-image-while-loading.html` and the two `-multi-layer-while-loading.tentative.html` pages beside it in `css/css-masking/mask-image/` |
| No wait, as other browsers do (a limit of 1 ms) | Four pages of `css/css-masking/mask-image/` failed in the full run and passed when run on their own. `svg/painting/svg-with-outline.html` failed in all three repeats |
| A fixed three seconds, with a preference for the length | The same results as before, and still dependent on the speed of the machine |
| Three seconds without progress, with a preference | The same results as before on these pages, and an image that keeps arriving is never left out |

The other 121 pages that time out without a limit also time out with it, 101 of them under `webvtt/rendering/`.

## Measurements

[`screenshot-image-wait.py`](../bench/screenshot-image-wait.py) serves a page that sets a background image after `load`, and an image that arrives in a chosen way. It prints how long the screenshot took and whether the image is in it.

| Image | `avifsignature` | `screenshotimagestall` | With `dom_screenshot_image_timeout_ms=0` |
|---|---|---|---|
| at once | 0.2 s, shown | 0.2 s, shown | 0.4 s, shown |
| after 1.5 s | 1.7 s, shown | 1.7 s, shown | 1.7 s, shown |
| after 5 s | 3.1 s, missing | 3.2 s, missing | 5.1 s, shown |
| never | 3.1 s, missing | 3.1 s, missing | no screenshot in 30 s |
| after 0.5 s, 10 parts 0.5 s apart | 3.2 s, missing | 5.2 s, shown | 5.1 s, shown |
| after 2.5 s, 4 parts 2.5 s apart | 3.1 s, missing | 10.1 s, shown | 10.1 s, shown |
| after 0.5 s, 3 parts 4 s apart | 3.1 s, missing | 3.7 s, missing | 8.6 s, shown |

The saved comparison covers 7,841 of the 7,966 pages, without the 121 that time out on both builds and four that gave no result. 7,105 pass before and after, and no result differs. In an earlier run of the same pages three differed: `shape-outside-circle-030.html` and `new-content-is-inline.html` failed after, and both passed in three repeats on each build. `svg/painting/svg-with-outline.html` failed before and passed after. It is unsteady on both builds: in three repeats it passed three times before and twice after, and in the saved pair it fails on both. It finishes in a tenth of a second, so it never comes near the limit.

## What stays

A wait before the first part of a response still counts against the three seconds, so a server that takes longer than that to answer at all is treated as stalled. Progress is only seen for a request that layout started. An image that layout shares with a request another element started is waited for from the first report of the image cache.
