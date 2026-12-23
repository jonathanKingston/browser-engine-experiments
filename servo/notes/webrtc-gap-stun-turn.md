# STUN and TURN servers for WebRTC

Servo ignored `iceServers`, so only peers that can reach each other directly connected. The entries here make [the libwebrtc backend](webrtc-libwebrtc.md) use them.

| Entry | What it does |
| --- | --- |
| `rtciceservers` | Passes the servers and later changes to libwebrtc. Gathers server-reflexive and relayed candidates, also with `iceTransportPolicy: "relay"` |
| `rtcicecandidateerror` | Fires `icecandidateerror` when a server fails |

They follow `rtcdtlsrole`. The default backend, `rtc`, keeps gathering host candidates only. See [what it would need](#what-rtc-would-need).

## How it works

* **Failure.** Relay only counted as blocked, because there were no servers. Now it is blocked without a TURN server, or once gathering ends without a candidate. libwebrtc waits forever in that case.
* **Changes.** `setConfiguration()` takes effect with the next gathering. The next offer restarts ICE if the servers or the policy changed, as RFC 9429 section 5.2.2 asks.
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

RESULTS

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
* A relay does not connect to a peer that only has a `.local` name, as in Chromium. libwebrtc will not tell the server that address. The peer needs a server, too.
* TURN over TLS was only tested up to the name lookup. A real server has not been tried, nor a certificate that must be refused.
* libwebrtc silently skips TURN servers on ports below 1024 other than 53, 80 and 443, without an `icecandidateerror`.
* Two entries for the same TURN server over UDP with different credentials share a socket, and gathering then takes much longer than ten seconds.
* `url` and `relayProtocol` of `RTCIceCandidate` stay null.
* `iceCandidatePoolSize` has no effect. Only one IPv4 network is used, and no IPv6.
* `statistics_follow_the_connection` failed in 1 of 96 runs on a busy machine without these entries and in 4 of 96 with `rtciceservers`. The count of closed data channels is sometimes still 0 when the channel closes. The cause was not looked into.
