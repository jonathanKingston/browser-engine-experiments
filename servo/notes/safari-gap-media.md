# Audio, video, captions and WebRTC against Safari

Twenty-one pending entries, `cues` to `pictureinpicture`, for the 600 media and WebRTC pages that Safari 27.2 or 27.3 passed and patched Servo failed. They cover the 574 pages of the first list, less four `.tentative` ones, and 30 pages that only Safari 27.3 passes.

## Results

**568 of the 600 pages pass, but only with GStreamer and libwebrtc.** Builds with the dummy media backend, which plays nothing, gain only what [passes without a media backend](#the-dummy-media-backend).

| Directory | Pages | Pass |
|---|---:|---:|
| `audio-session` | 1 | 1 |
| `encrypted-media` | 28 | 28 |
| `media-capabilities` | 2 | 2 |
| `media-playback-quality` | 1 | 1 |
| `media-source` | 74 | 74 |
| `mediacapture-*` | 43 | 43 |
| `mediasession` | 1 | 1 |
| `picture-in-picture` | 12 | 12 |
| `screen-capture` | 1 | 1 |
| `speech-api` | 7 | 6 |
| `video-rvfc` | 6 | 6 |
| `webaudio` | 87 | 85 |
| `webcodecs` | 81 | 61 |
| `webrtc` | 138 | 133 |
| `webrtc-encoded-transform` | 11 | 10 |
| `webrtc-extensions`, `webrtc-priority`, `webrtc-stats` | 6 | 6 |
| `webvtt` | 101 | 98 |

The numbers are from Linux x86_64, Servo `158dd1a988`, WPT `c154e12b61`, GStreamer 1.24.2 with the good, bad, ugly and libav plugins, and four processes. All pages ran once more after the last larger change. A handful of WebRTC pages depend on timing: `RTCPeerConnection-iceConnectionState` fails in some runs.

As a control, 2,383 more pages from the same directories and from `html`, `css`, `permissions-policy`, `worklets`, `FileAPI` and `streams` ran before and after with the same media backend. About 2,170 more subtests pass. No page that Safari passes got worse. These did, and failed before too unless noted:

* Six `embedded_style_*` pages of WebVTT, see [known problems](#known-problems).
* `mediasource-manager-streaming-detach`, `MediaStreamTrack-iframe-audio-transfer`, `MediaStreamTrack-transfer-to-worker-teardown` and `BrowserCaptureMediaStreamTrack-restrictTo` now time out or stop with an error where they failed at once, because they get further.
* `audioworklet-messageport` needs a `port` on `AudioWorklet`, which is newer than what Safari has.

### The dummy media backend

The same pages ran before and after with the dummy backend and the `rtc` WebRTC backend, 2,752 pages in all. 127 of the 600 pages start to pass, and about 1,980 more subtests. The `urls.txt` of each entry lists its share of the 127.

15 pages that failed before now end with a timeout or an error, because they wait for media or for a report that doesn't come. `offlineaudiocontext-rendersizehint` loses one subtest. It passed for a wrong reason: it expects an exception for a size that isn't supported, and got one because nothing could be rendered.

238 pages with captions were left out of the run before, since they time out without a video that plays.

## What each part does

### Captions

`cues` renders WebVTT as the specification does. Each cue gets a box in the shadow tree of the video, and `::cue`, `::cue()`, `:past` and `:future` go through Stylo. That part needs its own Stylo patch. Cues move when they would overlap, and are placed again when the video changes size.

### Web Audio

* `waveshaper`, `scriptprocessor` and `audioworklet` add the three missing nodes.
* `audioparams` computes the value of a parameter from its whole timeline at each frame. The old code kept one current event, so several events between two frames were lost.
* `audionodes` corrects the convolver, the analyser, the biquad filter, panning, and buffers that play backward or loop. The “HRTF” panning model is computed from a published model of a head, so no recordings are shipped. The convolver now works in blocks of one render quantum, which is more exact and has the same worst case. It also starts the time of a context from its rendering thread.

Script in an `AudioWorklet` runs on the thread of the worklet, and the rendering thread waits for it. All processors of a render quantum count as one task, so microtasks run after the last one.

A source that was started also ends when nothing is connected to it. It never sent `ended` before.

An audio pipeline could hang if a page suspended a context and resumed it at once. GStreamer drops the change to playing if it comes while the pipeline still settles. The sink now cancels the unfinished change first. A page that did this 200 times hung at the 25th context before, and twice ran to the end after.

### Media elements

`videocallbacks` adds `requestVideoFrameCallback()` and `getVideoPlaybackQuality()`. Servo now converts Y′CbCr frames itself, because the converter of GStreamer turned white into light gray.

### Picture-in-picture

`pictureinpicture` asks the embedder for a window with `WebViewDelegate::request_picture_in_picture`, and sends it each frame that the page shows. Dropping the request turns the page down. servoshell opens a window above the others, which can be resized and closed, and keeps black bars around the video. There is one window for all pages. In headless mode there is none, and the page only learns the size that it would have. Android and OpenHarmony have no window yet, so servoshell turns every request down there.

The preference `dom_picture_in_picture_enabled` is off by default, because an embedder has to show the window. Hardware decoders can leave frames on the graphics card, where the other window can't reach them. `requestPictureInPicture()` rejects then.

The specification names two exceptions for a page that isn't allowed to use the feature. The [steps](https://w3c.github.io/picture-in-picture/#request-picture-in-picture) have `NotAllowedError`, and the [section on the policy](https://w3c.github.io/picture-in-picture/#permissions-policy) has `SecurityError`. The tests expect the second.

All 18 pages of the directory pass, 12 of them from the list above. The window was also tried by hand on Linux with X11: opened with a click, resized, and closed.

### Media Source

`mediasource` parses MP4, WebM and MPEG audio streams in Rust, and keeps the coded frames. GStreamer only decodes them. `createMediaElementSource()` moves the sound of such an element without loading it again. Gaps shorter than two frames are closed, but never more than 83 ms, which is the limit in WebKit.

### Encrypted media

`clearkey` supports `cenc` and `cbcs` with the Clear Key system. No other key system can be offered, because each needs a license from its vendor.

### WebCodecs

`audiocodecs` lets `AudioDecoder` decode AAC, FLAC, MP3 and Vorbis. The other WebCodecs pages came from what `livemedia` changed in frames and their colors.

`sharedcodecbuffers` lets the interfaces of WebCodecs read and write a `SharedArrayBuffer`. Pages only get one if they are cross-origin isolated, which needs the pending `crossoriginisolated` and `sharedmemoryclone`, and `--multiprocess`. With all three, the ten `crossOriginIsolated` pages of WebCodecs, `RTCEncodedFrame-shared-buffer` and the pages of Media Source and Clear Key pass.

### WebRTC

`livemedia` replaces the frame streams that `capturedframes` to `rtcsentmedia` introduced. Those ran a GStreamer pipeline for each connection between a track and what shows it. A live source now hands the same frame to every reader. Tracks from cameras, canvases, elements, Web Audio and peers all use it, so any of them can go to any other, or to a worker.

`encodedtransform` needs libwebrtc. The `rtc` backend doesn't show encoded frames, so the interface is not exposed there.

libwebrtc says that ICE is “completed” before it knows that the other peer has no more candidates. Pages now see “connected” instead.

### Recording

`mediarecording` writes WebM and MP4 with the encoders of GStreamer. A muted track is recorded as silence or black frames.

### Smaller features

* `mediapolicy` adds `camera`, `microphone`, `display-capture` and `encrypted-media` to the features that `containerpolicy` limits with the `allow` attribute.
* `mediacapabilities`, `audiosession`, `artwork` and `imagecapture` add one interface or attribute each.
* `speech` speaks through `espeak-ng` or the `say` command of macOS.

## Pages that still fail

| Pages | Reason |
|---:|---|
| 12 | They need a cross-origin isolated page. 11 of them pass in a build that also has the pending `crossoriginisolated` and `sharedmemoryclone`, with `--multiprocess`. The other one, `audioworklet-postmessage-sharedarraybuffer`, also needs isolation to reach worklets. |
| 4 | `videoDecoder-h264-sei`: decoding starts at a recovery point, not at an IDR frame. FFmpeg then creates pictures for the frames that are missing. `avdec_h264` of GStreamer 1.24.2 only accepts one picture for each input frame, so it reports an error. `ffmpeg` itself decodes the frame. |
| 3 | H.265: two pages need an encoder that is not in the plugins, and one needs it in libwebrtc. |
| 3 | The `handover` pages of `webrtc/protocol` move a connection to a peer with another certificate. libwebrtc [keeps sending to the first peer](webrtc-libwebrtc.md#handover), in Chromium on the same machine too. |
| 2 | `videoFrame-drawImage`: Servo's canvas has no `display-p3` color space. |
| 2 | `videoFrame-construction`: an SVG image can't be drawn from a canvas source yet. The pending `canvassvgimage` adds that. |
| 2 | `white-space_pre-line_wrapped`: the reference uses `text-wrap: balance`. |
| 1 | `decode_escaped_entities`: needs the font fallback of the pending `bidicontrolfont`. |
| 1 | `RTCPeerConnection-generateCertificate`: asks for an RSA key with 1,024 bits, which is no longer safe. Servo wants at least 2,048. |
| 1 | `SpeechRecognition-onerror`: there is no engine that recognizes speech. An interface that always fails would mislead pages. |
| 1 | `audioparam-nominal-range`: the page expects another range than the specification. |

Four `.tentative` pages were left out of the 600:

* `RTCEncodedAudioFrame-constructor` and `RTCEncodedVideoFrame-constructor` add a header extension to the offer before `setLocalDescription()`. The specification says to [reject a description that was changed](https://w3c.github.io/webrtc-pc/#dom-peerconnection-setlocaldescription), and Servo does.
* `SpeechSynthesis-pause-resume` expects `paused` to change some time after `pause()` returns. In the specification [`pause()`](https://webaudio.github.io/web-speech-api/#dom-speechsynthesis-pause) puts the instance into the paused state itself.
* `portrait` expects cues sized by the shorter side of the video. WebVTT has [5% of its height](https://www.w3.org/TR/webvtt1/#applying-css-properties).

## After the first run on macOS

A run on a Mac Studio with GStreamer found two more problems. Two entries after `pictureinpicture` fix them.

`imagevideosource`: GStreamer decodes a PNG file as a video with one frame. `video-default-object-width-constrained-by-max-height` and `video-default-object-height-constrained-by-max-width` use an image as a source that can't be played, so they passed with the dummy backend and failed with GStreamer. A response with an image type is now an unsupported format.

`decoderthreads`: FFmpeg starts a thread for each core, up to 16, and holds back a frame for each but one. With 18 cores, ten chunks gave no frame before `flush()`, and the H.264 variants of `videoDecoder-reconfigure` timed out. A Linux build that is set to 16 threads does the same. Decoders for WebCodecs now use four, except with `optimizeForLatency`, which already decodes one frame at a time.

## After the full runs of stage 2,978

Two full runs on a Mac Studio, with GStreamer and libwebrtc, still had 46 media and WebRTC pages that Safari passes and Servo fails. Eight entries after `unchangedtransitions` are for some of them, and for `clip-path-scaled-video`, which round seven broke. A run of 925 pages on the Mac went from 670 to 677, with none lost. The pages that are left, and why, are in [issue 808](https://github.com/jonathanKingston/browser-engine-experiments/issues/808).

* `dav1dtables`: AVIF images brought in rav1d, and libwebrtc contains dav1d. Both export the same nine tables, so Linux builds with libwebrtc stopped linking at `avif`. The tables are byte for byte the same. macOS and builds with the `rtc` backend are not affected.
* `fragmentedseek`: GStreamer can't seek in a fragmented MP4 file that it reads as a stream. When a seek fails, the player now starts again with a download to a temporary file, which it already uses for `preload=auto`, and then seeks.
* `preservespitch` adds the attribute. It is on by default, as before. Audio that goes to a `MediaElementAudioSourceNode` now also arrives as samples at the rate of the audio context. It was read in the format and at the rate of the file before.
* `visibleautoplay`: a muted video with `autoplay` only plays while it is in the viewport. The specification allows this, and Safari and Chrome do it. The steps for leaving the viewport fire `pause` twice. We fire it once, see [the list of differences](specification-differences.md).
* `isolatedworklets`: a worklet is in the agent cluster of its document, so the two can share memory if the document is cross-origin isolated. This needs a process per site, since Servo isolates nothing with `--single-process`.
* `workletstart`: an `AudioWorkletNode` in a real-time context starts to process after the script that made it. It could run once before script had connected it.
* `svggroupclips`: a `clip-path` on a `g` element clips the `foreignObject` elements in it. `clip-path-scaled-video` depends on that. It passed before round seven because `foreignObject` showed nothing. With `clipPathUnits="objectBoundingBox"`, the box is that of the `foreignObject` alone, and not of the whole group.
* `balancedties`: `text-wrap: balance` had two equally good ways to break some captions, and took the one with the longer last line. The wrapped caption pages, which Safari passes, expect the one with the shorter last line.

Two more entries after `balancedties`:

* `framegroups`: the player read the frames of a Media Source track in the order of their decode times. Streams with B-frames are decoded ahead of time, so where such a stream follows another, their decode times overlap. The player then went back and forth between the two, and the decoder of the second one got frames without the key frame before them. VideoToolbox outputs nothing for those. All frames after a key frame now stay together.
* `videotoolboxencoder` encodes H.264 with VideoToolbox on macOS, if x264 is not installed. It is not used for more than one layer or for fixed quantizers. No encoder has to be shipped for it. The `vtenc_h264` of GStreamer 1.22 only sets the caps of its output when it gets a frame after it finished another, and fails at the end of the stream if it never did. A flush therefore repeats the last frame until the caps are there, and drops the output of those copies.

## Known problems

`STYLE` blocks in WebVTT are not supported. Six pages of `webvtt/rendering/…/embedded_style_*` passed before only because no cue was drawn, and now fail. Safari fails them too. Four of them, `media_queries`, `media_queries_resized`, `selectors` and `urls`, look like wrong tests: their files have no blank line after `WEBVTT`, so that [the specification](https://w3c.github.io/webvtt/#collect-a-webvtt-block) treats the `STYLE` block as part of the header.

GStreamer 1.24.2 can crash in `gst_object_replace` when a video element stops, in `decodebin3`. The unpatched build does too. It costs a page of `video-rvfc` in some runs.
