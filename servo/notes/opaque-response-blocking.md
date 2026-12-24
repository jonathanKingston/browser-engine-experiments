# Opaque-response blocking

A page can point an `<img>` or `<script>` at any site. The browser sends the cookies of that site, and the response can hold something private. The page can’t read it, but the response used to reach the page’s process anyway. Opaque-response blocking (ORB) stops it in the network code, unless it can be something that the page may use.

This is a check in the network code. Servo runs all its code in one process by default, where there is no boundary to protect yet. It matters once pages have [processes of their own](#what-it-does-not-cover).

## Which text it follows

The Fetch Standard has no such check at `a6bf6049` (21 December 2026). There are two pull requests for it:

* [whatwg/fetch #1755](https://github.com/whatwg/fetch/pull/1755), at `45a0d19c` (22 December 2026). These patches follow this one.
* [whatwg/fetch #1442](https://github.com/whatwg/fetch/pull/1442), from 2022. #1755 replaces it. The [first proposal](https://github.com/annevk/orb) is older still.

The signatures come from [whatwg/mimesniff #219](https://github.com/whatwg/mimesniff/pull/219), at `8e3b9909`. None of these had been merged. Compare the patches with the final text when they are.

Chromium and Firefox have a form of the check. Since the standard does not, `compat_opaque_response_blocking_enabled` turns it off. It is in the [list of differences](specification-differences.md).

## The patches

| Entry | What it does |
|---|---|
| `mediasignatures` | Recognizes the audio and video files that the text relies on. |
| `mediarequeststate` | Says which requests are from a media element, `fetch()`, `sendBeacon()` or a link ping. |
| `opaquenosniff` | Fixes the existing `nosniff` check for scripts, which saw no headers on an opaque response. |
| `cancelledcache` | Fixes an existing bug that blocking would have made common. |
| `opaqueblocking` | The check, except its last step. |
| `opaquescripts` | The last step: is this JavaScript, and not JSON? |

`mediasignatures`, `opaquenosniff` and `cancelledcache` fix bugs of their own and could go upstream alone. `mediasignatures` also removes a panic on an MP4 whose first box is smaller than 16 bytes.

## What gets blocked

The check is for requests from another origin that did not ask for CORS. In this order:

1. JavaScript, CSS, SVG, WebVTT, `multipart/x-mixed-replace` and some audio and playlist types pass. Servers often use these correctly, and the content can’t always be recognized.
2. PDF, ZIP, Office, CSV and similar types are blocked.
3. HTML, JSON and XML are blocked with `nosniff` or status 206. So is plain text with `nosniff`.
4. A later range of a media file passes if its start was recognized for the same page. Any other range must start at 0.
5. A response that starts like an image, audio or video passes, whatever its type.
6. What is left is blocked for a media element, with `nosniff`, with an error status or with an image, audio or video type.
7. The rest passes without a type, or if it can be a script.

A blocked response is a network error, so an image or script fires `error`. For `fetch()` it is an opaque response with an empty body instead, since scripts use `no-cors` requests without looking at the result. The text chose this on purpose. `sendBeacon()` and link pings always get an empty body.

## Deciding what is a script

The text parses the whole response as JavaScript, then as JSON. The network code has no JavaScript parser, and it is the wrong place for one. It would run a large C++ parser on content from any site, in the process that every other process trusts. Firefox does this in a separate process. Chromium does not parse at all.

`opaquescripts` blocks only what certainly fails:

* JSON, from a small parser that keeps nothing but the open brackets
* an object with a key, such as `{"a":`, which is a syntax error as a script
* a start that no script has, such as `<html>`, `)]}'`, `{}&&` or a control character, after skipping comments
* an array, string or comment that never ends

Any other text passes. A CSV file with the type `text/html` gets through, for example, and so does a page that starts with several lines of comment. The text would block those. The patch never blocks a script that the text allows.

## Large and streamed responses

The check waits for no more than it needs. It stops looking for a signature as soon as one matches or none can, which takes a few bytes for most files and 8,193 at most. That matters for `fetch()`, which would otherwise wait for the start of a slow response. Step 7 mostly needs one more character. Only JSON, or a text that is all comments so far, waits for the end. No copy of the body is made for this.

Nobody reads a blocked response, so its download stops. The cache can’t use such a response again, and other requests that wait for it ask the network. Without `cancelledcache` they got an empty body. A page could have used that to break the same URL for another page.

## Other paths

* **Service workers:** the check runs on what the network gives the worker, not on what the worker gives the page. The state of a media request survives the worker. An image from another origin still loads through a worker and from its cache, and HTML gives an empty body.
* **Preloads:** these are checked as what they are for, and a blocked one fires `error`.
* **Prefetches:** the cache does not keep a blocked one, as the text says. The text also makes it a network error, but here the page gets an empty response, so that `load` still fires. `preload/prefetch-document.html` expects the first and `preload/prefetch-events.html` the second.
* **Fonts:** a font needs CORS, so the check does not see it. A preload without `crossorigin` is checked, although no page can use the result. It passes, since a font does not start with anything that `opaquescripts` rules out. The text would block it. `preload/preload-font-crossorigin.html` expects it to load.
* **Cache:** a stored response is checked again for each request. It keeps its body when a page gets an empty one.
* **Media ranges:** the network code keeps the last 1,024 URLs that were recognized as media, with the page that loaded them. It does not learn when a page goes away, so old ones make room for new ones. A later range of a forgotten URL is probably blocked.
* **Downloads:** a download goes to a file and not to the page, so it is not checked. The text has no such exception, because it does not expect a download to be a request without CORS.

## What it does not cover

* The state of a media request, and which requests are from `fetch()`, come from the page’s process. So does the origin. A compromised process can lie about them until the browser checks which site a process may ask about.
* The headers of an opaque response still reach the page’s process with the parts of it that Servo needs. Only the page can’t see them.
* The check has no encoding from the page when the server gives none. It then accepts characters that could be the result of a wrong guess.
* AVIF and JPEG XL images have no signature. Servo can’t show them.

## Results

The saved comparison has 4,719 pages: `fetch`, `mimesniff`, `content-security-policy`, `service-workers`, `preload`, `html/semantics/embedded-content`, `html/semantics/scripting-1` and eight smaller directories. It compares the series before `mediasignatures`, which includes the pending service worker entries up to `partitionedcaches`, with `opaquescripts`. Both ran on Linux with the dummy media backend. Pages that pass went from 3,514 to 3,521, and assertions from 33,710 to 33,803.

In `fetch/corb` and `fetch/orb`, 29 of 42 pages pass instead of 24, and 214 assertions instead of 125. With the preference off, 25 pages and 133 assertions pass. Those eight assertions come from `opaquenosniff`, which has no preference.

Five assertions on four other pages were lost. None is from the patches:

| Page | Cause |
|---|---|
| `content-security-policy/inheritance/history.sub.html` | Times out in all three repeats, on both builds. |
| `scripting-1/the-script-element/execution-timing/077.html` | Expects two `async` scripts from `data:` URLs to run in order. In an earlier loop of 400, builds with and without the patches each got about 80 wrong. |
| `media-elements/loading-the-media-resource/resource-selection-source-media-env-change.html` | Fails in all five repeats, on both builds. |
| `media-elements/track/track-element/track-active-cues.html` | Fails in four of five repeats without the patches, and in all five with them. |

### Pages in their own processes

`fetch/corb`, `fetch/orb`, `beacon`, `preload` and `fetch/api/abort` also ran with `--multiprocess`. The same pages gain there: 136 of 164 pass instead of 132. One image page timed out once, and passed in six repeats. A page that loads 4,000 images from another origin, some sent in pieces, finished every time in three runs.

### Pages that still fail

* `fetch/orb` expects a blocked `fetch()` to reject. The text gives it an empty body. This is most of the failures.
* Two pages expect DASH, HLS and WebVTT files, or broken scripts with a JavaScript or SVG type, to be blocked. The text always lets those types pass.
* `script-resource-with-nonsniffable-types` waits for an empty body where the text has an error, so it times out.
* `known-mime-type` expects a font and the text `hello, world!` to be blocked as scripts. That needs a JavaScript parser.
* `ping.optional` needs link pings, which are off by default. It passes with `dom_hyperlink_auditing_enabled`. `hls` needs HLS.

### Audio and video

The dummy backend plays nothing, so a GStreamer build loaded MP4, WebM and MP3 files from another origin and seeked in them. They had the right type or none, with the check on and off. All 560 loads worked, including later ranges. Ogg audio does not finish seeking with either setting.

One thing changes, as the text says. A server that sends a video as `text/html` or another blocked type, and supports ranges, answers with status 206. That is now blocked. Without ranges the signature decides, and the video plays.

### Not tested

* macOS, Windows and Android
* real sites
