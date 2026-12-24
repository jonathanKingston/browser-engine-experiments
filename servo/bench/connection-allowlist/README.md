# Connection-Allowlist leak checks

These pages make requests that a [connection allowlist](../../notes/connection-allowlist.md) should block or allow. A local server logs every request, and the scripts compare that log with what each page expected.

```sh
servo/bench/connection-allowlist/leak.sh BINARY WPT_CHECKOUT
```

It takes about 13 minutes and runs everything in one process and with `--multiprocess`, except the middle click and the error page. It needs ports 9100, 9143, 9144 and 7055 of 127.0.0.1, and the certificates of the WPT checkout. `HOST_FILE` maps the test domains.

| Part | Expected |
| --- | --- |
| `subs`, `kids`, `misc`, `navs`, `navs&ok=1`, `f`, `i` | 104, 28, 68, 18, 27, 19 and 39 cases. `LEAKED: []` and `STRAY: []`. `NOT SENT: []`, except `al-track` in `subs`, which Servo does not load. |
| Service worker `navigate()` | `ok` on all 22 lines. Without `connectionallowlistclient`, the four `worker-blocks*` cases are `WRONG`, in a frame and at the top level. |
| Cross-site frame navigates its parent | The target gets `GET …/remote-target` without a list, and nothing with one. |
| Opener policy reports | `ok` on all 18 lines. Without `openerpolicyreportallowlist`, the `blocked` and `redirect-blocked` cases are `WRONG`. |
| Middle click | `/mid-allowed` is there and `/mid-blocked` is not. |
| Error page icon | `/loop` and `/bad`, and no `/favicon.ico`. |

`LEAKED` is a request that a list should have blocked. `STRAY` is one that no page planned. `NOT SENT` is one that should have been allowed, so a page that does not run at all cannot pass. `worker-list-redirect` reaches the server on purpose, because the proposal does not check the worker's list after a redirect.

`WebTransport` and WebRTC are not covered.
