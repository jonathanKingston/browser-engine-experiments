# WebSockets over HTTP/2

Notes for `websocketh2`, `websocketorder` and `inactivetasks`.

They target the 140 `websockets/` pages that Chrome and Safari pass and Servo failed: 134 pages with `?wpt_flags=h2`, `constructor/014.html` and `unload-a-document/005.html` with `?default` and `?wss`, and two back/forward cache pages.

The HTTP/2 pages failed because WPT's HTTP/2 port only offers `h2` in ALPN and Servo opened every WebSocket with HTTP/1.1. The pages themselves loaded, so the server and its certificate work in this setup.

## How a connection is chosen

[RFC 8441](https://www.rfc-editor.org/rfc/rfc8441#section-3) forbids extended CONNECT before the server has sent `SETTINGS_ENABLE_CONNECT_PROTOCOL`. `hyper` and `h2` support the client side at the versions Servo locks, but `hyper-util`'s pooled client does not expose that setting. The connector reads the server's first settings frame instead, and counts the open connections to each origin that allow it. No crate is patched.

A WebSocket uses HTTP/2 only while such a connection is open. All others keep the HTTP/1.1 path and its `http/1.1` ALPN. A failed handshake over HTTP/2 fails the WebSocket and is not tried again over HTTP/1.1.

Both paths start after fetch has applied CSP, mixed content, blocked port and HSTS checks, and use the same `Origin`, cookies, credentials and response processing.

## Results

Linux x86_64, `rtcdatachannels` against `websocketorder`, on all 1,036 `websockets` pages without HTTP/3, 970 `fetch` pages and 607 XHR, HTTP/2 and related pages:

| | Before | After |
|---|---:|---:|
| Pages passing | 1,758 | 1,884 |
| The 140 target pages | 0 | 122 |
| The 140 pages with a new browser for each page, with `inactivetasks` | | 133 |
| The 140 pages with a server that acknowledges data, with `inactivetasks` | | 136 |

Two of the gains, `element-meta-refresh.optional.sub.html` and `xmlhttprequest-timeout-overridesexpires.html`, also pass in some runs without these stages. The one lost page, `big-br-body.https.any.serviceworker.html`, crashed when the test machine ran out of memory. Servo grows to about 10 GB after `fetch/api/crashtests/huge-fetch` on both builds, and the page passed six repeats on both.

`websocketorder` was run as three reports, joined for the comparison. The base was one run.

After both comparisons, two `use http` lines in `websocket_loader.rs` were merged for rustfmt. The entries record the trees with that edit. A new build of them kept the same Rust test results and the same 182 passes on the 219 HTTP/2 and target pages with the server that acknowledges data.

The entries also build on the series through `workerrequestbody`, where the same 136 target pages pass with that server. `unload-a-document/001.html?default` missed its one-second deadline once in that run and passed seven of seven repeats there, on the measured build and without these stages.

The HTTP/3 server's startup check needs IPv6, which this machine lacks. Both builds ran without `--enable-webtransport-h3`, so the 237 HTTP/3 variants and `webtransport` were not tested.

## WPT's server stalls shared connections

WPT's HTTP/2 server never sends `WINDOW_UPDATE`. A client can send 65,535 bytes of data on one connection, and then every upload or WebSocket message on it waits forever. Servo keeps one connection across pages, so pages that run after a page that sends 65 KB can time out. Which ones do depends on the order of the run: 13 of the target pages in the comparison, and 25 and 31 in two other runs.

With a new browser for each page, three pages still time out, because each sends more than 65,535 bytes itself: `binary/002.html`, `binary/004.html` and `extended-payload-length.html`. All 134 pages apart from `005.html` pass when the server calls `acknowledge_received_data`. That change belongs in WPT, so no patch here works around it. The four `send-many-64K-messages-with-backpressure` pages now time out for the same reason instead of failing.

## One handshake at a time

`constructor/014.html` opens two sockets to a server that waits before replying, and expects the second to open later. RFC 6455 allows only one connection in the CONNECTING state for each address. `websocketorder` holds a lock for each address during the HTTP/1.1 handshake. The page failed four of four runs before and passed four of four after. RFC 8441 streams share a connection that is already open, so they do not wait.

## Closing a socket in `pagehide`

`back-forward-cache-with-open-websocket-connection-and-close-it-in-pagehide.window.html` never received `close`. The event loop collects a batch of messages and checks then which documents are fully active. The network reply arrived before the message that deactivated the page, and both were in one batch. The close task then ran in an inactive document, where its listener is skipped. `inactivetasks` makes the check again before each task and holds the task until the page returns.

The page failed eight of eight runs before, though it can pass when the machine is busy. With the patch it passed 12 of 15, and then 30 of 32 with a page that also looks for a late event. The rest look like a second gap. `ScriptThread::load` moves the `WindowProxy` to the new document while the old one is still marked fully active. A task that runs between the two sees the wrong `window`. Holding tasks on that condition could freeze a page whose navigation is then superseded, so that is not patched.

The comparison covers 2,271 navigation, history, messaging and event loop pages and 823 `websockets` pages without HTTP/2. It left out the HTTP/2 variants because of the stalls above. On those, both builds pass the same 182 of 219 pages when the server acknowledges data. `001.html` in `the-history-interface`, `document-write/iframe_005.html` and one assertion in `beacon-basic.https.window.html` failed in the recorded run, and in some of eight repeats on both builds. `navigation-unload-same-origin-fragment.html` failed six of eight repeats before and one after.

## Pages that still fail

| Page | Cause |
|---|---|
| `unload-a-document/005.html`, three variants | Not a WebSocket problem. A cross-origin `Location` setter must navigate a window in another process. That needs navigation messages between processes, with sandbox and "allowed to navigate" checks. |
| `back-forward-cache-closes-open-websocket-connection.tentative.window.html` | It expects the page to enter the cache with an open socket. HTML makes such a page unsalvageable, and the page without `tentative` checks for that. |

## Limits

* The HTTP/1.1 path ignores a configured proxy, as before. The HTTP/2 path shares fetch's connection, which uses it.
* A stream reset with `HTTP_1_1_REQUIRED` is not tried again over HTTP/1.1.
* If the shared connection closes between the check and the request, the request can go out on a new connection before its settings arrive.
* Neither path rejects a server that replies with an extension Servo did not request.

## Rust tests

`components/net/tests/websocket_loader.rs` covers two sockets sharing one connection, closing, the headers sent, rejected and malformed handshakes, a server without the setting, and handshakes in turn. The `servo-net` tests pass 404 with these stages and 400 without. The same seven fail on both on this machine.
