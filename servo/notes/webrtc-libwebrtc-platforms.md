# libwebrtc on other platforms, in CI and as the default

What it costs to build [the libwebrtc backend](webrtc-libwebrtc.md) on more than Linux x86_64, checked on 23 December 2026 with LiveKit’s `webrtc-a6e4448`.

## Recommendation

**Use libwebrtc for the scored runs on Linux x86_64 and macOS arm64.** The whole browser builds on both, and no page is lost on either. It is [the default](#default) there from `rtclibnotices` on.

It cannot be the default on every platform Servo supports, and `--webrtc rtc` still selects `rtc`. There is no archive for OpenHarmony, and the one for Windows does not fit Servo’s C runtime. `rtc` has to stay for those, or they lose WebRTC. [H.264](#h264) is on from `rtch264`. H.265 stays out.

| Cost | `rtc` | libwebrtc |
| --- | --- | --- |
| Platforms | All that Servo supports | Linux and macOS |
| Download for each clean build | None | 156 to 272 MB |
| Space for the unpacked archive | None | 0.7 GB on Linux x86_64, 1.2 GB on macOS arm64 |
| Compiler | Rust | On Linux also clang 21.1 or later. On macOS, Xcode |
| Release binary, Linux x86_64 | 265.5 MB | 281.7 MB, with codecs |
| Release binary, macOS arm64, without debug information | 224.0 MB | 234.5 MB, with codecs |
| Notices | From Cargo | Also those of the archive, by hand |
| Updates | Cargo | New checksums, and a rebuild of the shim against headers without a stable interface |
| Trust | Source on crates.io | Binaries built by LiveKit’s CI, with checksums but no signatures |

## Archives

All 11 digests are on GitHub’s release page. The nine that Servo could use were downloaded and match. Sizes are in MB (10⁶ bytes). The release has no signatures, attestations or checksum file, so a digest only shows that the file has not changed since.

| Archive | Zip | Library | C++ library | State |
| --- | ---: | ---: | --- | --- |
| `linux-x64` | 156 | 86 | Its own | Built and tested |
| `linux-arm64` | 172 | 65 | Its own | Shim compiled, not linked or run |
| `mac-arm64` | 272 | 721 | The system’s | Built and tested |
| `mac-x64` | 229 | 514 | The system’s | Read only |
| `win-x64` | 114 | 89 | MSVC | Does not fit |
| `win-arm64` | 113 | 78 | MSVC | Does not fit, read only |
| `android-arm64` | 162 | 54 | NDK 30 | Read only |
| `android-arm` | 160 | 56 | NDK 30 | Read only |
| `android-x64` | 163 | 58 | NDK 30 | Read only |
| `ios-device-arm64` | 224 | | | Not downloaded. Servo has no iOS port |
| `ios-simulator-arm64` | 224 | | | The same |

`rtclibplatforms` adds the checksums of the two macOS archives and of `linux-arm64`. The build still stops on other targets, with a message.

| Archive | SHA-256 |
| --- | --- |
| `linux-x64` | `f132b5744dc5b3d0a4a5cf5e06b8331a0a71fc955e73901cacb9f0ca027031fa` |
| `linux-arm64` | `a64d2f14e125e51ceb7a855527401df0d3fce21772c67e2aef95afff0caebdf3` |
| `mac-arm64` | `60a360bf5789ba95d3291b5f6686c4356cf64592f4bd41373ee59c6f45044546` |
| `mac-x64` | `201fcf2792e0a76bb8a33d3d64f455fbb1984b1da48dadb3ae812352966f229a` |
| `win-x64` | `464c2aff2ff84f78e08c205a21cff82ef093a2532cf0bd800bb34347a0f0360c` |
| `win-arm64` | `c261d5a05b6f9ae0daca9dcfd2e55cf64ea34a013f452c14f923c71c9120c030` |
| `android-arm64` | `7641a3e48fc13462a6cf1411e4fba21563c47c0087bc4806df105f5c05786a80` |
| `android-arm` | `bd6386ed51032faef73bd796c2794a54cda296375d983637743cfcc63b1b1db2` |
| `android-x64` | `a505a123f1a78861c1294868355da4b1efce55b6d74630dfd0bc787c46d0b514` |

### Linux arm64

The shim compiles with LLVM 21.1.8 and the headers in the archive. Linked with undefined symbols allowed, it needs only the system’s C, maths and thread libraries, the unwinder and the compiler’s runtime. It uses the same settings as x86_64. No arm64 machine or C library was available to finish the link.

### macOS

The tests of `components/webrtc` ran on a `macos-15` arm64 runner with this patch. With Xcode 16.4, 50 passed and 6 were ignored, the same as on Linux x86_64, and three more runs agreed. With Xcode 26.3 they passed too. The x86_64 archive was only tried with LLVM’s linker on Linux.

* **Compiler.** The archive uses the system’s libc++, so Xcode’s clang compiles the shim. It was built with the SDK of Xcode 26.0 for macOS 10.15 or later. Servo asks for 13.0.
* **Link order.** `sdk.o` holds LiveKit’s whole Objective-C SDK in one member. It is first in the archive and has a weak copy of a function of `std::string`. When the linker looks for that function there before libc++, it adds the member, and with it the codecs, camera and screen capture. In a trial link with `ld64.lld` this made 18.2 MB instead of 10.0 MB. The build script therefore names libc++ first and does not bundle the archive into the Rust library. With Xcode 16.4, the test binary then has no symbols of the codecs or of VideoToolbox’s encoder.
* **Frameworks.** AVFoundation, AudioToolbox, CoreAudio, CoreFoundation, CoreGraphics, Foundation and Security. Capture or hardware codecs will need `sdk.o` and more frameworks.
* **Symbol names.** LiveKit renames the symbols of BoringSSL and FFmpeg only on Linux. On the others, a second copy of OpenSSL, BoringSSL or FFmpeg that is linked statically would clash. Servo’s lock file has neither OpenSSL nor BoringSSL, and `aws-lc` has its own prefix.

### Windows

The objects are marked `RuntimeLibrary=MT_StaticRelease`, which is the static C runtime. Rust and Servo use the dynamic one, and MSVC’s linker refuses to mix C++ objects of both. It needs an archive built with the other setting, or all of Servo with `crt-static`. Neither was tried.

### Android and OpenHarmony

The Android archives are built with NDK 30, and Servo’s CI uses NDK 29. They call a function of libc++ that LiveKit says the static library of NDK 28 stopped exporting, so LiveKit ships a replacement for it. VP9 and H.264 are off. LiveKit publishes nothing for OpenHarmony.

## Licenses

This is a reading of the files, not legal advice.

**Notices.** Each archive has a `LICENSE.md` of about 200 KB, which differs between targets. A distributed build must include the notices of what it links. `cargo about` only sees crates, so `license.html` misses all of them. `rtclibnotices` therefore adds the whole file of the archive that was linked to `servo:license`, in builds with the feature. Two things to know:

* It lists FFmpeg under the texts of the GPL, versions 2 and 3, because LiveKit joins every license file of a project. The FFmpeg inside the libraries for Linux x86_64, macOS arm64 and Windows x86_64 says “LGPL version 2.1 or later” of itself.
* It omits WebRTC’s `PATENTS` file, and the characters in it are escaped for HTML.

Without media, the Linux build links WebRTC, Abseil, BoringSSL with Fiat, libsrtp, libyuv, libc++ and libc++abi, going by its symbols. All of these have permissive licenses.

**Codecs.** `rtctransceivers` links Opus, G.711, G.722, libvpx, libaom and dav1d. `rtch264` adds [H.264](#h264). The archives contain:

| | Linux | macOS | Windows | Android |
| --- | --- | --- | --- | --- |
| H.264 encoder, OpenH264 | Yes | Yes | Yes | No |
| H.264 decoder, FFmpeg | Yes | No, only VideoToolbox | Yes | No |
| AAC decoder, FFmpeg | Yes | No | Yes | No |
| H.265 enabled | Yes | Yes | Yes | Yes |

* **FFmpeg.** Linked statically, the LGPL asks for its notice, its source, and a way to relink with a changed copy. An open source Servo can meet that. A closed product that embeds Servo would have more to do.
* **H.264 and H.265 patents.** The licenses above give no rights to the patent pools. WebRTC’s `PATENTS` covers Google’s own patents only. Cisco is known to pay for the OpenH264 binaries that it distributes itself, which these are not. Its terms could not be read from here, so check them.
* **What we do.** H.264 is in from `rtch264` on. Whoever distributes a build decides whether that is right for them, and `LIBWEBRTC_H264=0` builds without it. H.265 is not used, but on macOS its code is linked with that for H.264. CI does not check the symbols.

## H.264

[RFC 7742](https://www.rfc-editor.org/rfc/rfc7742#section-5) says that a browser with WebRTC must have both VP8 and H.264 Constrained Baseline. `rtch264` adds it for libwebrtc, in three ways:

| | How | H.264 in descriptions and capabilities | H.264 code in the browser |
| --- | --- | --- | --- |
| On | The default | Yes | Yes |
| Off | `--pref dom_webrtc_h264_enabled=false` | No | Yes |
| Left out | Build with `LIBWEBRTC_H264=0` | No | No |

A connection keeps what it was created with when the preference changes. `rtc` has no media, so nothing changes there.

What each build has, by its symbols:

| | Linux x86_64 | macOS arm64 |
| --- | --- | --- |
| Encoder | OpenH264, linked | VideoToolbox, part of macOS |
| Decoder | FFmpeg, linked | VideoToolbox, part of macOS |
| Profiles | Baseline, Constrained Baseline and Main, and High 4:4:4 to receive | Constrained Baseline and High |
| Packetization modes | 0 and 1 | 1 |
| Also linked | FFmpeg’s decoders for AAC, MP3, FLAC, Vorbis, Opus and PCM, which its list of codecs names | All of libwebrtc’s Objective-C SDK, with H.265 and capturers for cameras and screens |
| Release binary | 290.0 MB to 293.2 MB | 243.2 MB without debug information, of which about 2 MB for H.264 |

* **Nothing uses what is also linked.** WebRTC only asks for H.264, and no code in Servo creates a capturer of the SDK. The other FFmpeg decoders cannot be left out without another archive, and the SDK is a single object file.
* **macOS has no other decoder.** The archive has an adapter for FFmpeg there that offers H.264, but not the decoder behind it, so frames could never be shown.
* **`servo:license`** shows the whole `LICENSE.md` of the archive with each choice. It has the notices of OpenH264 and FFmpeg, also for a build that has neither.

The same 774 pages as for [the default](#default), before and after `rtch264`. It follows [the entries for audio and video](webrtc-gap-tracks.md#step-5-audio-and-video), so pictures are really sent:

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| Linux x86_64, before | 483 / 774 | 5,271 / 6,733 | 15 | 0 |
| Linux x86_64, H.264 on | 490 / 774 | 5,283 / 6,733 | 15 | 0 |
| Linux x86_64, H.264 off | 483 / 774 | 5,271 / 6,733 | 15 | 0 |
| macOS arm64, H.264 on | 488 / 774 | 5,279 / 6,733 | 15 | 0 |
| macOS arm64, H.264 off | 480 / 774 | 5,268 / 6,733 | 16 | 0 |

* **Gained:** `RTCRtpParameters-codec.html?interop-2026`, `RTCRtpTransceiver-setCodecPreferences.html?interop-2026`, `protocol/additional-codecs.html`, `protocol/codecs-subsequent-offer.https.html`, `protocol/rtp-demuxing.html`, `protocol/video-codecs.https.html` and `simulcast/h264.https.html`. Chrome and Safari pass all seven. One more assertion passes in `protocol/h264-unidirectional-codec-offer.https.html`.
* **Lost:** nothing.
* **Off:** every page and every assertion is as before.
* **Again:** a second run on Linux with H.264 on has the same result for every assertion.
* **On macOS:** the same seven pages are gained, on a GitHub runner with macOS 15. Two pages that pass on Linux fail there with H.264 on and off: one that measures the size of pictures, at 5 pictures a second, and one that raises the jitter buffer of audio. `protocol/handover-torture.html` only timed out with H.264 off. A check in `RTCRtpSender-maxFramerate.https.html` only failed with it on, with VP8 at 16 pictures a second where it wants 20. VideoToolbox sends and receives the same profiles, so `h264-unidirectional-codec-offer` has nothing to test there.
* **Still failing:** `protocol/h264-fmtp-modifies-level.https.html` and both parts of `protocol/h264-profile-levels.https.html` need `requestVideoFrameCallback()`.

What to know:

* **VP8 stays first.** Pages only get H.264 if they or the other side prefer it.
* **OpenH264 has limits.** It sends no picture with a side under 16 pixels, or with more than 9,437,184 pixels, where VP8 does. It writes an error to the terminal for each one. Odd sizes lose a row or a column. The next picture that fits is sent again.

## Default

`replay_servo.py` and `servo_wpt.py` use libwebrtc from `rtclibnotices`, stage 1770, on. That stage completes the backend. Some earlier ones do not compile with it, so they keep `rtc`. `--webrtc` selects the other backend, and its build is saved as `STAGE-rtc` or `STAGE-libwebrtc`. The report records the backend, so a pair or a full run can’t mix the two. A full run may follow one with the other backend.

Builds from before this default have `rtc` under the plain name of their stage. `servo_wpt.py` reads the backend from the build and refuses the wrong one. Build such a stage again.

Sanitizer builds stay on `rtc`, because sanitizers can’t check a prebuilt library. So does the rooting lint: the feature changes no code in `components/script`. The build and sites workflows do too, because Ubuntu 24.04 has no clang 21.

With libwebrtc, `rtclibtracks` adds `dom_webrtc_transceiver_enabled` to the experimental features that the scored runs use. With `rtc`, a transceiver is never negotiated, so it stays off there.

Both backends after stage 2008, `hyphensproperty`, on Servo `158dd1a988` and Linux x86_64, on 774 pages: every WebRTC, capture and recording page, and others that the WebRTC entries change. [The comparison](../results/controls/hyphensproperty-rtc-libwebrtc.json.gz) is saved:

| Build | Pages | Assertions | Timeouts | Crashes | Run time, 4 processes | Binary |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `rtc` | 312 / 774 | 3,859 / 6,330 | 12 | 0 | 4 min | 273.0 MB |
| libwebrtc | 443 / 774 | 4,938 / 6,733 | 46 | 0 | 17 min | 289.6 MB |

A second run of each gave the same status on every page but one with `rtc`, `blob-data.https.html`, which fails either way. Of the 271 pages under `webrtc/`, `rtc` passes 66 and libwebrtc 174. Of the 178 there that Chrome and Safari both pass, `rtc` passes 50 and libwebrtc 135.

* **Gained:** 131 pages, of which 108 are under `webrtc/` and one under `webrtc-stats/`. The other 22 are variants of `MediaRecorder-peerconnection.https.html`. They stopped at `addTransceiver()`, and now pass because `MediaRecorder` refuses every format, which the test accepts. Nothing is recorded.
* **Lost:** no page, and three assertions. Two no longer run, because their pages now wait for media in an earlier test: `getStats succeeds on a closed peerconnection` and one in `bundle.https.html`. The third checks that a wrong `encodingComplexity` throws, and passed only because `addTransceiver()` was missing.
* **Worse:** 39 more pages time out, because they get further and then wait for media, and five no longer do. That is what makes the run longer. Three more pages end with an error. They passed no check before either.

The earlier comparisons follow.

Both backends at the end of the pending WebRTC entries, after stage 1504, on the same 571 WebRTC, capture and recording pages and others that the entries change, with [the saved comparison](../results/controls/rtclibnotices-rtc-libwebrtc.json.gz):

| Build, Linux x86_64 | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `rtc` | 198 / 571 | 2,876 / 4,993 | 17 | 0 |
| libwebrtc | 262 / 571 | 3,444 / 5,067 | 42 | 0 |

The same pages on macOS 15 arm64, on a GitHub runner, later and with `rtcparameters` as well, with [their own comparison](../results/controls/rtclibnotices-rtc-libwebrtc-macos.json.gz):

| Build, macOS arm64 | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `rtc` | 198 / 571 | 2,920 / 5,011 | 17 | 0 |
| libwebrtc | 286 / 571 | 3,782 / 5,367 | 47 | 0 |

Of the 271 pages under `webrtc/`, `rtc` passes 66 on both systems, and libwebrtc 128 on Linux and 152 on macOS. Of the 178 there that Chrome and Safari both pass, `rtc` passes 50, and libwebrtc 102 and 118. The difference between the two systems for libwebrtc is mostly `rtcparameters`, so it does not compare them.

The details are for Linux unless they name macOS:

* **Repeated:** a second libwebrtc run passed `protocol/handover-datachannel.html` too, and lost nothing.
* **Lost:** no page, and nine assertions. Six check that wrong `sendEncodings` throw, and passed because `addTransceiver()` was missing. Two no longer run, because their pages now wait for media in an earlier test. The last is in `RTCDataChannel-worker-GC.html`, which [passes at random](webrtc-data-channels.md) with either backend.
* **On macOS:** `rtc` passes the same 198 pages as on Linux. libwebrtc loses no page and three assertions. Two are those that no longer run, and one checks that a wrong `encodingComplexity` throws, which is not there yet.
* **Timeouts:** 31 more pages time out, because they get further and then wait for media or for what later steps add. Six no longer do.
* **The default build** does not change. It gave the same results before and after the two entries, except for `enumerateDevices-with-navigation.https.html`, which passes in some runs only.

## CI

The build script needs the archive and compiles the shim even for `cargo check`, so a job that only checks types saves little. `servo-webrtc` does not depend on SpiderMonkey, which keeps a full test cheap.

A step in the `verify` job of `servo.yml` runs `scripts/servo_webrtc.py` on pull requests, on the series that the job has already replayed. `ubuntu-latest` has clang 21.1.8, so no other compiler is downloaded. FreeType’s development files come from Ubuntu’s archive, because a dependency of the media crates needs them.

The script looks for changed patches that touch `components/webrtc` or the media crates that it uses, and does nothing if there are none. It then tests every stack of pending entries that holds a changed one. Stacks are tested apart because they can conflict until they are rebased. `rtclibtransports` is always included while it is pending, because the feature does not compile before it. After the entries land, a changed patch in the series tests the end of the series. If the feature is missing there, Cargo fails and says so.

| Cost | Amount | How it is known |
| --- | --- | --- |
| Build, cold, with the download | 86 s | Measured on 4 cores here, with Rust 1.97 |
| Tests | 8 s | The same |
| Archive, each run | 156 MB, 4 s | The same |
| Crates and Git sources | 1.2 GB unpacked, 6 s | The same |
| Build directory | 2.2 GB | The same |
| Cache | None | Restoring one would take about as long as it saves |

On GitHub, the step took 2 minutes and 52 seconds for one stack on [#451](https://github.com/jonathanKingston/browser-engine-experiments/pull/451), with Rust 1.99.1. Cargo built for 1 minute and 42 seconds of that, and the tests took 8 seconds. The whole `verify` job took 16 minutes, most of it to replay the series, so its limit is now 30. Here, a second stack added about 25 seconds. The repository is public, and GitHub’s documentation says that standard runners are free there.

The same test on macOS took 13.5 minutes on the runner’s 3 cores: 8.6 to replay the series and 4.6 to build and test, of which Cargo took 2.9. It would need a job of its own. Run it by hand when the archive or the build script changes.

It would catch a patch that breaks the shim, the driver or their tests. It would not catch a page that breaks, a build with the feature of the whole browser, or anything on macOS. The stages between `rtctransports` and `rtclibtransports` still do not compile with the feature, so it tests the end of each stack and not each stage.

## Not checked

* A full run with libwebrtc on macOS.
* Linking and running on Linux arm64 and macOS x86_64.
* Whether the archives can be reproduced from LiveKit’s scripts.
* H.264 on Linux arm64, whose archive has the same encoder and decoder, and on macOS x86_64.
* Cisco’s terms for OpenH264, and FFmpeg’s own checklist for the LGPL. Both sites were out of reach.
