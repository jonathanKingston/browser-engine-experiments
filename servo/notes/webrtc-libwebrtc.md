# libwebrtc as a WebRTC backend

This is step 0 of [the plan for tracks](webrtc-gap-tracks.md#plan): the peer connection and data channels that Servo already has, on libwebrtc instead of `rtc`. It adds no API and no media.

* **Result:** libwebrtc passes 59 of the 430 WebRTC and statistics pages, and `rtc` passes 49. That meets the condition in the plan.
* **State:** a Cargo feature, `libwebrtc`, that is off by default. `rtc` stays the default, and the default build only gains the limit on `send()`. [The switch for the scored builds](webrtc-libwebrtc-platforms.md#default) is prepared.
* **Still to decide:** whether data channels move to libwebrtc for good. Tracks need the same connection as the data channels, so the alternative is to keep both backends.

## Entries

* `rtcsendlimit` makes `send()` throw an `OperationError` when more than 16 MiB would wait to be sent. The specification asks for this error when there is no buffer space. libwebrtc closes a channel that goes over this limit, and Chromium throws at the same one. This changes the default build too.
* `rtclibwebrtc` adds the backend behind the feature.
* `rtclibtransports` [brings the backend up to date](#transports-certificates-and-statistics) with what the entries in between add to `rtc`.
* `rtctransceivers` adds [transceivers](webrtc-gap-tracks.md#step-1-transceivers), which only this backend has.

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

### Default build

The three entries on their own, after stage 1210, with `rtc` and four processes on the same 430 pages:

| Entry | Pages before and after | Assertions before and after |
| --- | ---: | ---: |
| `rtcsendlimit` | 58 | 1,127 / 3,520 |
| `rtclibwebrtc` | 58 | 1,127 / 3,520 |
| `rtclibtransports` | 88 | 1,440 / 3,521 |

No page or assertion changes. Two pages that fail in every run change status, also between runs of one build: `enumerateDevices-with-navigation.https.html` and `RTCRtpSender-maxFramerate.https.html`. The build of `rtclibtransports` has an earlier version of four files, which are tests or only compiled with libwebrtc.

These pages do not reach the limit of `rtcsendlimit`. A page that sent 400 messages of 64 KiB at once queued all 25 MiB before the entry. After it, `send()` throws once 16 MiB are waiting. The channel stays open, the 256 queued messages arrive, and sending works again.

## Building it

```sh
./mach build -r --media-stack dummy --features libwebrtc
```

* **Download.** The build script fetches [LiveKit’s prebuilt library](https://github.com/livekit/rust-sdks/releases/tag/webrtc-a6e4448), 156 MB, and checks its SHA-256. It needs `curl` and `unzip`. Set `LIBWEBRTC_DIR` to use an unpacked copy, for example without network access.
* **Compiler.** The library has its own libc++, which needs clang 21.1 or later. Ubuntu 24.04 has 18, and up to 20 in its archive. Set `LIBWEBRTC_CXX` to a newer one. Only the shim is compiled with it.
* **Size.** The binary grows from 237.5 MB to 243.8 MB, or from 259.8 MB to 266.1 MB after stage 1210, with no new shared libraries. The [25 MB measured earlier](webrtc-data-channels.md#libwebrtc) was for a separate program. The codecs that `rtctransceivers` needs add 10 MB to it.
* **Targets.** `rtclibplatforms` adds macOS and Linux arm64 to Linux x86_64. The build stops on others. [The page on platforms](webrtc-libwebrtc-platforms.md) says what was tested, and covers licenses, CI and the default.

## How it works

A C++ shim of about 790 lines has a plain C interface, and a driver of about 890 lines replaces the one for `rtc`. The `webrtc-sys` crate is not used: it aborts on a data channel label that is not UTF-8, and lacks interfaces that later steps need. With the shim, such a label arrives with replacement characters.

* Calls are posted to libwebrtc’s thread, and its callbacks only queue events. Neither side waits for the other, except when a connection ends.
* `bufferedAmount` and the ids of channels are reported from libwebrtc’s thread. Through the driver, another connection of the page could see the message or the channel first.
* Media sections are rejected, by an engine without codecs, unless `dom_webrtc_transceiver_enabled` is on. Without any engine, libwebrtc crashes on an offer that has media.
* Changing the fingerprint without an ICE restart is refused, which libwebrtc does not check. Invalid ICE credentials are refused before the description is applied, because libwebrtc reports some of them as an internal error.
* libwebrtc’s log is off, because it includes ICE passwords.

## Local addresses

Pages see one random `.local` name for each connection, as [with `rtc`](webrtc-gap-transports.md). Only names under `.local` are looked up, there is one IPv4 host candidate, and TCP candidates are off. `local_addresses_are_hidden` checks candidates and descriptions for addresses. It also checks that two connections with the same address have different foundations, because a foundation that depended only on the address would reveal it.

## Transports, certificates and statistics

The [22 entries after `rtclibwebrtc`](webrtc-data-channels.md#transports-certificates-statistics-and-workers) add these to `rtc`. `rtclibtransports` adds them to this backend: `sctp` with its DTLS and ICE transports, the selected candidate pair, certificates, `getStats()`, ICE restart, `iceTransportPolicy` and the `webrtc` directive of the Content Security Policy. With the feature on, the stages from `rtctransports` to the one before `rtclibtransports` do not compile. The default build does at every stage, and `rtclibtransports` does not change it.

The same 430 pages on two builds of `rtclibtransports`, after stage 1210, with [the saved comparison](../results/controls/rtclibtransports-libwebrtc.json.gz):

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| With `rtc` | 88 / 430 | 1,440 / 3,521 | 13 | 0 |
| With libwebrtc | 90 / 430 | 1,449 / 3,521 | 13 | 0 |

No page is lost, and the only lost assertion is the one in `RTCTrackEvent-fire.html` from above. `webrtc-stats/getStats-remote-candidate-ufrag.html` and `protocol/rtp-payloadtypes.html?interop-2026` pass only with libwebrtc. A second run with libwebrtc passed the same 90 pages and one assertion less. Most of the other 340 pages need tracks.

The wider set that the data channel stages use has 3,185 pages. The same two builds, with four processes and [their own comparison](../results/controls/rtclibtransports-libwebrtc-wide.json.gz):

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| With `rtc` | 1,796 / 3,185 | 46,680 / 60,430 | 131 | 0 |
| With libwebrtc | 1,798 / 3,185 | 46,689 / 60,430 | 131 | 0 |

It differs on the same eight pages as the smaller run, so nothing outside WebRTC changes. In five more runs of those pages, the results of each build repeated, except `enumerateDevices-with-navigation.https.html`. That page fails on both builds, and sometimes times out on either. The saved comparison also lists `blob-data.https.html`, whose results are the same in another order.

Data channels also connected to Chromium 159 on the same Linux machine, with each browser making the offer and with Chromium’s addresses hidden and visible. Messages of 256 KiB, an ICE restart from each side, statistics, certificates from IndexedDB and a channel in a worker all worked.

Of the 55 tests in `components/webrtc`, 54 pass with `rtc` and 49 with libwebrtc. The new ones that are ignored for libwebrtc:

* `channels_have_an_id_after_the_answer`: a peer that is the DTLS server gives its channels their ids when it connects, as in Chromium. `rtc` does so with the answer.
* `relay_only_can_end_before_the_first_negotiation_does` rolls back an offer, after which libwebrtc gathers nothing.
* `relay_only_takes_effect_with_an_ice_restart`: a change to `iceTransportPolicy` makes libwebrtc restart ICE with the next offer, as RFC 9429 section 4.1.18 asks. It keeps a direct pair that works until it fails.

What to know:

* **Order.** libwebrtc reports most changes from its signaling thread, but those of the DTLS and SCTP transports from its network thread. Passed on directly, they overtook the others: in 60 connections a page saw 19 different orders, such as SCTP connected before ICE was checking or before a channel had its id. The shim now sends them through the signaling thread.
* **Early checks.** libwebrtc starts to check when a check from the other peer overtakes its answer. The state stays `new` until there is a remote description.
* **ICE restart.** libwebrtc reports `checking` during a restart although the old pair still works. The driver leaves the state as it is. It may do that only for a connection that is already `connected`: ICE and DTLS can both be reported before a first connection is `connecting`, and an earlier version then skipped that state.
* **Statistics.** libwebrtc’s own JSON does not escape strings, and labels and candidates come from pages and other peers. The shim writes the JSON itself. The names of SRTP profiles are translated to the ones that WebRTC statistics use.
* **Unknown candidates.** For a moment, a remote candidate may be known only from its checks, because its `.local` name has not been resolved. In about one connection in ten, `getSelectedCandidatePair()` had no candidate line for it when the first message arrived. It had one 1.5 seconds later. Chromium 159 was as likely to have a different line, and kept it.

## Handover

`webrtc/protocol/handover-datachannel.html` replaces the remote peer by another one with a new certificate, during an ICE restart. It times out with this backend, and in Chromium 159 on the same machine.

Chromium’s log shows why. After the restart, the offerer still has a working pair to the first peer. It keeps that pair and drops the one to the second peer at once, so its DTLS handshake goes to the first peer and the second gets nothing. If the page closes the first peer, the handover completes after about three seconds.

This is in libwebrtc’s ICE. The cause has not been confirmed in a Servo build. A fix in the shim would have to remove the old pairs when an answer changes the fingerprint.

## With GStreamer

A browser with GStreamer uses the same crate, so it changes backend too. [It works](webrtc-gstreamer.md#gstreamer-and-libwebrtc): the same pages change as with the dummy backend, and nothing crashed.

Those runs found that `connectionState` often [skipped `connecting`](webrtc-gstreamer.md#a-missing-connecting-state). That is fixed.

## Not checked

* Any page with `rtcreusedid`, `rtcpriority` and `rtcdtlsrole` on this backend. The tests in `components/webrtc` ran with them on `rtclibtransports` at stage 1210, with LLVM 21.1.8: 50 pass and 6 are ignored, against 49 and 6 before. The browser was not built.

* A connection between two machines.
* Any target but Linux x86_64.
* The licence position. The archive has notices that a distributed build must include, and [codecs need a check](webrtc-gap-tracks.md#libwebrtc) before step 5.
* The first results come from builds on `workerfetchbody`. Those of `rtclibtransports` come from the end of the series.
