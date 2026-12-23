# WebSockets over HTTP/2

Notes for `websocketh2`.

All 134 `websockets/` pages with `?wpt_flags=h2` that Chrome and Safari pass failed because WPT's HTTP/2 port only offers `h2` in ALPN and Servo opened every WebSocket with HTTP/1.1. The pages themselves loaded, so the server and its certificate work in this setup.

## How a connection is chosen

[RFC 8441](https://www.rfc-editor.org/rfc/rfc8441#section-3) forbids extended CONNECT before the server has sent `SETTINGS_ENABLE_CONNECT_PROTOCOL`. `hyper` and `h2` support the client side at the versions Servo locks, but `hyper-util`'s pooled client does not expose that setting. The connector reads the server's first settings frame instead, and counts the open connections to each origin that allow it. No crate is patched.

A WebSocket uses HTTP/2 only while such a connection is open. All others keep the HTTP/1.1 path and its `http/1.1` ALPN. A failed handshake over HTTP/2 fails the WebSocket and is not tried again over HTTP/1.1.

Both paths start after fetch has applied CSP, mixed content, blocked port and HSTS checks, and use the same `Origin`, cookies, credentials and response processing.

## WPT's server stalls shared connections

WPT's HTTP/2 server never sends `WINDOW_UPDATE`. A client can send 65,535 bytes of data on one connection, and then every upload or WebSocket message on it waits forever. Servo keeps one connection across pages, so pages that run after a page that sends 65 KB can time out. They pass when each has its own browser, or when the server acknowledges the data it receives.
