# WebRTC tracks and transceivers: what is missing

An investigation of the `webrtc/` pages that fail with WebRTC on because tracks and transceivers are missing. Steps [1](#step-1-transceivers), [2](#step-2-local-tracks), [3](#step-3-codecs-and-parameters) and [4](#step-4-transports-dtmf-and-statistics) of the plan are in the series. [Step 5](#step-5-audio-and-video), media, is seven pending entries. It builds on [the data channel work](webrtc-data-channels.md) and uses the results of `rtcenable`.

* Most of the gap needs no media. Of 180 pages, 100 only need the JavaScript objects and session descriptions, 29 also need a connection, and 45 need RTP to flow. The other 6 need something else.
* `dom_webrtc_transceiver_enabled` should stay off with `rtc`, which never negotiates a transceiver. With libwebrtc, [the scored runs](webrtc-libwebrtc-platforms.md#default) turn it on.
* `rtc` 0.21.4 can carry RTP, but its offers and answers do not follow the specification closely enough for these pages. We would have to write that layer ourselves.
* **Recommendation:** use libwebrtc for tracks and media, if a prebuilt C++ library is acceptable. Otherwise keep `rtc` for the transport and write the negotiation layer in Servo. [The choice](#rtc-or-libwebrtc) comes before the first patch.
* The smallest useful first patch is `addTransceiver`, the objects it returns and their media sections. At most 35 pages depend on nothing else.

## Counts

"Either" is the number of pages that Firefox or Safari passes, and "both" the number that both pass. `webrtc/simulcast` is counted under [later areas](#what-the-later-areas-need).

| Failing pages | Pages | Either | Both |
| --- | ---: | ---: | ---: |
| All of `webrtc/` | 225 | 197 | 144 |
| Use tracks, transceivers or codecs | 180 | 159 | 116 |
| The rest: transports, data channels, certificates, back/forward cache | 45 | 38 | 28 |

The request for this investigation counted 160, 140 and 103 from path patterns. Paths miss pages such as `RTCDtlsTransport-state.html` and `RTCIceTransport.html`, which call `addTransceiver`. The 180 were chosen by searching each page’s own source for the interfaces. They overlap the transport and statistics investigation: 38 of them also need work from it (step 4, except the 5 pages for DTMF, sources and jitter targets), and so do 21 of the media pages.

| What the page needs | Pages | Either | Both | Failing assertions |
| --- | ---: | ---: | ---: | ---: |
| Objects, descriptions and candidate gathering | 100 | 94 | 69 | 578 |
| A connection, but no media | 29 | 25 | 20 | 153 |
| RTP | 45 | 39 | 27 | 196 |
| Something else | 6 | 1 | 0 | 287 |

The six are the two `idlharness` pages, which need every interface, `historical.html?rest`, which wants old members removed, `RTCPeerConnection-onicecandidateerror.https.html`, which needs STUN or TURN, and two pages that need H.264 or H.265 profiles that the Chromium used here did not offer.

An assertion that never ran because an earlier one stopped the page may be missing from the counts.

### How the pages were classified

Chromium 159 ran every page three times over: normally, with all UDP dropped, and with only RTP and RTCP dropped. Dropping packets left the page unaware of the change. A page that still passes without UDP needs no connection. One that passes only without RTP needs a connection but no media.

This classified 124 of the 180 pages. Pages that passed only with connections or media were run again with a 65 second limit, and none changed. The other 56 do not fully pass in Chromium here, so they were classified by reading the test and its failing assertions. Treat those as less certain. Some of them, such as `RTCPeerConnection-iceGatheringState.html`, failed because gathering never finished in the isolated network, not because of Chromium.

### Failure messages

The 239 failing pages of `webrtc/`, simulcast included, ran again on a new Linux build of `rtcenable`. All 601 assertion passes were reproduced. One page differed: `RTCCertificate-postMessage-to-workers.https.html` timed out. Nearly every track page stops at the first missing method, mostly `addTransceiver`, then `addTrack`. This hides what the page needs next, so the messages alone understate the work.

16 pages, all on insecure origins, fail with `navigator.mediaDevices.getUserMedia is not a function`. They want a generated video track. The shared helper makes one with `canvas.captureStream`, which is behind `dom_canvas_capture_enabled`, and falls back to `getUserMedia` without it.

## What Servo has

`dom_webrtc_transceiver_enabled` adds `addTransceiver`, `RTCRtpSender` and `RTCRtpTransceiver`. [Upstream added them in 2020](https://github.com/servo/servo/pull/27265) as stubs:

* `addTransceiver` ignores its first argument and returns an object that the connection does not keep. Offers have no media section.
* `direction` stores a value. `getParameters` returns empty lists and `setParameters` resolves without doing anything.
* There is no receiver, `mid`, `currentDirection`, `stop`, `sender.track`, `addTrack`, `getSenders` or `getTransceivers`.
* `RTCTrackEvent` only has `track`. `MediaStreamTrack` lacks `stop`, `enabled`, `muted`, `readyState` and its events, and `MediaStream` lacks `id`, `active` and its events.

One run of the 239 pages with and without the preference, both at the same time:

| Preference | Pages | Assertions | Timeouts | Test time |
| --- | ---: | ---: | ---: | ---: |
| Off | 0 | 601 | 11 | 10.5 min |
| On | 9 | 659 | 29 | 19 min |

It gained 70 assertions and lost 12. The gains are misleading. `recvonly-transceiver-can-become-sendrecv.https.html` and `protocol/handover.html`, for example, exchange descriptions without media and never check for it. Turning it on would also tell pages that transceivers work. Replace the stub instead.

## `rtc` or libwebrtc

### `rtc`

`rtc` has RTP and SRTP, packetizers for Opus, VP8, VP9, AV1, H.264 and H.265, retransmission, a jitter buffer and congestion control. It has no encoders or decoders. The WebCodecs stages have some, but only with GStreamer. The dummy media backend that the runs use has none.

The problem for these pages is negotiation. A small program called 0.21.4 directly:

| Step | Specification | `rtc` 0.21.4 |
| --- | --- | --- |
| `addTransceiver("audio")` with the default `sendrecv` | Works without encodings | Error |
| `addTransceiver` with `inactive` | Works | Error |
| Create an offer without applying it | `mid` stays null | `mid` is set |
| Add a track, then remove it | The sender stays, with a null track | The sender is gone |
| Apply a remote offer with a track | `track` event follows at once | Nothing until the first RTP packet |
| Stop a transceiver, then make an offer | The section is rejected with port 0, and can be reused | The section stays, as `inactive`, and is not reused |
| Remote offer without `a=mid` | Accepted | Error |
| Remote offer with an unknown media type | Accepted, and that section is rejected | Error |
| Remote offer without a bundle group | Each section gets its own transport | The answer rejects the audio section |

The driver already works around `rtc` for offers without media and for checking descriptions, and `rtc` rejects separate ICE credentials per section. Extending that approach to transceivers would mean keeping two models in step. It is safer for Servo to own the transceivers and write and read the descriptions itself, and to give `rtc` only what its transport needs. Whether `rtc` accepts such descriptions in every case is untested. It appears to handle bundled media only, so `max-compat`, unbundled peers and `split.https.html` would remain gaps.

### libwebrtc

Chromium’s negotiation is libwebrtc’s, and Chromium passes 124 of the 180 pages here. That includes 77 of the 100 that need no connection and 30 of the 45 that need RTP. It also brings codecs, a jitter buffer, statistics and simulcast, which [the later areas](#what-the-later-areas-need) need. These are results for Chromium, not for libwebrtc inside Servo.

`webrtc-sys` 0.4.2 exposes senders, receivers, transceivers, capabilities, parameters, statistics and frame transforms. These costs come with it:

* It has no DTMF, contributing sources, DTLS or ICE transport objects, or certificates. Those need our own C++ bindings.
* The build downloads a prebuilt library for each target. The one for Linux x86_64 is a 156 MB archive with an 86 MB static library. Building libwebrtc ourselves needs Chromium’s tools.
* The Linux library is built with FFmpeg’s `Chrome` branding, H.264 and H.265. See [what each build has](webrtc-libwebrtc-platforms.md#h264).
* The [earlier comparison](webrtc-data-channels.md#libwebrtc) measured 25 MB of growth against 5 MB, and a data channel label that is not UTF-8 aborted the process.
* `rtclocaladdress` hides local addresses through `rtc`. It would have to be done again for libwebrtc, and checked before use.

### Side by side

| | `rtc` with our own negotiation | libwebrtc |
| --- | --- | --- |
| 100 pages without a connection | We write and maintain the negotiation | Comes with the library |
| 45 pages with RTP | Needs encoders, decoders and playout in the test build | Comes with the library |
| Later areas | Simulcast and encoded transforms are more of our work | Mostly bindings |
| Data channels | Done | Move them, or keep two backends |
| Language, build and size | Rust, 5 MB | C++, prebuilt download, 25 MB |
| Memory safety | Mostly Rust | Network input parsed in C++ |

libwebrtc is the smaller amount of work and the higher ceiling. `rtc` is the better choice if a Rust-only build matters more than media, or if stopping after step 4 is acceptable. Do not start with `rtc` negotiation and plan to move later, because the largest piece of our own work would be thrown away.

`rtci`, a fork of `rtc`, is the third candidate. An upstream proposal suggests it. Reading its 1.1.0 source shows that `addTransceiver` accepts the default direction and that it has receive jitter buffers and codecs in companion crates. It was first published on 24 November 2026, has one maintainer and had 30 releases in its first month. It has not been built or run here. Look again when it has settled.

## Upstream

As of 22 December 2026:

* No merged or open pull request that implements tracks or transceivers was found. The search read the first page of results only. [The request for them](https://github.com/servo/servo/issues/26860) dates from 2020.
* [Enabling WebRTC](https://github.com/servo/servo/issues/41396) is on the roadmap, assigned and active. It says libwebrtc is “probably the way to go” but leaves the choice open. The configuration, description attributes and server checks of `RTCPeerConnection` merged between 20 and 22 December.
* Upstream now has its own `components/webrtc`, a backend whose methods do nothing yet. Ours has the same path, so the next rebase will conflict.
* [A proposal for `rtci`](https://github.com/servo/servo/issues/50945) was opened on 18 December, with no decision.
* [A large pull request](https://github.com/servo/servo/pull/49330) with transceivers on GStreamer was closed in October without merging.

Ask upstream which backend it expects before starting. The answer decides how much of this could ever be shared.

## Plan

Pages are the ones left after the earlier steps, and an upper limit: each also has to get everything else right. **Expected pages and sizes are estimates**, judged from the page sources and from `webrtcbackend`, which added about 3,200 lines, and `rtcnegotiation`, which added about 800.

| Step | Upper limit | Either | Expected | Added lines, libwebrtc | Added lines, `rtc` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0. Move the peer connection to libwebrtc | 0 | 0 | 0 | 2,000–3,000 | None |
| 1. Transceivers and SDP | 35 | 32 | 22–28 | 1,500–2,500 | 3,500–5,000 |
| 2. Local tracks | 24 | 23 | 15–20 | 800–1,500 | 800–1,500 |
| 3. Codecs and parameters | 27 | 25 | 15–22 | 600–1,000 | 1,200–2,000 |
| 4. Transports, connection state, ICE restart, DTMF, statistics | 43 | 39 | 20–30 | 1,500–2,500 | 2,500–4,000 |
| 5. Media | 45 | 39 | 25–35 | 1,500–2,500 | 5,000 or more |

1. **Transceivers and SDP.** `addTransceiver` with a kind, senders, receivers, `getTransceivers`, `mid`, `direction`, `currentDirection`, `stop`, remote transceivers, `ontrack` with streams, rollback and `negotiationneeded`. It is the first patch either way.
2. **Local tracks.** `addTrack`, `removeTrack`, `replaceTrack`, `setStreams`, the missing members of `MediaStreamTrack` and `MediaStream`, and `canvas.captureStream`. The media capture investigation needs the same members, so agree who adds them.
3. **Codecs and parameters.** `getCapabilities`, `setCodecPreferences`, `getParameters` and `setParameters`. No frame has to be encoded.
4. **The rest without media.** Most of this belongs to the transport and statistics investigation. 28 pages need transports, connection state, certificates or ICE restart, 10 need statistics, and 5 need DTMF, contributing sources or a jitter buffer target.
5. **Media.** Encoding, decoding, playing remote tracks in `<video>` and `<audio>`, and the statistics of 21 of these pages. Remote tracks must also reach the dummy media backend, or the runs will not see the gain.

Steps 1 to 3 have at most 86 pages, of which Firefox or Safari passes 80.

## Step 1: transceivers

`rtctransceivers` carries out step 1 on [the libwebrtc backend](webrtc-libwebrtc.md). It replaces the stub behind `dom_webrtc_transceiver_enabled`, which stays off, and needs the `libwebrtc` feature. The same 430 pages after stage 1289, on Linux x86_64 with the dummy media backend and four processes, with [the saved comparison](../results/controls/rtctransceivers-libwebrtc.json.gz) of the first and last rows:

| Build with libwebrtc | Preference | Pages | Assertions | Timeouts |
| --- | --- | ---: | ---: | ---: |
| `rtclibtransports` | Off | 103 | 1,591 / 3,577 | 16 |
| `rtclibtransports`, the stub | On | 114 | 1,654 / 3,577 | 41 |
| `rtctransceivers` | Off | 102 | 1,591 / 3,577 | 12 |
| `rtctransceivers` | On | 142 | 1,903 / 3,577 | 17 |

* **Gained:** 39 pages, and none is lost or crashes. 29 are among the 35 of step 1, where 22 to 28 were expected. Seven belong to later steps, and three were not listed.
* **Lost:** six assertions that a `TypeError` is thrown for wrong `sendEncodings`. They passed because the method was missing. Step 3 checks the encodings.
* **Off:** the difference is `enumerateDevices-with-navigation.https.html`, which passes in some runs only and has no connection.
* **Rebased since:** the entry now follows `rtcdtlsrole`, at the end of the series after stage 1299. With the preference on, that build passes 144 pages. The two more are `protocol/dtls-setup.https.html` and `webrtc-priority/RTCPeerConnection-ondatachannel.html`, which the entries before it are for.
* **Added lines:** 1,728, of which 187 are tests.

The default build, with `rtc` and the preference off, passes the same 101 pages and 1,582 assertions before and after. It grows by 0.1 MB.

What to know:

* **Who does what.** Script owns the objects and decides when negotiation is needed. libwebrtc matches transceivers with media sections and reports the state of all of them with each description. Script changes the objects in the same task as the descriptions, so a page never sees one without the other.
* **The preference needs libwebrtc.** With `rtc`, `addTransceiver()` returns an object that is never negotiated, and `negotiationneeded` fires again after each answer.
* **Codecs.** Descriptions offer Opus, G.722, PCMU, PCMA, VP8, VP9 and AV1, although nothing is encoded. [`rtch264`](webrtc-libwebrtc-platforms.md#h264) adds H.264 later, which `protocol/codecs-subsequent-offer.https.html` needs. The binary of the measured build grows from 253.4 MB to 263.1 MB. The default build has no codecs.
* **Tracks.** Remote tracks stay muted. `addTransceiver()` accepts a local track and `sender.track` returns it, but it is not sent.
* **Stopping before an offer.** A transceiver that is stopped before it was in any description stays in the list, and `negotiationneeded` fires after every answer. The specification says so. A page that always answers the event with an offer would not stop.

Four step 1 pages, besides the one for H.264, still fail:

| Page | Missing |
| --- | --- |
| `RTCConfiguration-bundlePolicy.html` | The policy does not reach libwebrtc. Its `balanced` also gathers for a second audio section. This belongs with the transports of step 4. |
| `RTCPeerConnection-description-candidate-replaced.https.html` | A candidate should replace the description object. Ours changes it, with data channels too. |
| `RTCPeerConnection-setRemoteDescription-offer.html?rest` | libwebrtc calls a repeated `msid` a syntax error, so the page gets an `RTCError` and not an `OperationError`. |
| `protocol/missing-fields.html` | `addTrack()`. It passes with [step 2](#step-2-local-tracks). |

`RTCDataChannel-send.html` needs no transceivers after all. It sends a message longer than `maxMessageSize`.

`components/webrtc` has six new tests, for libwebrtc only: states after an offer and an answer, a new direction, stopping and reusing a section, rollback, a connection without data, and unknown ids. Outside WPT, a page tried 60 transceivers, wrong kinds and directions, stream ids that are 100,000 characters long, contain spaces or are not ASCII, and closing the connection inside events.

## Step 2: local tracks

`rtclocaltracks` adds `addTrack()`, `removeTrack()`, `replaceTrack()`, `setStreams()` and the options `offerToReceiveAudio` and `offerToReceiveVideo`. `canvas.captureStream()` was there already. The members that `MediaStreamTrack` lacks come with the media capture work. The same 430 pages after stage 1299, on libwebrtc with the preference on, with [the saved comparison](../results/controls/rtclocaltracks-libwebrtc.json.gz):

| Build with libwebrtc | Pages | Assertions | Timeouts |
| --- | ---: | ---: | ---: |
| `rtctransceivers` | 144 | 1,907 / 3,577 | 17 |
| `rtclocaltracks` | 166 | 2,246 / 3,933 | 41 |

* **Gained:** 22 pages, and none is lost or crashes. Of the 24 pages of step 2, 19 pass now, where 15 to 20 were expected. A second run had the same totals.
* **Timeouts:** 24 more pages time out. They stopped at `addTrack()` before, and now wait for media or for what later steps add.
* **Lost:** three assertions, in `RTCPeerConnection-getStats.https.html?interop-2026` and `protocol/bundle.https.html?rest`. Both pages now time out in an earlier test, so these do not run.
* **Added lines:** 763, of which 79 are tests.

The default build, with `rtc` and the preference off, passes 102 pages and 1,584 assertions. Before step 1 and the entries that `rtctransceivers` now follows, those were 101 and 1,582. The one page more is `webrtc-priority/RTCPeerConnection-ondatachannel.html`, which `rtcpriority` is for.

What to know:

* **Nothing is sent yet.** libwebrtc gets a silent audio track or a video track without frames in place of each local track, because its negotiation treats a sender without a track as unused. [Step 5](#step-5-audio-and-video) passes on the content. `replaceTrack()` accepts any track of the right kind, whatever was negotiated.
* **Offers use added tracks.** Only a transceiver from `addTrack()` can answer for a section of a remote offer. libwebrtc knows which ones are, so `addTrack()` is a command of its own in the backend.
* **`addTrack()` during `setRemoteDescription(offer)`** adds a second transceiver, where the specification uses one. libwebrtc has matched the offer before it hears of the track. One assertion of `RTCPeerConnection-addTrack.https.html` checks this.

Five step 2 pages still fail:

| Page | Missing |
| --- | --- |
| `RTCPeerConnection-setRemoteDescription-simulcast.https.html` | libwebrtc does not use an existing transceiver for a simulcast offer. |
| `legacy/RTCRtpTransceiver-with-OfferToReceive-options.optional.https.html` | `RTCRtpTransceiver.stopped`, which is no longer in the specification. |
| `legacy/onaddstream.https.html` | The `addstream` event, which is no longer in the specification. |
| `protocol/ice-state.https.html` | The `disconnected` state, from step 4. |
| `receiver-track-live.https.html` | Media, from step 5. |

`components/webrtc` has four new tests, for libwebrtc only: a remote offer that uses an added track, a track on an existing transceiver, rollback, and changed streams. Outside WPT, a page tried 100 tracks, 200 streams, senders of another connection, tracks of the wrong kind, closing the connection during `replaceTrack()`, and a sender whose frame is gone.

## Step 3: codecs and parameters

`rtcparameters` adds `getCapabilities()` and `getParameters()` to senders and receivers, `setParameters()`, `setCodecPreferences()`, and the `sendEncodings` of `addTransceiver()`. The same 430 pages after stage 1504, on libwebrtc with the preference on, with [the saved comparison](../results/controls/rtcparameters-libwebrtc.json.gz):

| Build with libwebrtc | Pages | Assertions | Timeouts |
| --- | ---: | ---: | ---: |
| `rtclocaltracks` | 168 | 2,247 / 3,933 | 40 |
| `rtcparameters` | 190 | 2,445 / 3,933 | 44 |

* **Gained:** 22 pages, and none is lost or crashes. Of the 27 pages of step 3, 20 pass now, where 15 to 22 were expected. A second run had the same totals.
* **Timeouts:** four more simulcast pages time out, because they now get as far as waiting for video.
* **Lost:** one assertion, in `protocol/simulcast-answer.html`. It passed because `setParameters()` did nothing. libwebrtc offers a disabled encoding as `~rid`, which the test does not allow.
* **Added lines:** 1,932, of which 279 are tests. That is more than the 600 to 1,000 expected. The checks of the specification are written in Servo, because libwebrtc makes them too late to throw the right errors.

The default build, with `rtc` and the preference off, passed 103 pages and 1,584 assertions before and 102 and 1,583 after. The difference is `mediacapture-streams/enumerateDevices-with-navigation.https.html`, which times out now and then. Repeated 30 times on each build, it timed out three times on both.

What to know:

* **The encoder has nothing to follow** until [step 5](#step-5-audio-and-video) sends tracks. libwebrtc has the parameters.
* **There was no H.264** when this was measured, only VP8, VP9 and AV1 for video. Pages that want it failed, and some said that `clockRate` is missing. [`rtch264`](webrtc-libwebrtc-platforms.md#h264) adds it.
* **Simulcast has libwebrtc's limits.** There are at most three encodings, and a `rid` has at most 16 letters and digits. A remote offer never adds simulcast to an existing transceiver. An offer with fewer encodings removes the others at once, instead of with the answer, and a rollback does not bring them back. The parameters show what libwebrtc really has.
* **`rtcp.cname` is empty** until a description is set for a sender with a track, because libwebrtc does not choose it earlier.
* **A `maxFramerate` of 0** is a `RangeError` in `addTransceiver()`, as in the specification. One assertion of `RTCRtpParameters-maxFramerate.html` wants it to work. `setParameters()` accepts it.

Seven step 3 pages still fail:

| Page | Missing |
| --- | --- |
| `RTCPeerConnection-addTransceiver.https.html?rest`, `RTCPeerConnection-transceivers.https.html` | `RTCRtpTransceiver.stopped`, which is no longer in the specification. |
| `RTCRtpParameters-codecs.html?rest` | Three things. It wants another error for parameters without `codecs`, and codecs for a receiver whose transceiver only sends, both against the specification. libwebrtc also sorts and completes the parameters of a remote codec. |
| `RTCRtpParameters-maxFramerate.html` | The 0 above. |
| `RTCRtpTransceiver-setCodecPreferences.html?interop-2026` | H.264. It passes with `rtch264`. |
| `protocol/simulcast-answer.html` | The `~rid` above. |
| `protocol/video-codecs.https.html` | H.264. It passes with `rtch264`. |

`components/webrtc` has seven new tests. Six are for libwebrtc only: capabilities, preferences, negotiated parameters, changed encodings, and simulcast in an offer and in an answer. Outside WPT, a page tried 1,000 encodings, 10,000 preferred codecs, limits from 5e-324 to 1e308, every kind of invalid `rid`, changed read-only parameters, and closing, stopping or negotiating during `setParameters()`.

## Step 4: transports, DTMF and statistics

Eight entries. Each follows the one before it, and the first follows `rtcicecandidateerror`. They were measured one by one directly after `rtcparameters`:

| Entry | What it adds | Pages | Assertions | Timeouts |
| --- | --- | ---: | ---: | ---: |
| `rtcparameters` | The step before | 190 | 2,445 | 44 |
| `rtcmediatransports` | `transport` of senders and receivers | 201 | 2,501 | 46 |
| `rtcbundlepolicy` | `bundlePolicy` in the backend | 202 | 2,504 | 46 |
| `rtcdtmf` | `RTCRtpSender.dtmf` | 207 | 2,549 | 46 |
| `rtcicerole` | `RTCIceTransport.role` is `unknown` before the answer | 207 | 2,552 | 46 |
| `rtcendofcandidates` | An `icecandidate` event for the end of each transport’s candidates | 208 | 2,552 | 46 |
| `rtctransportstats` | Every transport in `getStats()` | 208 | 2,551 | 46 |
| `rtctrackstats` | `getStats()` of senders and receivers, and `getStats(track)` | 210 | 2,559 | 48 |
| `rtcjitterbuffertarget` | `RTCRtpReceiver.jitterBufferTarget` | 211 | 2,574 | 48 |

These are the same 430 pages with 3,933 assertions, after stage 1504, on libwebrtc with the preference on. Each entry has a saved comparison with the one before it, such as [that of `rtcmediatransports`](../results/controls/rtcmediatransports-libwebrtc.json.gz).

* **Gained:** 21 pages, and none is lost or crashes. Of the 43 pages of step 4, 31 pass now, against 10 after step 3. The plan expected 20 to 30 more.
* **Timeouts:** four more pages time out than after step 3, because they now get as far as waiting for media: `helper-test`, `protocol/handover-media.html`, `RTCRtpParameters-codec.html?interop-2026` and `rtp-stats-lifetime.https.html`.
* **`rtctransportstats` gains nothing in WPT.** No page asks for the statistics of several transports. Its tests are in `components/webrtc`.
* **Added lines:** 1,760, of which 250 are tests, where 1,500 to 2,500 were expected.

The rows up to `rtctransportstats` were measured before the last correction to `rtcmediatransports`, which tracks the ICE credentials of all transports, so that `restartIce()` waits for each. The last row includes everything.

**Rebased since:** the entries now follow `rtciceservers` and `rtcicecandidateerror`, which add [STUN and TURN](webrtc-gap-stun-turn.md). Only imports, the statistics of candidates and tests had to be merged. Every entry was built again, but only the ends were measured, with [their own comparison](../results/controls/rtcjitterbuffertarget-libwebrtc-rebased.json.gz):

| Build with libwebrtc | Pages | Assertions | Timeouts |
| --- | ---: | ---: | ---: |
| `rtcicecandidateerror` | 189 | 2,446 / 3,933 | 44 |
| All eight entries | 212 | 2,577 / 3,933 | 47 |

No page or assertion is lost. One of the 23 pages is `enumerateDevices-with-navigation.https.html`, which [times out now and then](#step-3-codecs-and-parameters). Another is a part of `idlharness.https.window.html`, which needs both groups of entries.

Four assertions depend on timing, so the totals move by one or two: “Validate selected candidate pair”, “iceConnectionState can go to checking without explictly calling addIceCandidate”, “RTCIceTransport.role should not change when the answerer initiates an ICE restart” and, in `protocol/candidate-exchange.https.html`, “Adding callee -> caller candidates from end-of-candidates gives a connection”. Each passed on some of these builds and failed on others.

`rtcicerole`, `rtcendofcandidates` and the first error of `getStats(track)` also change the default build. With `rtc` and the preference off, it passed 102 pages and 1,583 assertions before these entries, and 103 and 1,584 after. The difference is `enumerateDevices-with-navigation.https.html`, which [times out now and then](#step-3-codecs-and-parameters).

What to know:

* **No tone is sent yet.** `insertDTMF()` gives the tones to libwebrtc and fires the events at the right times, but libwebrtc sends them with the audio, which comes in [step 5](#step-5-audio-and-video).
* **The new `getStats()` reports are empty** until step 5. The specification selects the RTP streams of the sender or receiver and what they refer to. Without media there are none.
* **The jitter buffer target does nothing** until media arrives, with step 5.
* **The answerer can take over the ICE role.** When it starts an ICE restart, libwebrtc makes it the controlling side. The page expects the roles to stay. A libwebrtc option for that left both sides `controlled` when tried, so it is not used.
* **A restart follows all credentials.** `restartIce()` is finished once every transport has new credentials. With several transports, one may restart before the others.
* **There is no `getContributingSources()` or `getSynchronizationSources()`.** Both only describe received media, so step 5 adds them.

These step 4 pages still fail:

| Page | Missing |
| --- | --- |
| `RTCConfiguration-iceTransportPolicy.html?rest` | libwebrtc [keeps a direct pair that works](webrtc-libwebrtc.md) after the policy changes to `relay`, so the wait for `failed` times out. |
| `RTCDtlsTransport-onerror.html` | `fingerprint-failure` as the detail of the error. libwebrtc only says that DTLS failed. |
| `RTCIceTransport.html?rest` | The ICE role above. The page also wants a `gatheringState` of `completed`, which the specification calls `complete`, and no `checking` between the answer and the first candidate. |
| `RTCPeerConnection-addTrack.https.html` | A track added while a remote offer is being set should use the transceiver of that offer. It gets its own. |
| `RTCPeerConnection-iceConnectionState-disconnected.https.html` | `checking` after a restart of a disconnected transport. libwebrtc goes straight to `connected`. |
| `RTCPeerConnection-iceConnectionState.https.html` | One assertion wants no event during an ICE restart. Servo goes from `completed` to `connected`. |
| `RTCPeerConnection-restartIce.https.html` | The page gives two bundled sections different credentials. libwebrtc uses those of the first. |
| `RTCRtpReceiver-getContributingSources.https.html` | The method above. |
| `RTCRtpParameters-codec.html?interop-2026`, `outbound-rtp-encoding-index.https.html` | Statistics of RTP streams, which need media. |
| `protocol/additional-codecs.html` | H.264, which `rtch264` adds, and statistics of RTP streams, which need media. |
| `protocol/unknown-media-types-negotiation.html` | Sections with an unknown media type, which libwebrtc does not check or reuse as the page wants. |

`components/webrtc` has four new tests, for libwebrtc only: bundled sections that move to one transport, a rollback that forgets new transports, the bundle policies, and statistics with several transports. All 57 tests pass with `rtc`. With libwebrtc 78 of 84 pass after the rebase, and the six that fail are [the known ones](webrtc-libwebrtc.md). Outside WPT, pages tried transports through bundling, rollback, stopping and closing, a restart of only one of two transports, strange tones and durations, jitter targets from 5e-324 to 1e308, and all of it on closed connections.

## Step 5: audio and video

Seven entries. Each follows the one before it, and the first follows `capsgroupcheck`. They were measured after stage 2008, `hyphensproperty`. The two stages in between change other files, so the patches are the same.

| Entry | What it adds |
| --- | --- |
| `capturedframes` | Pictures for the tracks of a canvas and of the fake camera |
| `capturedsound` | Sound between tracks and Web Audio, with the dummy backend |
| `gstreamerframes` | The same tracks in GStreamer’s player and Web Audio |
| `rtcsentmedia` | Sending what a track captures |
| `rtcreceivedmedia` | Remote tracks that play, `mute` and `unmute` |
| `rtcmediastats` | RTP streams, codecs and media sources in `getStats()` |
| `rtcrtpsources` | `getContributingSources()` and `getSynchronizationSources()` |

The same 430 pages after stage 2008, on libwebrtc with the preference on. The table skips entries that no page can see without the next one. [The saved comparison](../results/controls/rtcrtpsources-libwebrtc.json.gz) is of the first and last rows:

| Build with libwebrtc | Pages | Assertions | Timeouts |
| --- | ---: | ---: | ---: |
| Before | 228 | 2,784 / 3,971 | 45 |
| `gstreamerframes` | 230 | 2,792 / 3,971 | 43 |
| `rtcreceivedmedia` | 247 | 2,835 / 3,971 | 21 |
| `rtcmediastats` | 263 | 3,092 / 3,971 | 14 |
| `rtcrtpsources` | 268 | 3,117 / 3,971 | 14 |

* **Gained:** 40 pages, and none is lost or crashes. Of the 45 pages of step 5, 29 pass now, where 25 to 35 were expected. The other gains are mostly in simulcast, statistics and capture.
* **Timeouts:** 31 fewer. `protocol/handover-failure.html` is the only page that times out now and did not before. It failed before.
* **Now and then:** `protocol/candidate-exchange.https.html?interop-2026` failed at `rtcmediastats` and in the trial with H.264, and also in one of six repeats without the entries. `RTCDataChannel-GC.html` failed once in an earlier run of the last entry, and in none of 14 repeats before and after.
* **Added lines:** 3,940, of which about 900 are tests, where 1,500 to 2,500 were expected. The estimate left out frames for the fake devices, Web Audio and GStreamer.

Other runs, before and after:

| Pages | Build | Before | After |
| --- | --- | ---: | ---: |
| The same 430 | `rtc`, preference off | 119 | 121 |
| 394 of capture, recording, canvas and media | libwebrtc | 239 | 240 |
| The same 394 | `rtc`, preference off | 217 | 217 |
| 286 others of Web Audio | libwebrtc | 164 | 164 |

No page is lost there either. The `rtc` runs are from just before two fixes for extreme sample rates. The libwebrtc binary grows by 0.4 MB.

What to know:

* **How frames travel.** A stream is now a source of frames that anything can subscribe to: a media element, Web Audio or a sender. A canvas, a fake device, Web Audio and a remote track all make them. A stream with nobody to look at it makes no pictures.
* **Stopped and disabled tracks** send black pictures or silence, not the last picture.
* **With GStreamer, cameras, microphones and Web Audio are not sent.** Its own streams have no frames for libwebrtc, so the other side gets silence and no picture. A canvas and remote tracks have them. Real capture is [not safe to use yet](media-capture.md#still-unsafe-with-real-devices) either.
* **GStreamer was only tested in its crate.** Two new tests there play frames through its player pipeline. All results here come from the dummy backend, and no browser was built with GStreamer.
* **Opus is decoded as stereo.** The page can’t tell from the description whether stereo will come, and Chrome’s own test wants two channels.
* **Simulcast** works with VP8. From a picture of 640×480, libwebrtc makes two streams at most, and from 1280×720 it makes three. With VP9 and AV1 it sends one, because Servo has no `scalabilityMode`.
* **H.264 is not here.** The entry `rtch264` adds it on its own. With H.264 as well, 275 of the 430 pages passed. That was a trial on Linux, with the two adapters of libwebrtc and not with that entry.
* **Sample rates.** Servo accepts any `sampleRate` for an `AudioContext`. libwebrtc aborts when 10 ms of sound do not fit into its buffer, so sound above 192 kHz is not sent. Outside 3 to 768 kHz, Web Audio gets silence from a track, because its resampler panics at 0 Hz.

These step 5 pages still fail:

| Page | Missing |
| --- | --- |
| `RTCPeerConnection-capture-video.https.html` | `captureStream()` of a media element. |
| `RTCPeerConnection-videoDetectorTest.html` | `requestVideoFrameCallback()`. |
| `protocol/rtp-demuxing.html` | H.264. |
| `protocol/h264-fmtp-modifies-level.https.html`, both parts of `protocol/h264-profile-levels.https.html` | H.264 and `requestVideoFrameCallback()`. |
| `RTCPeerConnection-remote-track-mute.https.html` | A track that mutes when the other side stops or closes without a new description. libwebrtc does not tell us. |
| `RTCRtpSender-getStats.https.html` | Statistics of a stopped sender until the next description. libwebrtc drops them at once. |
| `RTCRtpSender-maxFramerate.https.html` | `VideoTrackGenerator`. |
| `RTCRtpTransceiver.https.html?rest` | Two things. A rolled back offer with another set of header extensions is an error in libwebrtc, and a track unmutes although its sender has no track, because libwebrtc sends its last picture again. |
| `RTCRtpParameters-codec.html?rest` | A different codec for each stream of a simulcast, which libwebrtc refuses. |
| `legacy/simplecall_callbacks.optional.https.html` | `createOffer()` with callbacks. |
| `protocol/bundle.https.html?rest` | An offer without a bundle group when the policy is `max-bundle`. libwebrtc refuses it. |
| `protocol/h265-loopback.https.html` | H.265. |
| `protocol/handover-failure.html`, `protocol/handover-media.html` | Moving a connection with media to another peer by an ICE restart. |

`components/webrtc` has 12 new tests, for libwebrtc only. Seven connect two peers: sound, pictures, every codec, a simulcast, stopped tracks, a single picture, and frames of strange sizes. With libwebrtc 85 of 91 pass here, and the six that fail are [the known ones](webrtc-libwebrtc.md). With `rtc` all 57 pass. The media crates have 12 more. Outside WPT, pages tried pictures from 0×0 to 5000×5000, a canvas that changes its size, sound at 44.1 kHz, clones that outlive their track, a remote track sent on through a second connection, 20 tracks, 30 connections, and closing while playing.

## What the later areas need

The same three Chromium runs over the failing pages. Many do not pass in Chromium here, so these splits are weaker.

| Area | Pages | Either | No connection | Connection | RTP | Not passing here |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `webrtc-encoded-transform` | 43 | 15 | 1 | 8 | 19 | 15 |
| `mediacapture-insertable-streams` | 20 | 7 | 4 | 0 | 2 | 14 |
| `webrtc/simulcast` | 14 | 13 | 2 | 0 | 5 | 7 |
| `webrtc-extensions` | 14 | 4 | 3 | 1 | 5 | 5 |
| `webrtc-svc` | 5 | 0 | 1 | 0 | 4 | 0 |
| `webrtc-identity` | 4 | 1 | 0 | 0 | 0 | 4 |
| `webrtc-priority` | 2 | 1 | 1 | 1 | 0 | 0 |

* Simulcast is worth the most after step 5. It needs several encodings per sender, and codecs that can produce them.
* Encoded transforms need step 5 and a hook between the encoder and the packetizer that runs in a worker.
* Insertable streams for capture need `VideoFrame` streams over tracks, and mostly not a peer connection.
* Extensions, scalable coding and priority add parameters to step 3 and behaviour to step 5. Identity needs an identity provider and is not worth doing for one page.

## Risks and gaps in this note

* [Step 0 has since been built](webrtc-libwebrtc.md) and measured. It passes 59 of the 430 pages of the data channel work, and `rtc` passes 49. The later steps are still estimates.
* Real tracks make the open `getUserMedia` problem worse: it does not ask for permission. Fix that before using a build with real devices.
* Exposing `addTrack` makes more pages wait for events, as the preference run shows. Watch the test time.
* Everything was run on Linux x86_64. The runs shared four processors with a Servo build, except for the Servo runs, which only shared them with each other.
* The classification says what Chromium needs. Servo’s results may differ where the two gather candidates or time events differently.

## Pages behind each step

Paths are below `webrtc/`.

<details><summary>Step 1, transceivers and SDP (33)</summary>

* `RTCConfiguration-bundlePolicy.html`
* `RTCPeerConnection-SLD-SRD-timing.https.html`
* `RTCPeerConnection-addIceCandidate-timing.https.html`
* `RTCPeerConnection-candidate-in-sdp.https.html`
* `RTCPeerConnection-createOffer.html?rest`
* `RTCPeerConnection-description-candidate-replaced.https.html`
* `RTCPeerConnection-getTransceivers.html`
* `RTCPeerConnection-perfect-negotiation-stress-glare-linear.https.html`
* `RTCPeerConnection-perfect-negotiation-stress-glare.https.html`
* `RTCPeerConnection-pranswer-description-types.html`
* `RTCPeerConnection-setDescription-transceiver.html`
* `RTCPeerConnection-setLocalDescription-answer.html`
* `RTCPeerConnection-setLocalDescription-offer.html?rest`
* `RTCPeerConnection-setLocalDescription-parameterless.https.html?rest`
* `RTCPeerConnection-setLocalDescription-pranswer-parameterless.html`
* `RTCPeerConnection-setLocalDescription-rollback.html`
* `RTCPeerConnection-setRemoteDescription-nomsid.html`
* `RTCPeerConnection-setRemoteDescription-offer.html?interop-2026`
* `RTCPeerConnection-setRemoteDescription-offer.html?rest`
* `RTCRtpTransceiver-direction.html`
* `RTCTrackEvent-constructor.html`
* `RTCTrackEvent-fire.html`
* `legacy/munge-dont.html`
* `protocol/RTCPeerConnection-payloadTypes.html`
* `protocol/codecs-subsequent-offer.https.html`
* `protocol/direction.html`
* `protocol/fingerprint-change-requires-ice-restart.html`
* `protocol/missing-fields.html`
* `protocol/msid-parse.html`
* `protocol/rtp-headerextensions.html`
* `protocol/sdes-dont-dont-dont.html`
* `protocol/transceiver-mline-recycling.html`
* `recvonly-transceiver-can-become-sendrecv.https.html`

</details>

<details><summary>Step 1, also needs a connection (2)</summary>

* `RTCDataChannel-send.html`
* `RTCPeerConnection-perfect-negotiation.https.html`

</details>

<details><summary>Step 2, local tracks (22)</summary>

* `RTCPeerConnection-add-track-no-deadlock.https.html`
* `RTCPeerConnection-onnegotiationneeded.html`
* `RTCPeerConnection-ontrack.https.html`
* `RTCPeerConnection-remote-track-properties.https.html?interop-2026`
* `RTCPeerConnection-remote-track-properties.https.html?rest`
* `RTCPeerConnection-removeTrack.https.html`
* `RTCPeerConnection-setLocalDescription.html`
* `RTCPeerConnection-setRemoteDescription-replaceTrack.https.html`
* `RTCPeerConnection-setRemoteDescription-simulcast.https.html`
* `RTCRtpSender-encode-same-track-twice.https.html`
* `RTCRtpSender-setStreams.https.html`
* `RTCRtpTransceiver-stopping.https.html?interop-2026`
* `RTCRtpTransceiver-stopping.https.html?rest`
* `RollbackEvents.https.html`
* `legacy/RTCPeerConnection-createOffer-offerToReceive.optional.html`
* `legacy/RTCRtpTransceiver-with-OfferToReceive-options.optional.https.html`
* `legacy/onaddstream.https.html`
* `protocol/msid-generate.html`
* `protocol/rtx-codecs.https.html`
* `protocol/transceiver-direction-match.html`
* `protocol/unknown-mediatypes.html`
* `receiver-track-live.https.html`

</details>

<details><summary>Step 2, also needs a connection (2)</summary>

* `RTCPeerConnection-onsignalingstatechanged.https.html`
* `protocol/ice-state.https.html`

</details>

<details><summary>Step 3, codecs and parameters (27)</summary>

* `RTCPeerConnection-addTransceiver.https.html?interop-2026`
* `RTCPeerConnection-addTransceiver.https.html?rest`
* `RTCPeerConnection-transceivers.https.html`
* `RTCRtpParameters-codecs.html?interop-2026`
* `RTCRtpParameters-codecs.html?rest`
* `RTCRtpParameters-encodings.html?interop-2026`
* `RTCRtpParameters-encodings.html?rest`
* `RTCRtpParameters-headerExtensions.html`
* `RTCRtpParameters-maxFramerate.html`
* `RTCRtpParameters-rtcp.html`
* `RTCRtpParameters-transactionId.html?interop-2026`
* `RTCRtpParameters-transactionId.html?rest`
* `RTCRtpReceiver-getCapabilities.html`
* `RTCRtpReceiver-getParameters.html?interop-2026`
* `RTCRtpReceiver-getParameters.html?rest`
* `RTCRtpSender-getCapabilities.html`
* `RTCRtpSender-getParameters.html`
* `RTCRtpSender-setParameters.html?interop-2026`
* `RTCRtpSender-setParameters.html?rest`
* `RTCRtpTransceiver-setCodecPreferences.html?interop-2026`
* `RTCRtpTransceiver-setCodecPreferences.html?rest`
* `protocol/av1-profile-asymmetry.https.html`
* `protocol/codecs-filtered-by-direction.https.html`
* `protocol/rtp-extension-support.html`
* `protocol/simulcast-answer.html`
* `protocol/simulcast-offer.html`
* `protocol/video-codecs.https.html`

</details>

<details><summary>Step 4, transports, connection state and ICE restart (28)</summary>

* `RTCConfiguration-iceTransportPolicy.html?rest`
* `RTCDtlsTransport-getRemoteCertificates.html`
* `RTCDtlsTransport-getRemoteCertificates.https.html`
* `RTCDtlsTransport-onerror.html`
* `RTCDtlsTransport-state.html`
* `RTCIceTransport.html?interop-2026`
* `RTCIceTransport.html?rest`
* `RTCPeerConnection-addIceCandidate-connectionSetup.html`
* `RTCPeerConnection-addTrack.https.html`
* `RTCPeerConnection-connectionState.https.html`
* `RTCPeerConnection-createDataChannel.html?rest`
* `RTCPeerConnection-explicit-rollback-iceGatheringState.html`
* `RTCPeerConnection-iceConnectionState-disconnected.https.html`
* `RTCPeerConnection-iceConnectionState.https.html`
* `RTCPeerConnection-iceGatheringState.html?interop-2026`
* `RTCPeerConnection-iceGatheringState.html?rest`
* `RTCPeerConnection-restartIce-onnegotiationneeded.https.html`
* `RTCPeerConnection-restartIce.https.html`
* `RTCPeerConnection-setRemoteDescription-rollback.html?interop-2026`
* `RTCPeerConnection-setRemoteDescription-rollback.html?rest`
* `RTCRtpReceiver.https.html`
* `RTCRtpSender-transport.https.html`
* `RTCRtpSender.https.html`
* `RTCRtpTransceiver-stop.html`
* `no-media-call.html`
* `protocol/handover.html`
* `protocol/pt-no-bundle.html`
* `protocol/unknown-media-types-negotiation.html`

</details>

<details><summary>Step 4, DTMF, sources and jitter target (5)</summary>

* `RTCDTMFSender-insertDTMF.https.html`
* `RTCDTMFSender-ontonechange-long.https.html`
* `RTCDTMFSender-ontonechange.https.html`
* `RTCRtpReceiver-getContributingSources.https.html`
* `RTCRtpReceiver-jitterBufferTarget.html`

</details>

<details><summary>Step 4, statistics without media (10)</summary>

* `RTCIceConnectionState-candidate-pair.https.html`
* `RTCIceTransport-peer-reflexive-remote.html`
* `RTCPeerConnection-certificateStats.https.html`
* `RTCPeerConnection-getStats.https.html?rest`
* `RTCPeerConnection-operations.https.html?interop-2026`
* `RTCPeerConnection-operations.https.html?rest`
* `RTCRtpParameters-codec.html?interop-2026`
* `outbound-rtp-encoding-index.https.html`
* `protocol/additional-codecs.html`
* `protocol/crypto-suite.https.html`

</details>

<details><summary>Step 5, media (24)</summary>

* `RTCPeerConnection-GC.https.html`
* `RTCPeerConnection-capture-video.https.html`
* `RTCPeerConnection-relay-canvas.https.html`
* `RTCPeerConnection-remote-track-currentTime.https.html`
* `RTCPeerConnection-remote-track-mute.https.html`
* `RTCPeerConnection-remote-track-unmute-after-rollback.https.html`
* `RTCPeerConnection-setRemoteDescription-tracks.https.html`
* `RTCPeerConnection-video-element-loadedmetadata-event.html`
* `RTCPeerConnection-videoDetectorTest.html`
* `RTCRtpEncodingParameters-codec-opus-stereo.https.html`
* `RTCRtpReceiver-getSynchronizationSources.https.html`
* `RTCRtpReceiver-track-settings.tentative.html`
* `RTCRtpSender-replaceTrack.https.html`
* `RTCRtpTransceiver.https.html?interop-2026`
* `RTCRtpTransceiver.https.html?rest`
* `legacy/simplecall_callbacks.optional.https.html`
* `protocol/bundle.https.html?interop-2026`
* `protocol/bundle.https.html?rest`
* `protocol/rtp-clockrate.html`
* `protocol/rtp-demuxing.html`
* `protocol/split.https.html`
* `protocol/vp8-fmtp.html`
* `simplecall-no-ssrcs.https.html`
* `simplecall.https.html`

</details>

<details><summary>Step 5, media and statistics (21)</summary>

* `RTCPeerConnection-addTransceiver-renegotiation.https.html`
* `RTCPeerConnection-getStats-timestamp.https.html`
* `RTCPeerConnection-getStats.https.html?interop-2026`
* `RTCPeerConnection-helper-test.html`
* `RTCPeerConnection-mandatory-getStats.https.html`
* `RTCRtpParameters-codec.html?rest`
* `RTCRtpReceiver-audio-jitterBufferTarget-stats.https.html`
* `RTCRtpReceiver-getStats.https.html?interop-2026`
* `RTCRtpReceiver-getStats.https.html?rest`
* `RTCRtpReceiver-video-anyCodec.html`
* `RTCRtpReceiver-video-jitterBufferTarget-stats.html`
* `RTCRtpSender-getStats.https.html`
* `RTCRtpSender-maxFramerate.https.html`
* `protocol/h264-fmtp-modifies-level.https.html`
* `protocol/h264-profile-levels.https.html?interop-2026`
* `protocol/h264-profile-levels.https.html?rest`
* `protocol/h265-loopback.https.html`
* `protocol/handover-failure.html`
* `protocol/handover-media.html`
* `protocol/handover-torture.html`
* `rtp-stats-lifetime.https.html`

</details>

<details><summary>Other (6)</summary>

* `RTCPeerConnection-onicecandidateerror.https.html`
* `historical.html?rest`
* `idlharness.https.window.html?exclude=(RTCSessionDescription|RTCPeerConnectionIceErrorEvent|RTCRtpReceiver|RTCDtlsTransport|RTCIceTransport|RTCDTMFToneChangeEvent|RTCError|RTCErrorEvent)`
* `idlharness.https.window.html?include=(RTCSessionDescription|RTCPeerConnectionIceErrorEvent|RTCRtpReceiver|RTCDtlsTransport|RTCIceTransport|RTCDTMFToneChangeEvent|RTCError|RTCErrorEvent)`
* `protocol/h264-unidirectional-codec-offer.https.html`
* `protocol/h265-level-id.https.html`

</details>
