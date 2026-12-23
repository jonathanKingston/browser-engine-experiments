# STUN and TURN servers for WebRTC

Servo ignored `iceServers`, so only peers that can reach each other directly connected. The entries here make [the libwebrtc backend](webrtc-libwebrtc.md) use them.

| Entry | What it does |
| --- | --- |
| `rtciceservers` | Passes the servers and later changes to libwebrtc. Gathers server-reflexive and relayed candidates, also with `iceTransportPolicy: "relay"` |
| `rtcicecandidateerror` | Fires `icecandidateerror` when a server fails |

They follow `rtcdtlsrole`. The default backend, `rtc`, keeps gathering host candidates only. See [what it would need](#what-rtc-would-need).

## How it works

* **Failure.** Relay only counted as blocked, because there were no servers. Now it is blocked without a TURN server, or once gathering ends without a candidate. libwebrtc waits forever in that case.
* **Changes.** `setConfiguration()` takes effect with the next gathering. The next offer restarts ICE if the servers or the policy changed, as RFC 9429 section 5.2.2 asks. This is the only part of `rtciceservers` that the default build has.
* **Content Security Policy.** When candidates are prohibited, libwebrtc is given no servers. Its own setting for “none” only filters what it reports, and would still contact them.
* **Errors.** `address` and `port` are always null, because no candidate has exposed them. libwebrtc also asks each TURN server as a STUN server. An error from that is left out unless script listed the server for STUN.

## What a page could learn

libwebrtc already uses `.local` names for host candidates and blanks the related address of a server-reflexive one. Looking at its output with a server on this machine showed four more ways to the local address. The driver closes them in events, offers, answers, local descriptions, statistics and the selected pair:

* **Foundations.** They are a CRC-32 of the type, the local address, the protocols and a secret number. CRC-32 is linear, so comparing the foundations of a host and a relayed candidate cancels the secret. A script then tried every address in `192.0.0.0/16`, `192.168.0.0/16` and `10.0.0.0/16`, and only the real one fitted. Pages now see 1, 2 and so on. Other users of libwebrtc may have the same problem.
* **Related address of a relayed candidate.** This is the reflexive address, which is the local one if the server is on the same side of the NAT. It is now `0.0.0.0` with port 0.
* **Reflexive candidate from such a server.** It has the local address itself. It is withheld, unless the address is public. libwebrtc still uses it.
* **Default address in a description.** libwebrtc repeats the address of one candidate in the `c=` line. If it is the local one, the line gets `0.0.0.0` and the port becomes 9.

## Tests

`rtc-turn`, which `rtc` already depends on, has a TURN server without sockets. The tests of the crate give it sockets on this machine and count every datagram. It can pretend that clients are behind a NAT. Nothing is installed, and no public server is used.

| Tests of `components/webrtc` | Passed | Failed | Ignored |
| --- | ---: | ---: | ---: |
| libwebrtc before | 50 | 0 | 6 |
| libwebrtc after both entries | 59 | 0 | 6 |
| `rtc`, before and after | 57 | 0 | 0 |

The same checks ran in pages of a full build, headless on Linux x86_64:

| Page | Before | After |
| --- | --- | --- |
| Candidates with a STUN and a TURN server | Host | Host, server-reflexive and relayed, with no local address |
| Relay only on both sides, over UDP and over TCP | Fails | Connects through the server and delivers a message |
| `setConfiguration()` with a STUN server, then an ICE restart | Host | Host and server-reflexive |
| Four servers whose names do not exist | No event | Four events, with null `address` and `port` |
| `webrtc 'block'`, with servers, `setConfiguration()`, relay only and `restartIce()` | No packet to the server | No packet to the server |

[The 430 WebRTC pages](../results/controls/rtciceservers-libwebrtc.json.gz) of WPT gave the same results for `rtcdtlsrole` and `rtciceservers`, both with libwebrtc: 105 pages, 1,593 of 3,577 assertions, 15 timeouts and no crashes. Most of them have no servers or only check the configuration. The one about failing servers needs `addTrack()`.

[With `rtcicecandidateerror`](../results/controls/rtcicecandidateerror-libwebrtc.json.gz), they gain the two assertions about `onicecandidateerror` in `idlharness.https.window.html`. That run lost `protocol/candidate-exchange.https.html?interop-2026`, which is intermittent: the state sometimes reaches `completed` before the page looks. In 40 repeats of each build, it failed 8 times for `rtcdtlsrole`, 3 for `rtciceservers` and never for `rtcicecandidateerror`.

The default build was measured before and after both entries. It passes 103 pages each time, gains the same two assertions and loses none.

`RTCPeerConnection-onicecandidateerror.https.html` fails until `addTrack()` works. After that, its first case will still fail, because it expects an address whenever the port is not 0, and both are null here. The second case lists four servers. A page with the same servers but a data channel got exactly the URLs that it expects.

## Landing

`rtclibplatforms` still applies after these entries. `rtctransceivers` and `rtclocaltracks` do not, because they also follow `rtcdtlsrole` and add lines in the same places. Whichever lands second needs a rebase and `lands_after`. Most conflicts are import lists and declarations next to each other. In `libwebrtc/driver.rs`, keep the longer version of the gathering state event, which notices when no candidate was found.

## What `rtc` would need

`rtc` leaves sockets, names and gathering to its user. `rtc-turn` has a client for STUN and TURN over UDP. The driver would need the rest:

* Look up the names of servers without blocking the connection.
* Run a client for each server, with its own timers, and refresh allocations and permissions.
* Frame messages over TCP, and add TLS for `turns`.
* Send what the ICE agent addresses from a relayed candidate through the right client, and hand back what arrives there.
* Gather over time. Today all candidates are ready at once.
* Report errors, and hide the same addresses as above. Its foundations need the same check.

This repeats what libwebrtc has, so it is only worth it if `rtc` stays the default.

## Known gaps

* `stuns` servers are ignored, because libwebrtc would use them without encryption.
* A relay does not connect to a peer that only has a `.local` name, because libwebrtc will not tell the server that address. The peer needs a server, too.
* TURN over TLS refuses a server with a self-signed certificate, and reports an error. A server with a trusted certificate has not been tried. libwebrtc has its own list of roots, so certificates that Servo was told to trust do not count.
* libwebrtc skips TURN servers on some ports, such as port 1, without an `icecandidateerror`.
* Two entries for the same TURN server over UDP with different credentials share a socket. The second got no candidate, and gathering had not ended after eleven seconds.
* `url` and `relayProtocol` of `RTCIceCandidate` stay null.
* `iceCandidatePoolSize` has no effect. Only one IPv4 network is used, and no IPv6.
* `statistics_follow_the_connection` failed in 1 of 96 runs on a busy machine without these entries and in 4 of 96 with `rtciceservers`. The count of closed data channels is sometimes still 0 when the channel closes. The cause was not looked into.
