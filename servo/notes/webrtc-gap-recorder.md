# Why the MediaRecorder tests fail

Servo has no `MediaRecorder` and no `BlobEvent`. All 120 pages under `mediacapture-record` fail. Firefox or Safari passes 94 of them, and both pass 83. This note covers the causes and a plan.

**Nothing records yet.** The pending entry [`mediarecorder`](../pending/mediarecorder/note.md) carries out step 2 of the plan: it adds the interfaces and refuses every recording. See [what it does](#the-refusing-recorder). The rest of this note describes `rtcenable`, before that entry.

Most of the pages do not need a recording. Many check `isTypeSupported` first and stop, or expect the constructor to throw, if the browser cannot record the type in their URL. A prototype that refuses to record anything passed 73 of the 120 pages. Gains here say little about whether recording works.

## Results

The runs use the `rtcenable` build, which has WebRTC on, on Linux x86_64 with the dummy media backend. The baseline has the same counts as the [saved comparison](../results/focused/rtcenable.json.gz).

| Build | Pages | Assertions | Errors | Timeouts |
| --- | ---: | ---: | ---: | ---: |
| `rtcenable` | 0 / 120 | 2 / 428 | 45 | 0 |
| Prototype that refuses to record | 73 / 120 | 584 / 717 | 24 | 0 |
| Prototype that fires events with empty blobs | 92 / 120 | 641 / 717 | 23 | 1 |

`MediaRecorder-mimetype.html` creates most of its tests after its first use of `MediaRecorder`, so the number of assertions grows once it runs.

The prototype is not in this repository. Both of its modes are one throwaway build of about 550 lines, with `dom_canvas_capture_enabled` turned on. It adds `MediaRecorder`, `BlobEvent`, `MediaStreamTrack.stop` and `readyState`. In the first mode `isTypeSupported` accepts only the empty string and `start` throws `NotSupportedError`. The second mode runs the state machine but puts nothing in the blobs. It shows which pages look only at events. Do not ship it: a recorder that reports success and returns nothing is worse than none.

A second run of each mode had the same status on every page and assertion.

## Causes

Each page is in the row for the last thing it needs. The columns for other browsers count the pages that at least one of Firefox and Safari passes, and that both pass.

| Needs | Pages | Either | Both | Result |
| --- | ---: | ---: | ---: | --- |
| `MediaRecorder.isTypeSupported` that returns false | 32 | 32 | 31 | Passes with the refusing prototype |
| Also `canvas.captureStream`, `track.stop` and a constructor that throws | 35 | 34 | 26 | Passes with the refusing prototype |
| Only the interfaces, their options and `start` that throws | 6 | 2 | 1 | Passes with the refusing prototype |
| `start`, the state machine and events | 20 | 3 | 2 | Passes with empty blobs |
| Encoded data | 2 | 0 | 0 | Fails in both modes |
| WebRTC tracks | 24 | 23 | 23 | Stops at `addTransceiver` |
| `navigator.mediaCapabilities.encodingInfo` | 1 | 0 | 0 | 18 of its 20 failures with empty blobs. The other two are about the made-up type. |

The pages in each row are:

* **`isTypeSupported`**: `MediaRecorder-canvas-media-source.https.html` and its copy in `legacy`, 16 variants each. The copy also stops early without `MediaStreamTrackProcessor`.
* **Constructor that throws**: `MediaRecorder-events-and-exceptions.html` (16) and `MediaRecorder-pause-resume.html` (19).
* **Interfaces**: `BlobEvent-constructor.html`, `MediaRecorder-creation.https.html`, `MediaRecorder-detached-context.html`, `MediaRecorder-start.html`, `MediaRecorder-video-key-frame-distance.html` and `idlharness.window.html`.
* **Events**: `MediaRecorder-stop.html` (16), `MediaRecorder-bitrate.https.html`, `MediaRecorder-destroy-script-execution.html`, `MediaRecorder-disabled-tracks.https.html` and `MediaRecorder-error.html`.
* **Encoded data**: `MediaRecorder-requestData.html` and `MediaRecorder-blob-timecode.https.html`.
* **WebRTC tracks**: `MediaRecorder-peerconnection.https.html` (22), `MediaRecorder-peerconnection-no-sink.https.html` and `passthrough/MediaRecorder-passthrough.https.html`.
* **Media capabilities**: `MediaRecorder-mimetype.html`.

The variants with `?mimeType=''` pass two quote characters, not an empty string, so they test an unsupported type too.

`MediaRecorder-start.html` passes when `start` always throws and fails when it never does. A real recorder passes it by refusing to record video as `audio/webm`.

### Other browsers take the same shortcut

On `pause-resume` and `peerconnection` a browser reports four assertions if it rejects the type and two if it records. That shows which types each one supports. Of the pages with a type in the URL, Firefox passes 86, and 82 of those reject the type. Safari passes 81, and 44 reject it. Chrome passes 99, and 63 reject it.

Firefox supports only VP8 and Opus in WebM. It times out on the VP8 variants of `events-and-exceptions`, `pause-resume` and `stop`. Safari fails the variants of `events-and-exceptions` whose types it supports, and passes the rest.

## Where the streams come from

| Source | Pages | State in Servo |
| --- | ---: | --- |
| `canvas.captureStream` | 58 | Exists, but `dom_canvas_capture_enabled` is off in the experimental configuration too. The track has a new ID that no backend knows, so it never has frames. |
| `getUserMedia`, directly | 36 | The dummy backend returns tracks without data for any request. That is enough for `creation`, `bitrate` and `disabled-tracks`. `blob-timecode` needs data. The 32 `canvas-media-source` pages only reach it if the type is supported. |
| `getUserMedia` through an `RTCPeerConnection` | 24 | Needs `addTransceiver`, `ontrack` and, for two pages, media over the connection. |
| No source | 2 | `BlobEvent-constructor` and `detached-context`. |

`createMediaStreamDestination` supplies audio to `stop`, `error`, `requestData` and `mimetype`, which also use a canvas. The dummy audio sink always says it has enough data, so its render thread never processes a block and the stream stays silent. `testdriver` is only used to grant camera and microphone permission, which the helper treats as optional.

Work that overlaps with the media capture thread:

* `MediaStreamTrack.stop`, `readyState`, `enabled` and `ended`, and a stream that tells its recorders when tracks change. Without `stop`, the cleanup of most pages here fails and ends the page with an error.
* Turning on `captureStream` and giving its track frames.
* A fake camera and microphone that produce data on the dummy backend. Only `blob-timecode` needs it here.
* `MediaStreamTrackProcessor`, `VideoTrackGenerator` and tracks that can move to a worker. `canvas-media-source` needs all three for each type that Servo supports.

### Turning on `captureStream`

The same builds also ran 134 pages in the other media capture directories and `mst-content-hint`.

| Build | Pages | Assertions |
| --- | ---: | ---: |
| `rtcenable` | 15 / 134 | 208 |
| `rtcenable` with `dom_canvas_capture_enabled` | 16 / 134 | 214 |
| Refusing prototype with `dom_canvas_capture_enabled` | 18 / 134 | 253 |

No page or assertion lost a pass. `mediacapture-fromelement/HTMLCanvasElement-getImageData-noframe.html` changed from a failure to `CRASH` with the preference on, in both builds. It happened in all five runs. The browser stops answering and the runner gives up, so it is a hang and not a crash. Five smaller pages with the same calls did not hang outside the runner. Find the cause before turning the preference on.

## Formats

No test requires a format. The pages try these and accept a refusal:

* WebM with VP8, VP9, AV1, Opus and Vorbis
* MP4 with H.264 (`avc1`, `avc3`), HEVC (`hvc1`, `hev1`), VP9, AV1, Opus and AAC (`mp4a.40.2`)
* Matroska with all of those video codecs, Opus and PCM
* Ogg with Opus and Vorbis

`MediaRecorder-mimetype.html` also expects the result not to depend on the profile, and made-up new codecs to fail later through an `error` event.

VP8, VP9, AV1, Opus and Vorbis are published for use without royalties, although patent pools claim to cover VP9, AV1 and Opus. H.264, HEVC and AAC are covered by patent pools, and `x264` is GPL. Start with VP8 and Opus in WebM, as Firefox does. It is the smallest useful set and Servo already packages the GStreamer plugins for it: `vpx`, `opus` and `matroska`. This is not legal advice.

## Reusing WebCodecs

The `webcodecs*` stages give `Backend` a `create_video_encoder` that takes raw frames and returns encoded chunks. It covers VP8, VP9, AV1 and H.264, and lets the caller set the bitrate and ask for key frames. A recorder can use it directly, below the `VideoEncoder` interface. `VideoFrameData::from_snapshot` turns a canvas into its input.

It leaves three gaps:

* There is no audio encoder. `opusenc` is packaged and WebRTC already names it, but WebCodecs only decodes PCM and G.711.
* Nothing writes a container.
* The dummy backend has no encoders. `create_video_encoder` returns `None` there.

| Option | For | Against |
| --- | --- | --- |
| WebCodecs encoders, a new Opus encoder and a small WebM writer in Rust | Shares the tested encoders. The writer works with any backend and can be tested alone. Blobs, time slices and pauses stay in one place. | The writer is new code. Audio and video must be put in order. |
| One GStreamer pipeline ending in `webmmux` | Less code. GStreamer keeps audio and video in step. | A second path to the same encoders. Pause and `requestData` depend on when the muxer lets go of data. Nothing works on the dummy backend. |
| Encoders in Rust, such as `rav1e` for AV1 and an Opus port | Real recording on the dummy backend, so the usual runs could test it. | New dependencies in every build. `rav1e` is in Servo's `Cargo.lock` but is not compiled. AV1 is slow in software. The Rust Opus crates are young. |

Use the first option.

### What can pass on the dummy backend

73 pages pass while it refuses everything. Another 22 need WebRTC tracks but no media, because `peerconnection` rejects its types like the others. That part is inferred from Firefox and has not been run.

The remaining 25 need an encoder, media capabilities or media over WebRTC. `stop` is most of that, with 16 pages. Its last two assertions record with the default type in every variant. Run those with `--media-stack gstreamer` in a separate comparison, as the WebCodecs video stages do.

## Upstream

* [Issue 47763](https://github.com/servo/servo/issues/47763) asks for `MediaRecorder` and is labelled very complex.
* [Draft 48015](https://github.com/servo/servo/pull/48015) adds the interface and most of the state machine in 768 lines. It has not changed since 12 September 2026. Creating the `dataavailable` event panics with `todo!`, `resume` sets the state to paused, and `isTypeSupported` panics on a type without `codecs=`. It has no encoder, container or test results. It waits for [`MediaStreamTrack.stop`](https://github.com/servo/servo/issues/48014).
* [Draft 49989](https://github.com/servo/servo/pull/49989) adds `stop` and `readyState`, asks for permission before capture and releases devices. Its author had not built it yet, and a question about Servo's AI policy was unanswered.

On 22 December 2026, Servo's main branch at `fc73393` had none of these, and no WebCodecs.

## Plan

Page counts for steps 1 and 2 are measured. All others, and all sizes, are estimates. The time is for a Claude session working in this repository. Builds and paired runs take most of it: the first build took 16 minutes here, a rebuild four, and the 120 pages about one.

| Step | Pages | Of the 94 | Size | Time |
| --- | ---: | ---: | ---: | ---: |
| 1. `track.stop`, `readyState` and `ended`, with the media capture thread | 0 alone | 0 | 150 lines | 1 hour |
| 2. `MediaRecorder` and `BlobEvent` that refuse to record without an encoder, and `captureStream` on | +73 | +68 | 700 lines | 1 to 2 hours, plus the hang above |
| 3. Frames from a canvas track and samples from an audio destination | 0 alone | 0 | 500 lines | 2 to 3 hours |
| 4. Opus encoder, WebM writer and recording with VP8 and Opus, on GStreamer | about +20 | +2 | 1,500 lines | 4 to 8 hours |
| 5. `encodingInfo` and more types | up to +1 | 0 | 400 lines | 1 to 2 hours |
| 6. Pages that need WebRTC tracks, after that thread lands them | +22, then up to +2 | +22, then +1 | small for 22 | mostly in that thread |

Step 2 is the smallest patch that gains the most. `isTypeSupported` alone would gain 32 pages, but it would add a constructor that does nothing.

Step 4 gains `stop` (16), `bitrate`, `destroy-script-execution`, `disabled-tracks`, `error` and `requestData`, and loses one page. `canvas-media-source` with VP8 passes only while VP8 is unsupported, and Firefox fails it for that reason. Every type added later puts its variants at risk in the same way.

### The decision

Steps 1 and 2 gain most of the score without letting any page record. Sites that only test for `window.MediaRecorder` would then offer recording and fail, where today they fall back. Put the interface behind its own preference, on for the experimental runs and off by default, until step 4 works. The choices are:

1. **Steps 1 and 2, then 3 and 4.** This is the recommended order. The interface and state machine are needed anyway, and the note for step 2 should say that nothing records.
2. **Steps 1 to 4 as one series**, landing only when VP8 and Opus work. The score never runs ahead of the feature, but nothing lands for longer.
3. **Steps 1 and 2 only.** This is the cheapest, and the gain is mostly refusals.

The first choice was taken on 23 December 2026.

## The refusing recorder

The entry builds on `capturedeviceids`, the last of the [media capture entries](media-capture.md). Those cover step 1 and turn on `captureStream`. They also fix the hang: a stream without frames held back the load event of the page, and `streamloaddelay` stops that. `HTMLCanvasElement-getImageData-noframe.html` now passes.

| Build | Pages | Assertions | Timeouts | Errors | Crashes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `capturedeviceids` | 742 / 2,161 | 34,968 / 49,123 | 130 | 127 | 0 |
| [`mediarecorder`](../pending/mediarecorder/focused.json.gz) | 815 / 2,161 | 35,550 / 49,412 | 130 | 125 | 0 |

Both builds ran the pages of the media capture comparison. The 73 pages gained are all in `mediacapture-record`, and are the ones the refusing prototype passed. No page or assertion was lost.

* **What it refuses.** `start()` always throws `NotSupportedError`. The constructor throws it for any type. `isTypeSupported()` is true only for the empty string, which names no type. The state is always `inactive`, so `pause()`, `resume()` and `requestData()` throw `InvalidStateError`, `stop()` does nothing and no event fires.
* **Who sees it.** `dom_media_recorder_enabled` is off by default and set only in `wpt-prefs.json`. The experimental features do not turn it on, because a site that finds the interface could offer recording and then fail. Turn it on by default only once step 4 works.
* **What it leaves out.** The state machine and the messages from a stream to its recorders are not in the patch, since nothing could reach them. Add them with step 4. `audioBitrateMode` is always `variable`.
* **`BlobEvent.timecode`** is NaN when the page gives none. WPT tests for that, although the interface definition does not allow NaN.

## Risks

* Upstream can land its own version of steps 1 and 2. Drop ours then. Contact the authors of the two drafts before sending anything upstream.
* A recorder holds on to its stream and tracks, and they must reach the recorder. Check that both can still be collected, and what happens when a frame goes away while recording.
* A page can record without limit. Blobs need to move out of memory or have a bound.
* A canvas with content from another origin must not be recorded. Neither the tests here nor the prototype check it.
* `captureStream` is on for the experimental features before step 3, so it exposes a track that never has frames.

## Not verified

* The specification could not be read from this machine. The steps come from the tests, the interface definition in WPT and the comments in draft 48015.
* The GStreamer backend was not built or run, so step 4 rests on the results in the [WebCodecs note](webcodecs-video.md).
* The 22 pages in step 6 were not run past `addTransceiver`.
* The prototype was not checked with `crown`, and only ran on Linux.

## Listing the pages

```sh
python3 - <<'PY'
import sys
sys.path.insert(0, "scripts")
import gzip, json
report = json.loads(gzip.open("servo/results/focused/rtcenable.json.gz").read())
rows = {**report["before"], **report["changed"]}
print("\n".join(f"/{url}" for url in sorted(rows) if url.startswith("mediacapture-record/")))
PY
python3 scripts/servo_peers.py --missing either | grep mediacapture-record
```
