# Audio, video and text tracks

Fourteen stages, from `trackselection` to `mediaduration`, for the 92 pages in `html/semantics/embedded-content/{media-elements,the-video-element,the-audio-element}` that Chrome and Safari pass and Servo would still fail.

## The media backend decides most of these pages

Scored builds use the dummy media backend. It plays nothing: `set_seekable` returns an error, so every load ends in `NotSupportedError`. The same sources built with `--media-stack gstreamer` give very different results.

| The 92 pages | Dummy | GStreamer |
|---|---:|---:|
| Before | 1 | 70 |
| After `indexedsetter` | 6 | 77 |
| After `mediaduration` | 7 | 87 |

Before these stages, 69 pages failed only on the dummy backend, 22 failed on both and one passed on both.

Compare results only within one backend.

**80 of the 85 pages that still fail in a scored build pass with GStreamer.** No engine change can win them while the score uses the dummy backend. The dummy backend was left alone, because making it pretend to play would win pages without playing media. The options are:

1. Score full runs with GStreamer. This measures what a user of a normal build gets. The random crash below then costs a page here and there in each run.
2. Keep scoring with the dummy backend and list these pages separately, with GStreamer results beside them.

## Measurements

Linux x86_64, Servo `875075355c`, WPT `c154e12b61`, GStreamer 1.24.2 with the good, bad, ugly and libav plugins. Every build ran the same 1,387 URLs. 788 are media, `webvtt` and track pages. The rest are controls: iframes, lazy images, collections, permissions policy, SVG lists, reflection, document trees and canvas drawing.

| Pair | Backend | Before | After |
|---|---|---:|---:|
| `trackselection` to `indexedsetter` | Dummy (saved) | 687 | 692 |
| `trackselection` to `indexedsetter` | GStreamer | 774 | 783 |
| `cueclass` to `mediaduration` | Dummy | 692 | 703 |
| `cueclass` to `mediaduration` | GStreamer (saved) | 783 | 815 |

The second batch was saved with GStreamer because most of it needs real playback.

No `webvtt/rendering` page changed to a pass. Eleven that crashed in layout now render and fail on the comparison, because of `cueclass`.

The runner's `--enable-webtransport-h3` option needs IPv6, which this machine lacks. All six runs left it out. No page in the list uses HTTP/3.

### Losses

- `HTMLCollection-supported-property-indices.html` loses one assertion with `indexedsetter`. It passed by accident, through a property that an earlier subtest could wrongly define. The page already failed. The pending `indexeddelete` entry in pull request 311 makes the deletion throw. A build with an equivalent change passed the whole page.
- Dummy: `resource-selection-source-media-env-change.html` and `video-loading-lazy-poster-when-visible.html` passed once before the change. They then failed 10 of 10 runs on all three builds. One assertion of `track-active-cues.html` passes at random, in 3 of 10 runs before and 1 of 10 after.
- GStreamer: five pages were lost, four of them to the random crash below. The fifth, `video_loop_base.html`, times out at random: 5 of 8 runs before and 6 of 8 after.

Three `permissions-policy-nested-header-policy-*` pages now time out instead of failing at once, on both backends. They stop early unless `iframe.allow` exists. With `iframeallow` they go on to wait for messages from nested frames that never arrive. No assertion was lost. The missing messages were not investigated.

## Reasons for the behavior that no specification asks for

- `emptycue`: Chrome and Safari return a text node, and `track-cue-empty.html` requires it.
- `trackselection`: an element that leaves the parser without tracks keeps its automatic selection. A default track that script adds later is still selected, as in Chromium.
- `pendingtexttracks`: resource selection first selects default tracks that were added in the same task. Otherwise the element would not wait for them.

## Pages that still fail with GStreamer

`event_order_loadedmetadata_loadeddata.html` and `audio-loading-lazy-in-scroller.html` hit the random crash in the saved run. Each passed 8 of 8 repeats. These three fail every time:

| Page | Cause |
|---|---|
| `resource-selection-currentSrc.html` | Needs `MediaSource`, which Servo does not have. |
| `fragmented-mp4-end.html` | GStreamer 1.24's `qtdemux` ignores a seek in a fragmented file that is pushed to it (`ignoring seek in push mode in current state`). |
| `preserves-pitch.html` | GstPlay always adds `scaletempo`, which keeps the pitch and cannot be switched off. `preservesPitch = false` needs another element or resampling in Servo, so the attribute is not exposed yet. |

## Known gaps

- `loading=lazy` does not defer posters.
- `preload=none` still loads. `resource_fetch_algorithm` checks the "can autoplay" flag, which starts out true, and not the `autoplay` attribute.
- Changing the text of a cue that is on screen does not redraw it. The unpatched build does the same.
- GStreamer builds, patched or not, sometimes crash when a page replaces or closes a player. A page that loads five videos in a row crashed in 2 of 16 runs of the unpatched build. The fault is in `gst_element_change_state`, on GStreamer's own thread. `GStreamerPlayer::drop` already works around one GstPlay lifetime bug. Twenty rounds of 141 short pages (2,820 loads per build) crashed 49 times before these stages, 38 times after `indexedsetter` and 32 times after `mediaduration`.
- `positioninterval` sends 50 position updates a second for each playing element, instead of two. The CPU cost was not measured.
- macOS, OpenHarmony and Android were not tested. Neither was the HTTP/3 server.
