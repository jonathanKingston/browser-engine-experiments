# WebRTC transports, certificates and statistics: what is missing

An investigation of the WebRTC pages about ICE, DTLS, SCTP, certificates, `getStats` and data channels that fail with WebRTC on. It uses the results of `rtcenable`. Steps 1 to 8 of [the plan](#plan) have since been [implemented](webrtc-data-channels.md#transports-certificates-statistics-and-workers). The rest of this page is as it was before.

* Of 78 failing pages, 39 can pass with data channels alone. The other 39 need tracks or transceivers first.
* Updating `rtc` to 0.21.5, changing four settings, reordering one function and patching about 20 lines of `rtc-sctp` passes 5 of the 39. This was built and run: 57 assertions gained, none lost.
* Connections take about 1.2 seconds because of two waits in `rtc`. The same change makes them take about 10 ms.
* Most of the rest is missing interfaces: `RTCSctpTransport`, `RTCDtlsTransport`, `RTCIceTransport`, `RTCCertificate`, `restartIce` and `getStats`.
* **Recommendation:** do steps 1 and 2 now. Choose between `rtc` and libwebrtc before step 3, because [the tracks investigation](https://github.com/jonathanKingston/browser-engine-experiments/pull/304) recommends libwebrtc.

## Counts

“Either” is the number of pages that Firefox or Safari passes, and “both” the number that both pass.

| Cause | Pages | Either | Both | Failing assertions |
| --- | ---: | ---: | ---: | ---: |
| 1. `rtc` version, settings and buffer accounting | 5 | 5 | 4 | 57 |
| 2. Small missing attributes and checks | 9 | 8 | 6 | 63 |
| 3. No transport objects | 9 | 9 | 6 | 27 |
| 4. No ICE restart | 2 | 2 | 2 | 3 |
| 5. No certificates | 4 | 3 | 2 | 23 |
| 6. No statistics | 3 | 3 | 2 | 5 |
| 7. `rtc` does not report a refused certificate | 1 | 1 | 1 | 5 |
| 8. Channels and certificates in workers | 4 | 3 | 1 | 58 |
| 9. ICE over TCP, and checks that arrive early | 2 | 1 | 0 | 3 |
| **Data channels alone** | **39** | **35** | **24** | **244** |
| Tracks or transceivers first | 39 | 35 | 24 | 176 |
| **All** | **78** | **70** | **48** | **420** |

The request counted 76 pages, 62 and 41 from path patterns. The nearest pattern here gives 74, 66 and 44. Four pages were added after reading their failures: `RTCPeerConnection-connectionState`, `RTCPeerConnection-constructor`, `RTCConfiguration-rtcpMuxPolicy` and the back/forward cache page. The rest of the difference is unexplained.

Each page is counted once, under the first step that could complete it. Assertions that never ran are counted as failing when the page reported them. A page that stopped early may have more.

The two `idlharness` pages are not counted. About 130 of their failing assertions belong to interfaces covered here.

## What the prototype showed

The prototype changes `components/webrtc/driver.rs` and carries a patched `rtc-sctp`. It ran all 351 `webrtc*` pages of the focused run, compared with the saved `rtcenable` results.

| Page | Before | After | Cause |
| --- | ---: | ---: | --- |
| `RTCPeerConnection-addIceCandidate.html?rest` | 1/34 | 34/34 | Version |
| `RTCPeerConnection-addIceCandidate.html?interop-2026` | 1/2 | 2/2 | Version |
| `back-forward-cache-with-closed-webrtc-connection.https.window.html` | 0/1 | 1/1 | Version |
| `RTCDataChannel-bufferedAmount.html` | 9/30, timeout | 30/30 | `rtc-sctp` patch and event order |
| `RTCDataChannel-close.html` | 11/12, timeout | 12/12 | Nomination wait |

On the 85 related pages, test time fell from 456 to 292 seconds. The five pages passed in eight further runs of the final prototype. A build without the `rtc-sctp` patch or the nomination setting still passed the three “version” pages and failed the other two.

### Separate ICE credentials

`rtc` 0.21.4 rejects an offer whose media sections have different ICE credentials. 0.21.5 accepts it. No workaround is needed. Script already stores candidates and the end of candidates for each section, so all 34 assertions pass with the update.

### `bufferedAmount`

`rtc-sctp` reports data as sent when the other side acknowledges it, and acknowledgements can be delayed by 200 ms. The specification lowers `bufferedAmount` when data is handed to the network. Two changes are needed:

* The crate must report the bytes when a chunk moves from the pending queue to the inflight queue. The prototype does this, but not for chunks that are abandoned before they are sent.
* Our `write_datagrams` must report events before it sends the datagrams. Otherwise the message can arrive before `bufferedAmount` falls. Without this change, three of five runs of the page failed two or three assertions, and one of those timed out.

### Slow connections

Baseline connections in a small page took 211 ms once and about 1,206 ms five times. There are two waits:

* **ICE, 1 second.** The first check from the other side usually arrives before the page passes on its candidate. `rtc-ice` then knows the address only as a peer-reflexive candidate and waits 1 second before nominating it. `with_prflx_acceptance_min_wait` sets this. 0.21.4 has it too.
* **DTLS, 200 ms.** This is gone in 0.21.5.

With both removed, six of six connections opened in 6 to 10 ms. Resolving `.local` names takes only milliseconds.

`RTCDataChannel-close.html` timed out because its many connections each waited for this. Nothing is wrong with closing channels.

### Messages over 64 KiB

The limit is a default that we never changed. `rtc` allows up to 262,144 bytes. With the prototype, messages of 65,537, 200,000 and 262,144 bytes arrive. A larger one still raises an `error` event. `send()` must throw a `TypeError` above `maxMessageSize` instead. Compute that value from the session description, because the crate fixes its own when the association starts.

### The four settings

| Setting | Value | Reason |
| --- | --- | --- |
| `with_prflx_acceptance_min_wait` | 0 | Removes the 1 second wait |
| `with_sctp_max_message_size` | 262,144 | Allows larger messages |
| `with_dtls_flight_interval` | 1 second | See below |
| `with_dtls_maximum_retransmit_number` | 2 | See below |

0.21.5 doubles the DTLS wait after each retransmission. From the source, an unanswered handshake would give up after about 183 seconds instead of 8. The driver relies on giving up to report a failed connection. With the last two settings, a page with a wrong fingerprint failed after 7.0 seconds, against 9.2 before.

The 30 Rust tests of the backend pass with the prototype. Of the two ignored tests, `the_buffer_drains_without_an_acknowledgement` now passes. `the_peer_with_the_wrong_fingerprint_reports_the_failure` still fails.

## Pages that time out

| Page | Time | Why | What would end it |
| --- | ---: | --- | --- |
| `RTCDataChannel-bufferedAmount.html` | 60 s | Late buffer events | Step 1, now 1 to 3 s |
| `RTCDataChannel-close.html` | 60 s | Slow connections | Step 1, now about 1 s |
| `transfer-datachannel.html` | 60 s | A channel cannot be transferred | Step 8 |
| `webrtc-stats/RTCDataChannel-stats.html` | 60 s | The same | Step 8 |
| `RTCPeerConnection-iceGatheringState.html?rest` | 60 s | Waits for gathering that needs a media section or a restart | Tracks, step 4 |
| `RTCPeerConnection-explicit-rollback-iceGatheringState.html` | 10 s | The same | Tracks, step 4 |
| `protocol/dtls-fingerprint-validation.html` | 10 s | Waits for a failure that is not reported | Step 7 |
| `webrtc-stats/getStats-remote-candidate-ufrag.html` | 10 s | Waits for early checks | Step 9 |
| `RTCCertificate-postMessage-to-workers.https.html` | 10 s | Service worker case. It does not always time out | Steps 5 and 8 |

Rejecting a transfer list that contains a channel would not reliably end the two 60 second worker pages, because they wait for a message from the worker. This was not tried. Unknown dictionary members must be ignored, so `iceRestart` cannot fail early either.

`RTCPeerConnection-connectionState` and `-iceConnectionState` are not real timeouts. A missing `addTrack` makes their cleanup throw, and the harness then stops the data channel cases. `RTCDataChannel-send.html` took 30 seconds and now takes 1. `RTCPeerConnection-addTcpIceCandidate.html` still takes 43.

## Hiding local addresses

`rtclocaladdress` hides host candidates behind `.local` names. Each new interface can undo that:

| Interface | What `rtc` gives | What to do |
| --- | --- | --- |
| Local candidates in `getStats` and the selected pair | The `.local` name | Pass it on. Add a test |
| Remote candidates that the page added | The name or address that the page supplied | Pass it on |
| Peer-reflexive remote candidates | **The real address**, in the selected pair and `get_remote_candidates()` | Expose an empty `candidate` and null `address` and `relatedAddress`. Leave them out of `getRemoteCandidates()` |
| `foundation` of a peer-reflexive candidate | A CRC-32C of the address, which can be reversed by trying addresses | Replace it with a value that does not depend on the address |
| `usernameFragment` in remote candidate statistics | The value from the check | Leave it out until the page has been given it |
| `RTCIceCandidate` attributes | Not used | Parse only the string that the page already has |
| `icecandidateerror` | Not raised by `rtc`. [`rtcicecandidateerror`](webrtc-gap-stun-turn.md) raises it with libwebrtc | Null `address` and `port` unless a candidate already exposed them |

Do the filtering in the backend, before anything reaches script. In 0.21.5, statistics already leave out the peer-reflexive address, but the selected pair does not.

## What `rtc` can do

* **Transports.** It gives state, role, candidates, parameters, the selected pair and remote certificates. `sctp()` is empty until both descriptions are applied, so script must own the objects and update them from events.
* **ICE restart.** `restart_ice()` and a new offer change the credentials, and the channel keeps working. It does not ask for negotiation, so script must raise `negotiationneeded`.
* **`canTrickleIceCandidates`.** Our offers lack `a=ice-options:trickle`, so two of our own peers would answer `false`. Add the line.
* **Certificates.** It generates ECDSA keys and accepts imported RSA keys. It does not generate RSA keys. The `rsa` crate is already in Servo’s lock file. It uses only the first of several certificates, which costs one assertion of `RTCCertificate.html`.
* **Statistics.** It has transports, pairs, candidates, certificates and data channels. Several fields need translating: the local username fragment is empty, candidate priority is cut to 16 bits, and `base64Certificate` contains hexadecimal. In 0.21.4 the candidate identifiers in a pair match no candidate. 0.21.5 fixes that.
* **A wrong fingerprint.** The peer that refuses the certificate never reports it. The other peer fails after the handshake gives up. In a test outside the browser, the two peers also answered each other’s alerts without end. In Servo, processor use stayed low. It needs a crate fix, or our own check of the certificate.
* **Early checks.** `rtc-ice` drops checks that arrive before it has the remote credentials. This needs a crate change.

## Upstream

As of 22 December 2026, `servo/servo` has a new `components/webrtc`, first added as a dummy backend in [#50394](https://github.com/servo/servo/pull/50394). It has the same path as ours, so the next rebase will conflict. Partial `createOffer` and `createAnswer`, configuration and description attributes have merged since. The last was [#51020](https://github.com/servo/servo/pull/51020).

The source has no `RTCSctpTransport`, `RTCDtlsTransport`, `RTCIceTransport`, certificates, `getStats` or `restartIce`. Some are commented out in its interface files. No open pull request for them was found, but that search was limited. [The tracking issue](https://github.com/servo/servo/issues/41396) leaves the backend open, and [a proposal for `rtci`](https://github.com/servo/servo/issues/50945) has no decision.

## Plan

**Every size, and every expected gain after step 1, is an estimate.** They are judged from the page sources. For scale, `webrtcbackend` is a patch of 4,694 lines and `rtcnegotiation` one of 1,464.

| Step | Pages, upper limit | Expected pages | Expected assertions | Added lines | Kept with libwebrtc |
| --- | ---: | ---: | ---: | ---: | --- |
| 1. `rtc` 0.21.5, settings, buffer accounting | 5 | 5, measured | 57, measured | 50, plus a carried crate | No |
| 2. Small attributes and checks | 9 | 8–9 | 60–63 | 400–700 | Nearly all |
| 3. Transport objects | 9 | 6–8 | 22–29 | 900–1,400 | The script half |
| 4. ICE restart and `iceTransportPolicy` | 2 | 1–2 | 3–6 | 200–400 | The script half |
| 5. Certificates | 4 | 3 | 18–22 | 500–800 | The script half |
| 6. Statistics | 3 | 2–3 | 5–10 | 700–1,100 | The script half |
| 7. Fingerprint failure | 1 | 1 | 5 | 50–200 | No |
| 8. Transferable channels | 4 | 2–3 | 40–55 | 800–1,500 | Most |

1. **`rtc` 0.21.5.** The smallest first patch, and the best return. It can be split. The version and settings alone should pass four pages. The fifth needs the `rtc-sctp` patch, which we would carry until upstream takes it.
2. **Small attributes and checks.** Parse `RTCIceCandidate` strings (49 assertions on one page that neither Firefox nor Safari passes), and add `canTrickleIceCandidates`, the `RTCPeerConnectionIceErrorEvent` constructor, `iceCandidatePoolSize`, `certificates` in the configuration, and errors for a missing `rtcp-mux` and invalid ICE credentials. It does not depend on step 1.
3. **Transport objects.** `pc.sctp` and the DTLS and ICE transports below it, with the address rules above. It also completes channel identifiers after connecting and two assertions of `RTCPeerConnection-createDataChannel.html?rest`. The tracks work needs the same objects for senders and receivers.
4. **ICE restart.** `restartIce`, the `iceRestart` option and `negotiationneeded`. `handover-datachannel.html` also needs step 3 and a second DTLS association, which was not tried.
5. **Certificates.** `generateCertificate`, `RTCCertificate`, its serialization, and the `certificates` option.
6. **Statistics.** `getStats` for the connection, transports, pairs, candidates, certificates and channels. It should follow steps 3 and 5.
7. **Fingerprint failure.** Better fixed in the crate.
8. **Transferable channels.** Two pages stop timing out. The statistics cases need step 6.

Step 9 has no work planned. No other engine passes the TCP page, and the other page needs `rtc-ice` to keep early checks.

## Decisions

* **Backend.** Moving to libwebrtc discards step 1, step 7 and the backend half of steps 3 to 6. Step 1 is small enough to do anyway. Note that the tracks investigation used 0.21.4, and one of its points against `rtc`, separate ICE credentials, is fixed in 0.21.5. Its other points were not tested again.
* **Carrying a crate.** The `rtc-sctp` patch is worth one page and 21 assertions. Offering it upstream would be better, and needs permission first.

## Risks and gaps in this note

* Removing the nomination wait may choose a peer-reflexive path before a better one is known. All runs were between peers on one machine. A short wait, such as 50 ms, may be safer for real networks and was not measured.
* 0.21.5 was published on 22 December 2026. It has had little use.
* The version and settings were not tried separately in every combination. In particular, 0.21.4 with only the nomination setting was not run on the pages.
* The prototype ran on Linux x86_64 in release mode only, and not on pages outside `webrtc*`.
* Which pages need tracks was decided from their sources and failure messages. Missing members hide later failures, so some pages may need more than their step.
* RSA certificates, a second DTLS association and large messages between Servo and another browser were not tested.

## Pages behind each cause

Paths are below `webrtc/` unless they start with `webrtc-stats/`. The number is the count of failing assertions.

<details><summary>1. Version, settings and buffer accounting (5)</summary>

* `RTCDataChannel-bufferedAmount.html` (21)
* `RTCDataChannel-close.html` (1)
* `RTCPeerConnection-addIceCandidate.html?interop-2026` (1)
* `RTCPeerConnection-addIceCandidate.html?rest` (33)
* `back-forward-cache-with-closed-webrtc-connection.https.window.html` (1)

</details>

<details><summary>2. Small attributes and checks (9)</summary>

* `RTCConfiguration-certificates.html` (1)
* `RTCConfiguration-iceCandidatePoolSize.html` (1)
* `RTCConfiguration-rtcpMuxPolicy.html` (1)
* `RTCIceCandidate-constructor.html` (49)
* `RTCPeerConnection-canTrickleIceCandidates.html` (3)
* `RTCPeerConnection-constructor.html` (4)
* `RTCPeerConnectionIceErrorEvent.html` (1)
* `RTCPeerConnectionIceEvent-constructor.html` (1)
* `protocol/ice-ufragpwd.html` (2)

</details>

<details><summary>3. Transport objects (9)</summary>

* `RTCDataChannel-id.html` (3)
* `RTCSctpTransport-constructor.html` (4)
* `RTCSctpTransport-events.html` (2)
* `RTCSctpTransport-maxChannels.html?interop-2026` (2)
* `RTCSctpTransport-maxChannels.html?rest` (4)
* `RTCSctpTransport-maxMessageSize.html` (6)
* `protocol/candidate-exchange.https.html?interop-2026` (4)
* `protocol/candidate-exchange.https.html?rest` (1)
* `protocol/dtls-close.html` (1)

</details>

<details><summary>4. ICE restart (2)</summary>

* `RTCDataChannel-iceRestart.html` (2)
* `protocol/handover-datachannel.html` (1)

</details>

<details><summary>5. Certificates (4)</summary>

* `RTCCertificate-postMessage.html` (3)
* `RTCCertificate.html` (5)
* `RTCPeerConnection-generateCertificate.html` (11)
* `protocol/dtls-certificates.html` (4)

</details>

<details><summary>6. Statistics (3)</summary>

* `webrtc-stats/getStats-remote-candidate-address.html` (2)
* `RTCPeerConnection-transport-stats.https.html` (2)
* `getstats.html` (1)

</details>

<details><summary>7. Fingerprint failure (1)</summary>

* `protocol/dtls-fingerprint-validation.html` (5)

</details>

<details><summary>8. Workers (4)</summary>

* `webrtc-stats/RTCDataChannel-stats.html` (15)
* `RTCCertificate-postMessage-to-workers.https.html` (4)
* `RTCDataChannel-worker-GC.html` (2)
* `transfer-datachannel.html` (37)

</details>

<details><summary>9. TCP and early checks (2)</summary>

* `webrtc-stats/getStats-remote-candidate-ufrag.html` (1)
* `RTCPeerConnection-addTcpIceCandidate.html` (2)

</details>

<details><summary>Tracks or transceivers first (39)</summary>

* `webrtc-stats/stats-creation.html` (5)
* `webrtc-stats/supported-stats.https.html` (1)
* `RTCConfiguration-iceTransportPolicy.html?rest` (6)
* `RTCDataChannel-send.html` (1)
* `RTCDtlsTransport-getRemoteCertificates.html` (1)
* `RTCDtlsTransport-getRemoteCertificates.https.html` (1)
* `RTCDtlsTransport-onerror.html` (1)
* `RTCDtlsTransport-state.html` (4)
* `RTCIceConnectionState-candidate-pair.https.html` (1)
* `RTCIceTransport-peer-reflexive-remote.html` (2)
* `RTCIceTransport.html?interop-2026` (3)
* `RTCIceTransport.html?rest` (16)
* `RTCPeerConnection-addIceCandidate-connectionSetup.html` (3)
* `RTCPeerConnection-addIceCandidate-timing.https.html` (4)
* `RTCPeerConnection-candidate-in-sdp.https.html` (1)
* `RTCPeerConnection-certificateStats.https.html` (1)
* `RTCPeerConnection-connectionState.https.html` (6)
* `RTCPeerConnection-createDataChannel.html?rest` (8)
* `RTCPeerConnection-description-candidate-replaced.https.html` (4)
* `RTCPeerConnection-explicit-rollback-iceGatheringState.html` (6)
* `RTCPeerConnection-getStats-timestamp.https.html` (2)
* `RTCPeerConnection-getStats.https.html?interop-2026` (13)
* `RTCPeerConnection-getStats.https.html?rest` (5)
* `RTCPeerConnection-iceConnectionState-disconnected.https.html` (2)
* `RTCPeerConnection-iceConnectionState.https.html` (12)
* `RTCPeerConnection-iceGatheringState.html?interop-2026` (2)
* `RTCPeerConnection-iceGatheringState.html?rest` (7)
* `RTCPeerConnection-mandatory-getStats.https.html` (1)
* `RTCPeerConnection-onicecandidateerror.https.html` (2)
* `RTCPeerConnection-restartIce-onnegotiationneeded.https.html` (1)
* `RTCPeerConnection-restartIce.https.html` (28)
* `protocol/crypto-suite.https.html` (6)
* `protocol/dtls-setup.https.html` (7)
* `protocol/fingerprint-change-requires-ice-restart.html` (2)
* `protocol/handover-failure.html` (1)
* `protocol/handover-media.html` (3)
* `protocol/handover-torture.html` (2)
* `protocol/handover.html` (2)
* `protocol/ice-state.https.html` (3)

</details>

Some cases on the last list use only data channels: `RTCIceTransport.html?rest` (4), `RTCPeerConnection-explicit-rollback-iceGatheringState.html` (3), `RTCPeerConnection-getStats.https.html` (up to 5 over both variants), `protocol/crypto-suite.https.html` (3), `RTCPeerConnection-createDataChannel.html?rest` (2), `RTCPeerConnection-restartIce.https.html` (2 or 3), `RTCPeerConnection-iceGatheringState.html?interop-2026` (1) and `protocol/dtls-setup.https.html` (1). `RTCPeerConnection-onicecandidateerror.https.html` also needs STUN or TURN.
