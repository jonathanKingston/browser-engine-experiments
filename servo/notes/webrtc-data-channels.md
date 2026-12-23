# WebRTC data channels

The stages are `webrtcbackend`, `rtcnegotiation`, `rtcdatachannels`, `rtclocaladdress` and `rtcenable`, in that order. `rtcenable` turns WebRTC on in the experimental configuration that the runs use. It stays off by default. `dom_webrtc_transceiver_enabled` stays off everywhere.

The pending entries `rtccandidate`, `rtctrickle`, `rtciceerror`, `rtciceevent`, `rtcpoolsize`, `rtccertificates` and `rtcsdpchecks` add [small missing attributes and checks](#small-attributes-and-checks).

## Data channels with a preference

The first three focused pairs run the same 430 WebRTC, media capture and related pages with the standard preferences. All 6 page passes and 135 assertion passes stayed the same at every stage.

With `--pref=dom_webrtc_enabled=true` on both sides, the [comparison from `iteratorremoval` to `rtcdatachannels`](../results/controls/iteratorremoval-rtcdatachannels-pref.json.gz) gained 26 pages and 559 assertions. No page lost a pass and three assertions did. These runs are excluded from both the focused and full scores.

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `iteratorremoval` | 23 / 430 | 463 / 2,962 | 70 | 1 |
| [`webrtcbackend`](../results/controls/iteratorremoval-webrtcbackend-pref.json.gz) | 26 / 430 | 716 / 3,520 | 7 | 0 |
| [`rtcnegotiation`](../results/controls/webrtcbackend-rtcnegotiation-pref.json.gz) | 37 / 430 | 912 / 3,520 | 17 | 0 |
| [`rtcdatachannels`](../results/controls/rtcnegotiation-rtcdatachannels-pref.json.gz) | 49 / 430 | 1,019 / 3,520 | 15 | 0 |

* All three lost assertions are in `webrtc/RTCPeerConnection-onnegotiationneeded.html`. The page now stops at the missing `addTrack` and `addTransceiver` before they finish. Two of them pass on their own at `rtcdatachannels`. The third needs `addTransceiver`.
* Four pages that failed at once now time out. `RTCPeerConnection-setRemoteDescription-nomsid.html` and `protocol/msid-parse.html` wait for tracks, `getStats-remote-candidate-ufrag.html` needs statistics, and `protocol/dtls-fingerprint-validation.html` waits for a failure that `rtc` does not report.
* The rest of `RTCDataChannel-close.html` passes, but its negotiated case closes the connection after 100 ms, before it has opened, and times out. The same steps pass with a one second wait.

Both sides of each of these pairs ran on Ubuntu 24.04 x86_64 with the dummy media backend. The runner recorded Servo’s commit as the WPT revision because it reads Git from the working directory. The saved reports use the pinned WPT revision that the tests came from.

The `rtcdatachannels` build also connected data channels to Chromium 159 on the same Linux machine, once with each browser making the offer and once with Chromium’s local addresses visible. Text, a 60,000 byte binary message and 100 ordered messages arrived intact in both directions, and the channel closed on both sides. Chromium hid its local addresses in the first two runs, so those connections relied on the address that Servo exposed at that stage.

## Local addresses

Before `rtclocaladdress`, any page could read the local IPv4 address of the machine. Each peer connection now has a random multicast DNS name, such as `54a810c0-4c7f-4053-9123-31b7b470346e.local`. `rtc` writes and answers the multicast DNS messages, and all connections of a process share one socket for them. If that socket cannot be used, connections within the process still find each other. The address stays hidden either way.

The address could reach a page in these places:

* `icecandidate` events, all local descriptions, and offers and answers that are created after gathering. They now contain the name.
* The foundation of the candidate. `rtc` uses a CRC-32C of the address, which is easy to reverse. It is now always 1.
* The origin and connection lines of descriptions. They were already `0.0.0.0`.
* Remote descriptions and candidates only repeat what the page passed in. An address that a remote name resolves to is not shown.
* The attributes of `RTCIceCandidate`. They are parsed from the string that the page can already read, so `address` is the name for our own candidates.
* Statistics, `icecandidateerror` and the selected candidate pair do not exist yet. Hide the address there, too, when adding them. `RTCPeerConnectionIceErrorEvent` has an `address`, but Servo does not fire that event.

`local_addresses_are_hidden` in `components/webrtc/tests/peer_connection.rs` checks the first four through a whole connection and a second offer. The tests of the crate pass with a network, with only a loopback interface, and with port 5353 taken. The backend gathers one IPv4 candidate and no IPv6 ones. `rtc` neither hides nor publishes IPv6 addresses, so gathering them needs more work first.

With `--pref=dom_webrtc_enabled=true` on both sides, [hiding the address](../results/controls/rtcdatachannels-rtclocaladdress-pref.json.gz) changed none of the 49 page passes and 1,019 assertion passes on the 430 pages.

`rtcenable` connected to Chromium 159 on the same Linux machine with each browser making the offer, both with Chromium’s addresses hidden and visible. The same messages as above arrived intact in both directions and the channel closed on both sides. The connection also opened when only Servo’s candidate was passed on, and when only Chromium’s was, so each resolves the names of the other.

## Results with WebRTC on

The focused pairs of `rtclocaladdress` and `rtcenable` run 1,463 pages with the standard options. These are the 430 pages above, everything else under `webrtc*`, `mediacapture*`, `permissions-policy`, `audio-output` and `screen-capture`, every `idlharness` page, tests of global interfaces and workers, and all other pages whose source uses an interface behind the preference. `rtclocaladdress` changed nothing.

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `rtclocaladdress` | 371 / 1,463 | 32,778 / 47,203 | 49 | 0 |
| `rtcenable` | 417 / 1,463 | 33,675 / 47,214 | 65 | 0 |

`rtcenable` gained 49 pages and 900 assertions. It lost three pages with one assertion each:

* `mediacapture-streams/MediaDevices-SecureContext.html` expects no `navigator.mediaDevices` on insecure pages. Servo’s WebIDL has `[SecureContext]` on the interface but not on the attribute.
* `mediacapture-streams/GUM-empty-option-param.https.html` and `GUM-unknownkey-option-param.https.html` expect `getUserMedia` to reject with a `TypeError`. They used to pass because reading a property of the missing `navigator.mediaDevices` throws one. Servo accepts constraints that ask for neither audio nor video.

18 pages newly time out and two in `permissions-policy/reporting` stopped doing so. The new ones take about 330 seconds in total, three of them 60 seconds each. The sum of all test times grew from 38 to 48 minutes, spread over four processes.

* Nine are in `webrtc` and `webrtc-stats`. Four of them are listed above, and `RTCDataChannel-close.html` is too. `RTCPeerConnection-ontrack.https.html` waits for tracks, and `RTCDataChannel-bufferedAmount.html`, `RTCPeerConnection-iceGatheringState.html?rest` and `RTCPeerConnection-explicit-rollback-iceGatheringState.html` for events that do not come.
* Three media capture pages wait for a stream or a device, and three `permissions-policy/reporting` pages and two `connection-allowlist` pages for reports that Servo does not send. `audiocontext-sinkid-constructor.https.html` waits for an error event.
* `mediacapture-streams/enumerateDevices-with-navigation.https.html` is one of the three. It is intermittent, and also timed out in four of six runs at `rtcdatachannels` with the preference.

Another 96 pages changed from failing tests to a harness error, mostly because `addTransceiver`, `addTrack` and `MediaStreamTrack.stop` are missing. Two of them, `RTCDataChannel-stats.html` and `RTCPeerConnection-perfect-negotiation.https.html`, now take 60 seconds each. The others still fail in a few seconds or less.

The whole comparison ran twice. Except for the intermittent page, both runs had the same lost assertions, timeouts and errors. The lost pages and the timeouts of the first run also gave the same results in two more runs on both builds. No `idlharness`, worker or global interface page lost anything.

### After landing

The saved pairs were measured after stage 919. The same pages ran again on [builds of `rtcdatachannels` and `rtcenable`](../results/controls/rtcdatachannels-rtcenable-landed.json.gz) from when `rtcenable` followed stage 1031. They include 109 other stages.

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `rtcdatachannels` | 380 / 1,463 | 32,981 / 47,226 | 50 | 0 |
| `rtcenable` | 426 / 1,463 | 33,876 / 47,237 | 65 | 0 |

The page changes are the same, with 49 gained and the same three lost. Two more assertions are lost. Both check that a plain object can be posted to a service worker, in `MediaStreamTrack-transfer-to-shared-and-service-workers.https.html` and `MediaStreamTrackHandle-transfer-to-shared-and-service-workers.https.html`. The other stages made them pass, but with WebRTC on, the pages get a track and then fail to clean it up, because `stop()` is missing. The harness stops there and never runs that check. 17 pages newly time out and two stop doing so. All lost and newly timed out pages gave the same results in two more runs on both builds. The connection to Chromium and the tests of the crate also pass on that build.

## Faster connections and `bufferedAmount`

Three pending entries follow `rtcenable`. They are step 1 of [the transports plan](webrtc-gap-transports.md#plan). The same 430 WebRTC and statistics pages ran on each build:

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `rtcenable` | 49 / 430 | 1,019 / 3,520 | 17 | 0 |
| `rtcupdate` | 52 / 430 | 1,054 / 3,520 | 16 | 0 |
| `rtcnomination` | 53 / 430 | 1,055 / 3,520 | 15 | 0 |
| `rtcbuffer` | 54 / 430 | 1,076 / 3,520 | 14 | 0 |

No page or assertion was lost at any step. A second run of each build passed the same pages and assertions. `enumerateDevices-with-navigation.https.html` timed out in only one of the two runs of `rtcenable`, so its change is not from these entries.

* `rtcupdate` accepts offers whose media sections have different ICE credentials.
* `rtcnomination` removes a wait of one second before each connection. `RTCDataChannel-close.html` no longer times out.
* `rtcbuffer` lowers `bufferedAmount` when data is first sent. This needs a patch to `rtc-sctp`, which adds a test to that crate, too. `RTCDataChannel-bufferedAmount.html` no longer times out.

The last build also connected to Chromium 159 on the same Linux machine, with each browser making the offer, and with Chromium’s local addresses hidden and visible. The messages described above arrived intact in both directions, and the channels closed on both sides.

An unanswered DTLS handshake is given up after about 8 seconds. With the defaults of 0.21.5 it would take about three minutes, and the page would not see the failure until then.

Using a peer-reflexive address at once may pick it before a better path is known. All runs were between peers on one machine. `rtc` 0.21.5 came out on 22 December 2026, so it has had little use.

## Small attributes and checks

These seven entries were measured together, on the same 1,463 pages. They gained nine pages and 107 assertions. No page, assertion or status was lost, and the same pages time out.

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `rtcenable` | 426 / 1,463 | 33,876 / 47,236 | 65 | 0 |
| `rtcsdpchecks` | 435 / 1,463 | 33,983 / 47,236 | 65 | 0 |

The nine pages also passed in a second run. The rooting lint reports no errors. This container has no IPv6, so both sides ran without WPT’s HTTP/3 server. The only `webtransport` pages in the list are eight `idlharness` ones, and they did not change.

* **Candidates.** The parser follows the grammar of RFC 8839 and RFC 6544. If the string does not match, all the parsed attributes are null. Chromium accepts more, such as an `a=` prefix, a priority of 0, TCP without `tcptype`, and `rport` without `raddr`. This only affects the attributes: `addIceCandidate` gets the original string.
* **Trickle.** `rtc` accepts candidates that follow a description but does not say so. The driver adds `a=ice-options:trickle` to our descriptions and removes it again before `rtc` sees them. Without it, `canTrickleIceCandidates` is false in the remote peer.
* **Certificates.** The WebIDL has `sequence<object>` until there is an `RTCCertificate`. Any element throws the `TypeError` that the conversion would.
* **Candidate pool.** `setConfiguration` refuses a new size once `setLocalDescription` has been called, as specified. Chromium 159 allows it when the first call has not finished.
* **Remote descriptions.** The checks are in the driver because `rtc` accepts these descriptions. Media sections with port 0 do not need `rtcp-mux`.

`rtcsdpchecks` connected to Chromium 159 on the same Linux machine with each browser making the offer and Chromium’s addresses hidden and visible. It also connected when only one side passed on its candidates. Messages of up to 65,535 bytes and 100 ordered messages arrived intact in both directions. The descriptions, the candidates and all their attributes on Servo’s page never contained a local address. The tests of the crate pass with a network and with only a loopback interface.

## Known gaps

* **The preference also exposes `navigator.mediaDevices`.** `getUserMedia` opens the camera and microphone without asking, and `enumerateDevices` lists them. The dummy media backend that the runs use has no devices. Servo’s default GStreamer backend does. Add a permission check, or a separate preference, before using this configuration with GStreamer.
* **GStreamer builds are untested.** At this pin Servo already connects the GStreamer media backend to `components/webrtc`, so it uses `rtc` and hides local addresses, too. Nothing uses its older `webrtcbin` controller. The stages were compiled with GStreamer up to `rtcdatachannels`, but no test ran.
* The Content Security Policy directive `webrtc 'block'` and the connection allowlist have no effect on WebRTC.
* There are no tracks, transceivers, statistics, ICE restarts or STUN and TURN servers.
* Messages over 64 KiB fail.
* The local address is read when the connection is created. If the network changes before gathering, there is no candidate.
* The comments cite steps of the WebRTC specification that have not been checked against its current text.
* Only Linux x86_64 has been tested. macOS can block multicast until the user allows access to the local network. Firefox, Safari and connections between machines have not been tested.

## libwebrtc

The same script code also ran on libwebrtc through `webrtc-sys` 0.3.42, once on each backend after `containershorthand`. libwebrtc passed 48 pages and 1,078 assertions, against 49 and 1,019 for `rtc`. It accepts offers with separate ICE credentials, updates `bufferedAmount` sooner and reports the fingerprint failure. It reported errors in the six pages that close a channel straight after sending. The release build grew by 25 MB instead of 5 MB. A channel label that is not UTF-8 aborted the process in a test outside the browser, and the build downloads a prebuilt library. The stages here use `rtc` alone. Reconsider libwebrtc before adding audio or video.
