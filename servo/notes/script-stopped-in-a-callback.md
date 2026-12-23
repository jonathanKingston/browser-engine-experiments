# Script stopped in a callback

Servo stops script by returning false from an interrupt callback. SpiderMonkey then unwinds with no pending exception. A callback into script returns `JSFailed`, and `throw_dom_exception` asserted that an exception was pending. The unpatched pin has the plain assertion, and so did upstream `main` on 22 December 2026.

`workerstopped` relaxed the assertion for workers. `windowstopped` does the same for windows, which are stopped when Servo quits and, with `--multiprocess`, when a content process closes its page. Both use `can_continue_running()`, so a missing exception still fails the assertion while script may run. Servo has no time limit that stops a running script.

## Small pages

Each page stops script during a callback. Counts are runs that failed the assertion, on Linux x86_64 release builds.

| Page | Unpatched pin | `rtcdatachannels` | `windowstopped` |
|---|---:|---:|---:|
| 20 dedicated workers terminated | 1 of 1, all 20 workers | 0 of 3 | 0 of 3 |
| Shared worker whose frame is removed | 1 of 1 | 0 of 3 | 0 of 3 |
| Service worker unregistered, enabled by preference | 1 of 1 | 0 of 3 | 0 of 3 |
| [Window when Servo quits](../../crashes/servo/quit-during-callback.html) | 4 of 6 | 10 of 10 | 0 of 10 |
| Window closed with `--multiprocess` | 1 of 1 | 3 of 3 | 0 of 3 |

Open the window page with `--exit` and `--enable-experimental-web-platform-features`.

## Trusted types worker pages

The 45 pages ran with four processes, in alternating order. The crash lands on whichever page runs next.

| Build | Rounds with a crash |
|---|---:|
| `serviceworkers` | 3 of 10 |
| `rtcdatachannels` | 0 of 25 |
| `windowstopped` | 0 of 25 |

`workerstopped` had already fixed this one. Two of the three crashes came from a service worker and one from a shared worker.

## Comparison

The saved pair covers all 732 pages under `/service-workers/` and `/workers/` and the trusted types worker pages. Both builds pass 459, with no crash and no lost assertion. The three gained assertions in `unregister.https.html` are not from this patch: both builds passed them in eight more runs. The rooting lint reports no errors.

## Still open

Quitting while a stream's `size()` callback runs fails a different assertion, at `readablestreamdefaultcontroller.rs:654`, in 9 of 10 runs before this patch and 7 of 10 after. That code also expects an exception after every failure. It needs its own patch.
