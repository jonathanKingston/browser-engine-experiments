# WebRTC in a build with GStreamer

Every other WebRTC result comes from the dummy media backend. Real builds use GStreamer.

* **Peer connections and data channels work the same.** All 351 `webrtc*` pages pass the same 70 pages and 1,322 assertions on both backends.
* **Every lost pass is in media capture.** The machine has no camera or microphone, and the dummy backend pretends to have them.
* **Two crashes were found and fixed**, in the entries `capturerange` and `streamencoder`. Both bugs are in upstream Servo.
* **The `webrtcbin` controller can go.** Nothing uses it.
* **GStreamer and `libwebrtc` work in one browser.** It passes two pages more than with `rtc`, and nothing crashed. The runs found [a bug in the `libwebrtc` driver](#a-missing-connecting-state), which also happened without GStreamer and is now fixed.

## Results

Ubuntu 24.04 x86_64, GStreamer 1.24.2 with the good, bad, ugly and libav plugins, `rtc`, and four processes. The 425 pages are all of `webrtc*`, `mediacapture-streams` and `mediacapture-extensions`. The builds are the 25 entries up to `rtclibtransports`, on stage 1290.

| Build | Pages | Assertions | Timeouts | Errors | Crashes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `rtclibtransports`, dummy | 96 / 425 | 1,577 / 3,572 | 15 | 9 | 0 |
| [`rtclibtransports`, GStreamer](../results/controls/rtclibtransports-gstreamer.json.gz) | 79 / 425 | 1,461 / 3,520 | 11 | 8 | 2 |
| [`streamencoder`, GStreamer](../results/controls/rtclibtransports-streamencoder-gstreamer.json.gz) | 79 / 425 | 1,461 / 3,534 | 11 | 8 | 0 |

Each build ran twice, except that the last dummy binary is byte for byte the first. The GStreamer runs repeated exactly. On the dummy backend only `enumerateDevices-with-navigation.https.html` changed, which is [known](media-capture.md#pages-gained). The 34 pages that differ or are known to vary ran eight more times with `capturerange`: only that page changed, and none crashed.

No page newly times out with GStreamer. Four stop timing out, because they fail sooner.

### Why pages differ

33 pages differ between the backends.

| Pages | Cause |
| ---: | --- |
| 29 | `getUserMedia` rejects with `NotFoundError`, because there is no device. The dummy backend always returns a stream. This includes `webrtc-encoded-transform/sframe-keys.https.html`, which passes nothing on either. |
| 2 | `GUM-impossible-constraint` and `GUM-non-applicable-constraint` crash. See [`capturerange`](#capturerange). |
| 1 | `mediacapture-streams/idlharness.https.window.html` loses 34 assertions about a stream that it could not get. |
| 1 | `webrtc/RTCPeerConnection-capture-video.https.html` loads its video, then fails because `captureStream()` is missing on media elements. The dummy backend cannot load the video and times out. |

To check the first row, a throwaway build took its streams from GStreamer’s test sources instead of a device. It ran the 74 capture pages, `sframe-keys` and `RTCPeerConnection-capture-video`. All the lost passes came back, except on pages that then reached the second crash. **No real camera or microphone was opened**, and the machine has none.

| The 76 pages, with test sources | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `capturerange` | 26 | 252 / 549 | 2 | 5 |
| [`streamencoder`](../results/controls/capturerange-streamencoder-synthetic.json.gz) | 28 | 260 / 576 | 5 | 0 |

Five runs of `streamencoder` gave the same result. It passes two pages that the dummy backend cannot: `MediaStream-MediaElement-firstframe` and `MediaStream-MediaElement-preload-none`.

### The random crash

GStreamer builds sometimes crash in `gst_element_change_state`, [patched or not](media-elements.md#known-gaps). It did not happen in any run of the pages above. It hit one of the 13 pages of `mediacapture-fromelement` and `picture-in-picture/mediastream.html` in each of two runs, on a different page each time. Those pages load many videos.

## The two fixes

### `capturerange`

`getUserMedia({video: {frameRate: {min: 100, max: 10}}})` panicked in the script thread. GStreamer’s ranges need a minimum below the maximum. A width or height like that, or any range with one value, only logged a warning, and then no device matched. Now an impossible range finds no device, and a range with one value is that value.

The code is the same on the unpatched pin and in upstream’s `main` of 23 December 2026. The unpatched browser was not built to confirm it.

### `streamencoder`

A media element encodes the video of a stream as VP8 before playing it. Two settings of the encoder and its packetizer were passed as strings, which panics. So any page that showed a camera in a `<video>` would have crashed. Upstream has the same code. The stream of a canvas has no frames yet, so it does not get this far.

Both entries have unit tests that fail without the fix. The dummy build does not contain this code, so its results cannot change.

## GStreamer and `rtc` at the same time

A test page played a WebM and an MP4 video in turn, with a Web Audio oscillator. Meanwhile it connected two peers and sent 3.2 MB through a data channel. All 20 runs finished, which is 80 connections and 80 players, and nothing crashed. The videos started as fast as without the connections.

`rtc` uses `aws-lc`, whose symbols are prefixed, and GStreamer’s plugins use OpenSSL, GnuTLS and others. The Servo binary exports no TLS symbols, so they cannot mix.

## GStreamer and `libwebrtc`

The browser was built at `streamencoder` with both, using LLVM 21.1.8 for the shim. These are the same 425 pages and four processes:

| Build | Pages | Assertions | Timeouts | Errors | Crashes |
| --- | ---: | ---: | ---: | ---: | ---: |
| GStreamer, `rtc` | 79 / 425 | 1,461 / 3,534 | 11 | 8 | 0 |
| [GStreamer, `libwebrtc`](../results/controls/streamencoder-libwebrtc-gstreamer.json.gz) | 81 / 425 | 1,469 / 3,534 | 12 | 8 | 0 |
| Dummy, `rtc` | 96 / 425 | 1,577 / 3,572 | 15 | 9 | 0 |
| Dummy, `libwebrtc` | 98 / 425 | 1,585 / 3,572 | 16 | 9 | 0 |

Each `libwebrtc` build ran twice. The dummy runs repeated exactly, and the second GStreamer run passed one more assertion. Changing to `libwebrtc` changes the same eight pages in the same way on both backends, so GStreamer adds nothing of its own. Seven of them are [known](webrtc-libwebrtc.md#transports-certificates-and-statistics). The eighth is the bug below.

Those eight pages ran eight more times with GStreamer, without a crash. Only two varied: `RTCPeerConnection-connectionState.https.html`, from the bug, and `RTCDataChannel-worker-GC.html`, which lost its one passing assertion once. The cause of that was not looked for.

[The page with video, Web Audio and a data channel](#gstreamer-and-rtc-at-the-same-time) finished in all 20 runs, and in 20 without the connections.

### A missing `connecting` state

With `libwebrtc`, `connectionState` often went from `new` straight to `connected`. This happened in 28 of 40 connections with the dummy backend and 31 of 40 with GStreamer, and never with `rtc`. It failed an assertion of `RTCPeerConnection-connectionState.https.html` in 9 of 12 runs. The results above are from builds with the bug.

**The cause was in `report_states()` of the driver.** While ICE restarts, it hides `connecting` and keeps the state that the page last saw. It did so whenever ICE and DTLS were connected. On a first connection, those two can be reported before `connecting` arrives, and then the state it kept was `new`.

`rtclibtransports` now hides `connecting` only for a connection that is already `connected`. With the dummy backend, 42 of 80 connections skipped the state without the fix and none with it, and the page passed that assertion in 6 of 6 runs instead of 2. With GStreamer only a trial of a similar fix was run. All 40 connections then reported the state, and the page passed the assertion in 12 of 12 runs. The earlier comparisons on `libwebrtc` did not show the bug, probably because it depends on timing.

### Symbols and libraries

These checks came before the browser was built. They used the archive that the feature downloads and all 273 installed plugins, with the 350 libraries they load.

* **BoringSSL and FFmpeg** have names that start with `LK_` in the archive, so they cannot clash with OpenSSL or `libavcodec`.
* **Everything else is hidden**, except C++’s `operator new` and `operator delete`: 59,493 of 59,514 symbols. libsrtp, Opus, libvpx, OpenH264, dav1d and libaom are in both, but a plugin cannot find the archive’s copy.
* **`operator new` and `operator delete`** are used by the C++ plugins, too. All forms are replaced together, and they allocate with `malloc`, so memory is freed by the allocator it came from.

A small C program linked the archive with `lld` and loaded every plugin. It created a BoringSSL connection. In the same process, GStreamer then encoded and decoded Opus, VP8 and H.264, and two `webrtcbin` elements connected through OpenSSL’s DTLS and exchanged a message. The dynamic linker’s log showed that plugins use nothing of the program but the two operators.

The browser agrees: with `libwebrtc` it exports those two operators in all their forms and nothing else new, and it needs the same 18 shared libraries.

## The `webrtcbin` controller

It can go. `GStreamerBackend` creates the controller of `components/webrtc`, on the pin and in upstream’s `main`. Nothing refers to `webrtc.rs`, and the linker already drops it: the browser does not contain the name `webrtcbin` or need `libgstwebrtc`.

Trial removal deletes `webrtc.rs` and `datachannel.rs`, 1,061 lines, and the crates `gstreamer-webrtc` and `gstreamer-sdp` with their two `-sys` crates. The `servo-media-gstreamer` crate still compiles, with its tests. The whole browser was not built that way. Two more things can probably go, but need a check on macOS and Windows, where Servo bundles GStreamer:

* the plugins `gstnice`, `gstdtls` and `gstwebrtc` in `common.rs.in`
* the libraries `gstwebrtc`, `gstwebrtcnice` and `gstsctp` in `python/servo/gstreamer.py`

This is a cleanup, so it is not an entry here. It is best sent upstream, because the series changes both files whenever the controller interface grows, and removing them there would make those patches smaller. Tracks do not need it either: [the plan](webrtc-gap-tracks.md#rtc-or-libwebrtc) uses libwebrtc.

## Known gaps

* `getUserMedia` gives `NotFoundError` where the specification wants `OverconstrainedError`.
* Constraints for video inside `audio`, and the reverse, should be ignored. With GStreamer they still limit the devices.
* An exact `frameRate` is ignored, because it goes into a caps field called `name`.
* With test sources, `MediaStream-MediaElement-srcObject`, `MediaStream-removetrack` and `MediaStreamTrack-MediaElement-disabled-video-is-black` time out. The last one fails because a disabled track still shows its picture.
* These belong to media capture. So does trying a real device.
* Only Linux x86_64 with GStreamer 1.24.2 was tested, and no connection to another browser from a GStreamer build. Streams from test sources were not tried with `libwebrtc`.
