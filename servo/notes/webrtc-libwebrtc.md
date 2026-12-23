# libwebrtc as a WebRTC backend

This is step 0 of [the plan for tracks](webrtc-gap-tracks.md#plan): the peer connection and data channels that Servo already has, on libwebrtc instead of `rtc`. It adds no API and no media.

* **Result:** libwebrtc passes 59 of the 430 WebRTC and statistics pages, and `rtc` passes 49. That meets the condition in the plan.
* **State:** a Cargo feature, `libwebrtc`, that is off by default. `rtc` stays the default, and the default build only gains the limit on `send()`.
* **Still to decide:** whether data channels move to libwebrtc for good. Tracks need the same connection as the data channels, so the alternative is to keep both backends.

## Entries

* `rtcsendlimit` makes `send()` throw an `OperationError` when more than 16 MiB would wait to be sent. The specification asks for this error when there is no buffer space. libwebrtc closes a channel that goes over this limit, and Chromium throws at the same one. This changes the default build too.
* `rtclibwebrtc` adds the backend behind the feature.

## Results

The same 430 pages, on Linux x86_64 with the dummy media backend and three processes:

| Build | Pages | Assertions | Timeouts |
| --- | ---: | ---: | ---: |
| `workerfetchbody`, with `rtc` | 49 | 1,019 | 17 |
| `rtclibwebrtc`, feature off | 49 | 1,019 | 17 |
| `rtclibwebrtc`, feature on | 59 | 1,092 | 15 |

[The update of `rtc`](https://github.com/jonathanKingston/browser-engine-experiments/pull/321) measured 54 pages and 1,076 assertions for its three entries. That was a separate run on an earlier base.

No page is lost and nothing crashed. Two pages now time out while they wait for tracks:

* `RTCTrackEvent-fire.html` loses one assertion. It accepts an error, and `rtc` rejected the whole offer.
* `protocol/ice-state.https.html` passed nothing before either.

The `send-close` pages take 0.2 to 0.8 seconds instead of 1.6 to 2.6.

Of the 36 tests in `components/webrtc`, 34 pass with `rtc` and 33 with libwebrtc. libwebrtc passes the two that are ignored for `rtc`, and these three are ignored for libwebrtc:

* `a_local_offer_can_follow_a_rollback`: after a local offer is rolled back, libwebrtc gathers no candidates for the next one. Chromium 159 does the same.
* `a_remote_offer_can_follow_a_rollback`: answering an offer can fail with “Failed to start SCTP transport” if an earlier remote offer was rolled back. The same steps worked in Chromium 159 when tried by hand, so this may be ours. The cause is not known.
* `local_descriptions_offer_trickle_ice_once`: libwebrtc writes `ice-options` for each media section instead of once for the session. Chromium does the same.

Four tests expected the exact output or timing of `rtc` and now accept both.

## Building it

```sh
./mach build -r --media-stack dummy --features libwebrtc
```

* **Download.** The build script fetches [LiveKit’s prebuilt library](https://github.com/livekit/rust-sdks/releases/tag/webrtc-a6e4448), 156 MB, and checks its SHA-256. It needs `curl` and `unzip`. Set `LIBWEBRTC_DIR` to use an unpacked copy, for example without network access.
* **Compiler.** The library has its own libc++, which needs clang 21.1 or later. Ubuntu 24.04 has 18, and up to 20 in its archive. Set `LIBWEBRTC_CXX` to a newer one. Only the shim is compiled with it.
* **Size.** The binary grows from 237.5 MB to 243.8 MB, with no new shared libraries. The [25 MB measured earlier](webrtc-data-channels.md#libwebrtc) was for a separate program. This will grow when codecs are added.
* **Targets.** Only Linux x86_64 has a checksum, so the build stops on others. LiveKit publishes more, which are untested here.

## How it works

A C++ shim of about 790 lines has a plain C interface, and a driver of about 890 lines replaces the one for `rtc`. The `webrtc-sys` crate is not used: it aborts on a data channel label that is not UTF-8, and lacks interfaces that later steps need. With the shim, such a label arrives with replacement characters.

* Calls are posted to libwebrtc’s thread, and its callbacks only queue events. Neither side waits for the other, except when a connection ends.
* `bufferedAmount` and the ids of channels are reported from libwebrtc’s thread. Through the driver, another connection of the page could see the message or the channel first.
* Media sections are rejected, by an engine without codecs. Without any engine, libwebrtc crashes on an offer that has media.
* Changing the fingerprint without an ICE restart is refused, which libwebrtc does not check. Invalid ICE credentials are refused before the description is applied, because libwebrtc reports some of them as an internal error.
* libwebrtc’s log is off, because it includes ICE passwords.

## Local addresses

Pages see one random `.local` name for each connection, as [with `rtc`](webrtc-gap-transports.md). Only names under `.local` are looked up, there is one IPv4 host candidate, and TCP candidates are off. `local_addresses_are_hidden` checks candidates and descriptions for addresses. It also checks that two connections with the same address have different foundations, because a foundation that depended only on the address would reveal it.

## Not checked

* A connection between two machines, or to another browser.
* A build with GStreamer, which uses the same crate and so changes backend too, and any target but Linux x86_64.
* The licence position. The archive has notices that a distributed build must include, and [codecs need a check](webrtc-gap-tracks.md#libwebrtc) before step 5.
* The pages on the current end of the series. Both results come from builds on `workerfetchbody`. The tests of `components/webrtc` ran on `svgimagesize`, after `rtcsdpchecks`.
