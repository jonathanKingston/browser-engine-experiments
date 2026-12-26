# WebDriver BiDi over a Classic session

The first failure was in HTTP New Session. Servo's `web_socket_url` capability check returned `UnsupportedOperation`. The WebDriver crate treated that result as a mismatch, so the client received `session not created` before it could connect.

The pending [wdbidisession patch](../pending/wdbidisession/servo.patch) implements the [WebDriver BiDi upgrade](https://www.w3.org/TR/webdriver-bidi/#establishing) and one command, `session.status`. The existing capability matcher still selects the candidate. Only a selected `webSocketUrl=true` starts a listener. Servo binds before returning the URL, and setup errors discard the session.

The listener accepts the exact advertised loopback host, port and session resource. It rejects requests with an Origin header, consistent with Servo's empty HTTP origin allowlist. The listener runs on one thread and allows up to 16 connections including handshakes. A handshake has five seconds to finish. On deletion, Servo stops listening and allows up to 250 ms for close frames before dropping the remaining tasks.

## What the client can do

The [local client](../bench/webdriver-bidi.py) checks that an unmatched capability candidate cannot opt the session in. It then creates an upgraded session, checks response IDs and readiness, disconnects, reads the same document title over HTTP, opens two more sockets, exchanges status messages concurrently and runs a Classic script. HTTP deletion closes both sockets. A fresh Classic session has no WebSocket URL.

Use `python3 servo/bench/webdriver-bidi.py PATH_TO_SERVO --wpt PATH_TO_WPT` from the experiments root. The pinned WPT tree supplies the Python WebSocket library. All connections stay on loopback.

BiDi-only sessions, remote listeners, `session.end`, subscriptions, browsing contexts and script commands over BiDi remain outside this change. End the session with HTTP Delete Session. The WebSocket cannot control page content or change permissions.

## Matched results

The [focused pair](../pending/wdbidisession/focused.json.gz) covers seven local files, one run per build. The pinned WPT clients reached the command handlers in both BiDi files.

| WPT file under `webdriver/tests/` | Stage 3044 | With patch |
|---|---:|---:|
| `classic/new_session/websocket_url.py` | 2/3 | 3/3 |
| `bidi/session/status/status.py` | 0/1 | 1/1 |
| `bidi/errors/errors.py` | 0/2 | 2/2 |
| `interop/bidi_upgrade.py` | 1/4 | 3/4 |
| `classic/new_session/default_values.py` | 6/6 | 6/6 |
| `classic/status/status.py` | 2/2 | 2/2 |
| `classic/delete_session/delete.py` | 3/3 | 3/3 |
| **Passing subtests** | **14/21** | **20/21** |
| **Passing files** | **3/7** | **6/7** |

The remaining interop setup error, `test_bidi_session_with_different_capability`, requests `acceptInsecureCerts=true`. The fixture reports `StopAsyncIteration`. A direct capability check confirmed both binaries refuse that request with and without BiDi, then accept a Classic fallback with certificate validation enabled. No TLS or permission setting changed.

The builds used experiments `b779b15e4837aad525edfa04ce0a7b3ffd206cf2` at `stacklimitrace`, Servo `158dd1a9887feeb86dae5d533e8e57273a1ee848` and WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. The [source records](../pending/wdbidisession/stage.json) give the before and after trees. Both ran on Debian 13 x86_64 with Rust 1.99.1, the quick release profile, incremental compilation disabled, dummy media, `rtc`, headless multiprocess and one WPT worker.

At stage 3054 (`2030baf472897980b8bccf15f9bc8ac7de22c1fc`), the patch applied and passed Rust formatting checks. The repository warned that the measurements use the earlier Servo and HTTP trees. Stage 3054 has no runtime result here.
