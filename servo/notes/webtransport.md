# WebTransport

The stages from `webtransport` to `webtransportstats` add [WebTransport](https://w3c.github.io/webtransport/) over HTTP/3. It is behind `dom_webtransport_enabled`, which is off by default and on in Servo's experimental configuration. Upstream tracks it in [servo/servo#43779](https://github.com/servo/servo/issues/43779).

## Results

These measurements are from stage 919, `serviceworkers`. The patches were later refreshed to apply after stage 1058, `workerfetchbody`, and have not been measured again there. Only the context and one import list changed.

The pair covers 2,054 URLs on Linux x86_64 with the dummy media backend: all of `webtransport`, `websockets`, `fetch/api` and `streams`, the HTTP/3 server's own tests, and the CSP and local network access pages for WebTransport. Each build ran three times. The saved pair is the first run of each. Four pages outside this group change between runs of the same build, and all four differ in the saved pair, which records two as gained and two as lost. No page or assertion was lost in every run. Over 12 more runs, three of them behaved alike on both builds. The fourth, `websockets/back-forward-cache-with-open-websocket-connection-and-close-it-in-pagehide.window.html?default`, passed 1 of 120 repeats without these stages and 4 of 120 with them.

| | `serviceworkers` | `webtransportstats` |
|---|---:|---:|
| `webtransport`, `infrastructure` and CSP URLs, of 163 | 0 | 132 |
| Those that Chrome and Firefox both pass, of 109 | 0 | 104 |

The 132 URLs passed in all three runs. The pages in this group that still fail:

- `constructor-sharedarraybuffer` (four URLs, passed by Chrome and Firefox) needs shared memory, which Servo turns off.
- `idlharness`, `idlharness-writer`, `send-stream-stats`, `receive-stream-stats` and `stream-stats` need statistics for single streams, `WebTransportWriter` or `exportKeyingMaterial()`. `export-keying-material` needs the last of these. No URL among them passes in both Chrome and Firefox.
- The two `-ccns` back/forward cache pages are tentative.

`fetch/local-network-access/webtransport.tentative.https.html` passes in Chrome and Firefox. It needs the permissions of Local Network Access.

No page here needs more of service workers than `serviceworkers` has.

## Design

- `components/net/webtransport` runs the sessions. Content processes only exchange messages with it.
- `quinn` provides QUIC. `h3` provides only variable-length integers and QPACK. The build gains six crates and no version of an existing one changes. The binary grows by 2.5 MB (1.1%) with the settings of `replay_servo.py`. A clean build took 49 minutes of processor time, against 51 without these stages, so the cost is within the noise of one run each.
- Every session has a connection of its own, so `allowPooling` has no effect. HTTP/2 is not supported.
- Data moves only when the script asks. A stream can hold 1 MB that the script has not read and a connection 8 MB. The server can have 100 streams of each kind open unless the page expects more. Datagrams beyond the 256 allowed to the script replace the oldest ones in a 1 MB buffer.
- A connection that is silent for 30 seconds is lost. The page may learn of it up to ten seconds later.
- Sessions refuse to start if a proxy is configured for the server, because QUIC would bypass it.

## Checks beyond WPT

These ran against local servers that misbehave, with the final build. The page stayed responsive, the browser stayed near 200 MB and the server saw the connection close.

- Endless data on a stream, on the session stream, in datagrams, in new streams and in drain capsules. A server that never reads, never answers, aborts the connection or disappears.
- Terminating a worker and removing a frame close their sessions.
- Certificate hashes: a P-256 certificate valid for 13 or for exactly 14 days connects. One that is valid for longer, expired, not yet valid, RSA or P-384 is refused, as is a wrong hash. The same certificate without a hash is refused too.

## Known gaps

- A relative URL throws a `SyntaxError`. The current specification resolves it, but WPT expects the error, as Chrome and Firefox do.
- `congestionControl` is always `"default"`. The groups of `sendOrder` share the bandwidth only approximately, and the order of datagrams is ignored.
- Not tested: IPv6, servers other than WPT's and `aioquic`, a configured proxy, macOS and Windows.
- `h3` is pinned to an exact version because the part in use has no stable interface.

Drop these stages when upstream Servo ships the interface.
