# Page load on recorded sites

Servo at `svgimagesize` loads 14 of the 15 recorded sites in Firefox's desktop page-load set. Over those 14, the geometric mean of its median load time is **1.06 s**, beside 0.75 s for Chrome and 0.63 s for Firefox on the same machine. Google Slides does not load.

[`scripts/servo_pageload.py`](../../../scripts/servo_pageload.py) made [`run.json`](run.json) on 23 December 2026. [How to repeat the run](../../README.md#time-page-loads-on-recorded-sites).

| | |
|---|---|
| Machine | Ubuntu 24.04.5 LTS in a cloud container, x86-64, 4 cores of an Intel Xeon at 2.10 GHz, 16 GB, no GPU |
| Servo | `875075355` with the patches through `svgimagesize`, from `replay_servo.py --build --optimized` with Rust 1.99.1 |
| Chrome | Chrome for Testing 159.0.8154.112 with ChromeDriver 159.0.8154.112 |
| Firefox | Firefox 162.0.2 with geckodriver 0.37.0 |
| Replay | mitmproxy 12.2.1, and 11.0.0 for Google Search, with the [recordings](../../pageload.json) of Firefox `7646aec8f9fa` |
| Samples | 5 loads of each site in each browser, headless, each in a new browser with a new profile and a 1024×768 viewport |

Each figure is the median of the samples that loaded, in milliseconds from the start of the navigation. `run.json` has every sample, with the number of elements and the height of the page it built, and how many requests the recording answered.

### Load

| Site | Servo | Chrome | Firefox |
|---|---:|---:|---:|
| amazon | 1,526 | 729 | 610 |
| bing-search | 260 | 144 | 145 |
| buzzfeed | 5,062 | 1,382 | 992 |
| cnn | 880 | 654 | 486 |
| espn | 1,696 | 1,717 | 920 |
| fandom | 904 | 672 | 494 |
| google-docs | 1,459 | 3,835 | 1,074 |
| google-search | 666 | 372 | 510 |
| google-slides | unexpected alert open | 1,744 | 1,902 |
| imdb | 3,094 | 2,070 | 1,452 |
| microsoft | 650 | 448 | 412 |
| reddit | 859 | 782 | 792 |
| twitter | 245 | 254 | 533 |
| wikipedia | 1,314 | 651 | 590 |
| youtube | 1,636 | 893 | 1,041 |
| **Geometric mean of 14** | **1,064** | **747** | **633** |

### First contentful paint

| Site | Servo | Chrome | Firefox |
|---|---:|---:|---:|
| amazon | 651 | 168 | 223 |
| bing-search | 247 | 72 | 86 |
| buzzfeed | 280 | 212 | 155 |
| cnn | 601 | 300 | 446 |
| espn | 463 | 468 | 284 |
| fandom | 534 | 160 | 168 |
| google-docs | 485 | 132 | 201 |
| google-search | 344 | 84 | 123 |
| google-slides | unexpected alert open | 168 | 172 |
| imdb | 534 | 348 | 324 |
| microsoft | 517 | 208 | 261 |
| reddit | 338 | 156 | 180 |
| twitter | 512 | 44 | 53 |
| wikipedia | 505 | 192 | 518 |
| youtube | 1,227 | 180 | 205 |
| **Geometric mean of 14** | **479** | **165** | **197** |

### Largest contentful paint

| Site | Servo | Chrome | Firefox |
|---|---:|---:|---:|
| amazon | 689 | 220 | 497 |
| bing-search | 294 | 160 | 152 |
| buzzfeed | 1,614 | 248 | 257 |
| cnn | 601 | 588 | 446 |
| espn | 1,013 | 644 | 631 |
| fandom | 534 | 212 | 179 |
| google-docs | 880 | 176 | 1,154 |
| google-search | 371 | 84 | 154 |
| google-slides | unexpected alert open | 564 | 1,423 |
| imdb | 1,851 | 348 | 617 |
| microsoft | 517 | 208 | 262 |
| reddit | 528 | 296 | 192 |
| twitter | 873 | 508 | 713 |
| wikipedia | 505 | 192 | 524 |
| youtube | 1,366 | 848 | 1,018 |
| **Geometric mean of 14** | **722** | **280** | **393** |

## Reading the numbers

- Every browser ran headless and painted without a GPU. Paint times on a desktop with one will differ.
- Nine in ten load times are within 10% of the median for their site and browser. An earlier run of the same build gave 1.07 s for Servo, 0.71 s for Chrome and 0.63 s for Firefox.
- Firefox made the recordings. Each browser asks for some things a recording lacks, such as tracking requests with a random part, and gets a 404 at once. Servo asks for the most web font files: on YouTube the recording lacks 174 of its requests, 157 of them fonts, against 13 of Chrome's and 23 of Firefox's.
- Amazon's style sheets and scripts have a `|` in their paths. Chrome and Servo send it as `%7C`, which raptor's playback script does not match, so both loaded the page unstyled. The replay now [finds those under Firefox's spelling](../../bench/compare/replayed.py).
- Google Slides opens a dialog in Servo: “This error has been reported to Google”. Its editor calls `unsuspendRedraw()` on an `svg` element, which Servo does not have. WebDriver reports the open dialog as `unexpected alert open`.
- BuzzFeed's load event in Servo comes 5.05 to 5.07 seconds in. In a separate load, the proxy had answered everything Servo asked for by 3.3 seconds. Servo asked for nothing more until 5.06 seconds, when the page's ad script stopped waiting for a consent provider. Why Servo's load event waits for that is not found.
- Google Docs shows “Trying to connect” in Chrome and Firefox, and Chrome's load takes 3.8 seconds there. When it is measured, Servo's page has 363 elements, as Firefox's has in three of its five samples, against 2,174 in Chrome.
- Servo reports largest contentful paint only with `largest_contentful_paint_enabled`, which the run turns on.
