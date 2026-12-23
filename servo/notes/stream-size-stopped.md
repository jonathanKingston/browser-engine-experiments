# Script stopped in a stream callback

Servo stops script by returning false from an interrupt callback, and SpiderMonkey unwinds with no pending exception. See [the earlier note](script-stopped-in-a-callback.md). `ReadableStreamDefaultController::enqueue` calls the strategy's `size()` callback. On any failure it asserted that it could read an exception to error the stream with. The backtrace ends in `enqueue` at `readablestreamdefaultcontroller.rs:654`, called from the binding, on the unpatched pin and on every later build without this patch.

`streamstopped` returns early when there is no exception and `can_continue_running()` is false. The stream is left alone. A missing exception still fails the assertion while script may run, and a callback that throws still errors the stream and rethrows.

The transform stream's own `enqueue` needs the same check. It throws the readable side's stored error, which is unset when script was stopped. With only the first change, script in a terminated worker caught `undefined` from `controller.enqueue()`.

## Why it follows `windowstopped`

After `enqueue` returns, the binding calls `throw_dom_exception`, which asserts the same thing. `workerstopped` allows a stopped worker there, and `windowstopped` a stopped window. A build with the `size()` change but not `windowstopped` still crashed in windows, at `error.rs:102`: 8 of 9 runs on quitting and 9 of 9 on losing the browser process. Its workers did not crash.

## Crash counts

Linux x86_64 release builds, in alternating order. Each cell counts runs that failed an assertion. `size()` covers three pages: a readable stream, a transformer that calls `enqueue()`, and a transform stream with no transformer, each with a readable strategy.

| Script stopped during `size()` | Unpatched pin | `windowstopped` | `streamstopped` |
|---|---:|---:|---:|
| [Window when Servo quits](../../crashes/servo/quit-during-stream-size.html) | 20 of 20 | 20 of 20 | 0 of 20 |
| Window when Servo quits, three pages | not run | 30 of 30 | 0 of 30 |
| Window with `--multiprocess` whose browser process is killed | not run | 30 of 30 | 0 of 30 |
| Three dedicated workers terminated | 30 of 30 | 30 of 30 | 0 of 30 |
| Shared workers whose frame is removed | 30 of 30 | 30 of 30 | 0 of 30 |
| Service worker unregistered, enabled by preference | 24 of 30 | 25 of 30 | 0 of 30 |

`rtcdatachannels` also failed 20 of 20 on the first page. Open that page with `--exit` and `--enable-experimental-web-platform-features`.

Closing a frame, a popup or the last window with `--multiprocess` did not stop script on any build. A page's event loop is only dropped once the page has exited, so its script has already finished. The multiprocess row kills the browser process instead, and the content process then stops its script.

## Other callbacks

These use `Error::to_jsval`, whose assertion `workerstopped` and `windowstopped` already relax. Each cell adds five runs each of an underlying source's `pull()`, a sink's `write()`, a transformer's `transform()` and a writable strategy's `size()`.

| Script stopped during one of the four | Unpatched pin | `rtcdatachannels` | `windowstopped` | `streamstopped` |
|---|---:|---:|---:|---:|
| Window when Servo quits | 20 of 20 | 20 of 20 | 0 of 20 | 0 of 20 |
| Window with `--multiprocess` whose browser process is killed | 19 of 20 | 20 of 20 | 0 of 20 | 0 of 20 |
| Dedicated, shared and service workers | 58 of 60 | 0 of 60 | not run | 0 of 60 |

They need no further change.

`enqueue` has a second assertion, after `enqueue_value_with_size` rejects a size such as `NaN`. No run reached it without an exception: 0 of 25 on each of the unpatched pin, `rtcdatachannels` and `streamstopped`. The check runs no script, and the `RangeError` is set just before the assertion. It is unchanged.

## Comparison

The saved pair is the first of two rounds over 2,135 pages: streams, fetch, workers, service workers, compression, encoding streams and Blob streams. It ran `windowstopped`, then `streamstopped`. The second round reversed the order. `windowstopped` passed 1,537 and 1,534 pages, and `streamstopped` passed 1,538 both times.

No assertion was lost in both rounds. The saved pair lists 19 lost assertions, on `element-script.sub.html` and `element-meta-refresh.https.optional.sub.html`. Both pages timed out part way in that run and passed in full in the other five. The 16 pages that varied ran four more times on each build. The gains in the pair are also noise. `stale-css.html` passed 5 of 6 runs before and 3 of 6 after, and it fails now and then on both builds.

Three pages recorded `CRASH` before the patch and one after. None logged a panic, and all of them ran again without a crash. The kernel killed a `windowstopped` process for memory in each round.

`streams/readable-streams/bad-strategies.any.js` covers a `size()` callback that throws and one that returns an invalid size. It passes in a window and in all three kinds of worker on both builds.

The container had no IPv6, so the runs left out the WebTransport server, and `fetch/local-network-access/webtransport.tentative.https.html` was not run. The rooting lint reports no errors.
