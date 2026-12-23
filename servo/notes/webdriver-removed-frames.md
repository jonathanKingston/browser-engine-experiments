# WebDriver and removed frames

[`focus-event-after-switching-iframes.sub.html`](https://wpt.fyi/results/focus/focus-event-after-switching-iframes.sub.html) removes its iframes as soon as the second one gets focus. That exposed two bugs in how Servo handles WebDriver commands for a frame:

* Switching to a frame ran `window.focus()` in it. The page saw that focus, took it for the click that the test had asked for, and removed the frame while the driver was still looking for it. The driver's next script then never answered. `wdframefocus` stops this. The specification asks only for "implementation-specific state" that helps interaction. Servo has none, because input goes to the frame under the pointer.
* A real click focuses the frame on mouse down. If the page removed the frame before the mouse up was handled, nothing told the driver, and the click waited forever. `exitpipelineinput` reports events dropped this way, as Servo already did for inactive documents.

Neither comes from this series. The unpatched pin also sends a focus event on a switch, and three of three `removed-frame` runs hung within two clicks.

The `removed-frame` case in [webdriver-hangs.py](../bench/webdriver-hangs.py) covers the second bug with same-site and cross-site frames.

All results are from Ubuntu 24.04 x86_64. `screenshotimages` is the stage before both.

| Check | `screenshotimages` | `exitpipelineinput` | `wdframefocus` |
| --- | --- | --- | --- |
| `removed-frame` | Hung within 60 clicks in 3 of 3 runs | 1,000 clicks passed | 1,000 clicks passed |
| The iframe page, run alone | 0 of 8 | 1 of 4 | 49 of 50 |
| `infrastructure/testdriver/actions/iframe.html` | 0 of 16 | 0 of 16 | 16 of 16 |
| `infrastructure/testdriver/actions/crossOrigin.sub.html` | 0 of 16 | 0 of 16 | 16 of 16 |

With only the focus change, the click hang ended 9 of 44 runs of the iframe page.

The iframe page can still fail. With other tests running beside it, 14 of 16 runs passed. The page asks the first frame for its log before that frame, on another script thread, has heard that it lost focus.

The two pairs cover the same 2,106 focus, WebDriver, pointer and iframe pages. Full passes went from 914 to 913 to 917. Every other page that changed in either pair also varied between repeats of one build, or gave the same result on all three builds in 16 repeats each. `pointerevent_pointercapture_in_frame.html` records lost assertions for `exitpipelineinput`. In 60 further runs per build, its inner-frame capture check passed 34 times on `screenshotimages` and 42 times on `wdframefocus`.
