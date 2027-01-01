# Multiprocess mode

`servoshell` runs pages in content processes, one per registered domain within a browsing context group. The pending entry `multiprocessdefault` makes this the default on Linux, macOS and Windows. `--single-process` turns it off. `--multiprocess` still works, and older builds need it.

Before that entry, one process was the default. The [first comparison](#the-first-comparison) found few differences. The entries in the batch that ends in `multiprocessdefault` fix the ones traced to processes.

## Which mode a tool uses

WPT runs, the fuzzer and the site survey name one process, because their saved results used it. `servo_wpt.py --multiprocess` runs pages in content processes. A report records that, and a pair or full run can't mix the two. Full runs score content processes from `multiprocessdefault` on, after one run of the same build in each mode. [Record full runs](../README.md#record-full-runs) has the steps. `process_flags` in `scripts/replay_servo.py` picks the option for a build, since builds from before the change reject `--single-process`.

Other scripts start the browser as a user would. The page load, benchmark and memory scripts are among them, so their saved Servo results change with the default. Compare a build from before the entry with a later one by passing it the same mode.

## The batch that made it the default

The batch was built on `hyphensproperty` and tested on Ubuntu x86_64 with four cores.

| Check | One process | Default |
| --- | --- | --- |
| 404 standard pages, 3,663 results, two runs each | — | no differences |
| 4,500 pages, 105,395 results, two runs each | 597 and 650 seconds | 583 and 646 seconds |
| Tab test, 26 cases | as expected | as expected |
| [Sites kept apart](site-isolation.md) | 0 of 6 | 5 of 6 |

The 4,500 pages are 3,000 picked by a hash of their address from all of WPT but test262, and 1,500 from the areas that cross processes. One result differed between the modes in both runs, and 26 varied within one mode. They are on 13 pages, which ran three more times in each mode. One page then failed every time with content processes:

* `trusted-types/ServiceWorkerContainer-register-from-ServiceWorker.https.html` times out in most runs. A service worker calls `register()` and then waits for `updatefound`. From reading the code, the reply comes through the client's channel and the event through the worker's own, so the event can win. It is not fixed. Pages are not affected, since both messages use one channel there.

`unloading-documents/unload/004.html` varies in both modes, but more with content processes: it failed in 5 of 12 runs, and in 1 of 17 with one process. That was not traced.

No page was lost against `hyphensproperty` in one process.

### Memory and start-up

| | One process | Default |
| --- | --- | --- |
| Blank page, peak | 206 MB | 226 MB |
| Text page, peak | 369 MB | 392 MB |
| Script page, peak | 342 MB | 367 MB |
| Image page, peak | 469 MB | 607 MB |
| Launch to first paint | 80 ms | 107 ms |
| One tab, settled | 216 MB | 249 MB |
| Four tabs on four sites | 235 MB | 332 MB |
| Eight tabs on eight sites | 262 MB | 440 MB |

These are medians of three loads and twelve starts from [servo_footprint.py](../../scripts/servo_footprint.py), and of two runs for the tabs. Builds without release settings, so only the differences count. The tabs hold a small page each, opened over WebDriver, which adds a process per tab for its blank page. The image page decodes 48 pictures of 2.5 MB, so the extra 138 MB is about one more copy of each. That was not traced.

## When a process ends

The operating system or a crash can end a content process. The constellation used to keep its event loop, so a new document of that site joined a process that was gone, and its load hung.

* The constellation now learns of it from the process, and from a message that can't be delivered. It drops the event loop, its WebGPU thread and its documents.
* A tab or frame that showed one of the documents shows the crash page. Only the frame changes if the page around it is on another site. Other history entries load again when they are visited.
* A service worker manager that ended starts again for the next request.
* The storage thread closes the IndexedDB connections of the process and aborts its transactions. It finds them by process id. A sandbox that gives the process another id, as one with its own process namespace would, needs another key.
* When the browser itself is killed or crashes, its content processes exit. They kept running before `orphanedprocesses`.
* With `--hard-fail`, a panic on any thread of a content process ends the browser, as it does with one process.

The tab test kills processes to check each of these, except the last one and WebGPU.

### When a process ends as it starts

A new content process connects to the browser, which then sends it what to run. The constellation waited for that connection, and can't handle anything else meanwhile. If the process ended first, the wait never did. If the system couldn't start it at all, the constellation panicked. Either way, no page could load a document that needs a new process after that.

With the pending entry `failedstarts`, the browser also watches the process while it waits, and gives up once the process has ended. The wait only ends when a message arrives, so the browser then sends itself one in place of the process. If that fails, as when too many files are open, it tries again every 20 ms. What the process was to run is then dropped. That includes the channel whose end tells the constellation about a process that ends later, so all of the above applies: the page gets a crash page, and a manager of workers starts again with the next worker. If the process of the crash page doesn't start either, the tab or frame stays empty, and the browser doesn't try again by itself.

The constellation now also keeps the document that a process was to load, even if the process can no longer take it. Without that, there would be nothing to replace with a crash page.

[`failed-starts.py`](../bench/failed-starts.py) adds a frame on another site every 0.7 seconds, half of them through a redirect, and makes the new processes fail for five seconds. It counts the frames whose script ran:

| How processes fail | Before the entry: frames before, during, after | With the entry | Crash pages |
|---|---|---|---:|
| The browser's program is gone | 5, 0, 0 | 5, 0, 7 | 7, which fail too |
| The process ends at once | 5, 0, 0 | 5, 0, 7 | 7, which fail too |
| Every other process is killed within milliseconds | 5, 0, 0 | 5, 2, 7 | 5 |

Shared and service workers run again afterwards. If the first process of a tab is killed, the tab shows the crash page.

An empty page takes as long to open as before: 162 ms against 164 ms. The median ratio of 60 pairs is 0.99.

| Check, against a build with `webglnames` | Result |
|---|---|
| WPT on the same 14,356 pages, with separate processes | Three differ once. `flexbox-align-self-horiz-001-table.xhtml` is the only one that fails just after, and it passes in all of 12 repeats. |
| The same in each process mode, earlier build | Three differ once in each. In 12 repeats on each build, none is clearly worse: `caption-orthogonal-margin-in-table-block-axis.html` fails 10 times before and 12 after, `inline-block-baseline-with-block-in-inline-001.html` 9 and 10. |
| 2,099 Khronos WebGL pages, without most of `deqp`, earlier build | Four differ once. In 12 repeats all four pass on both builds. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000, earlier build | The same four fail on both builds: `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287`. |
| WebGL timings, 12 rounds, and Speedometer 3, five rounds, earlier build | No clear difference: the geometric mean of Speedometer before/after is 0.996, and 1.005 with a copy of the old build. The [results](../bench/compare/failedstarts) have every round. |

The checks marked as earlier ran on a build before a review. The final one only changes how the wait ends when a process has ended. It ran `failed-starts.py`, the empty page, two new unit tests and WPT with separate processes. The tests of `servo-constellation` need `--features multiprocess`, and the `derive` feature of `zeroize`, which a build of the whole browser turns on.

On macOS, the code for this was only read and not run.

What stays:

* With `--sandbox`, the browser still waits for ever for a process that ends before it connects. No page loads in that mode anyway.
* A process that stays alive without connecting still holds up the constellation.

### Memory reports after a crash

This is the pending entry `endedreporters`, after `endedcanvases`. The browser asks every page and worker for a memory report, through a sender that each of them registers. They unregister when they end by themselves. Those of a process that crashed or was killed stayed, which had two effects:

- One socket stayed open in the browser for each such process.
- The next memory report sent a request to them, and the thread for all reports stopped at the error. `about:memory` then never answered, until the browser was started again.

Each reporter now belongs to a process. The constellation tells the thread when a process has ended, after it has waited for it, and all its reporters go. If a process crashes at the same time as a report, the thread logs that and goes on.

| [`memory-after-crash.py`](../bench/memory-after-crash.py): reports after three pages were killed | Before | After |
|---|---|---|
| First report | No answer | 5 of 5 processes |
| Second report | No answer | 5 of 5 processes |

| [`ended-canvases.py`](../bench/ended-canvases.py): open files that stay for each killed process | Before | After |
|---|---:|---:|
| With a WebGL canvas, with a 2D one, or without any | 1 | 0 |

| Check | Result |
|---|---|
| WPT on the same 14,356 pages, against the build for `endedcanvases` | Six differ once with separate processes, and two in one process. In 12 repeats on each build, one fails more often after: `event-listener-not-fully-active-navigated.html`, with 1 failure before and 4 after. In earlier repeats, the build before failed it 5 times and three older ones 3 or 4 times. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | The same four fail on both builds: `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287`. |
| Speedometer 3, five rounds over 32 suites | No clear difference: the geometric mean of before/after is 1.010, and 1.011 for the build before against a copy of itself. The [results](../bench/compare/endedreporters) have every round. |

**What else waits for a process.** I read the places where a thread of the browser waits for an answer, and looked for those where it comes from a page's process:

- Request bodies that are cut off have [an entry of their own](#uploads-that-are-cut-off).
- WebGL uploads, display lists and WebDriver get an error, and go on.
- Developer tools mostly get an error too. In a few places, for example when they walk the tree of a page, they would stop at it. This needs connected tools, and I haven't tried it.

### Uploads that are cut off

This is the pending entry `cutoffuploads`, after `endedreporters`. It lands after `receivedmemorylimits`, which changes the same function. A page's process hands the body of a request to the browser in parts, and the browser had one signal for "this was all" and "no more will come". That had two effects:

- A streamed body that was cut off ended like a complete one. The server couldn't tell the difference, so it could store half an upload as a whole one.
- For other bodies, which the browser collects before it sends them, the loop that collects them never ended once the page's process was gone. Each one kept a thread busy.

Now only a real end counts as one. If the parts stop without it, the request fails, both for the page and for the server.

| [`cut-off-uploads.py`](../bench/cut-off-uploads.py), HTTP/1.1, five runs on each build: what the server got | Before | After |
|---|---|---|
| A stream with an error after its first part | Complete, 5 of 5 | Failed, 5 of 5 |
| A stream of an aborted `fetch` | Complete, 2 of 5 | Failed, 5 of 5 |
| A stream whose page process was killed | Complete, 5 of 5 | Failed, 5 of 5 |
| A stream whose frame was removed | Failed, 5 of 5 | Failed, 5 of 5 |
| A stream that closes, and an empty one | Complete, 5 of 5 | Complete, 5 of 5 |
| A text or a blob whose frame was removed after it was sent | Complete, 5 of 5 | Complete, 5 of 5 |
| 300 texts whose page process was killed: load of the browser afterwards | 210% to 225% of a core in 4 of 5 | 3% of a core in 5 of 5 |

Over HTTP/2, four runs of each case on each build gave this. It used a small local server, which isn't in the repository:

| What the server got | Before | After |
|---|---|---|
| A stream with an error, or whose page process was killed | Complete, 8 of 8 | Reset, 8 of 8 |
| A stream of an aborted `fetch` | Complete, 3 of 4 | Reset, 4 of 4 |
| A stream that closes, and an empty one | Complete, 8 of 8 | Complete, 8 of 8 |

- **How it ends:** HTTP/1.1 closes the connection without the last chunk, and HTTP/2 resets the stream.
- **A known length:** these bodies, such as a file, are collected first. If one stops short, nothing is sent. The new test in `servo-net` covers this and streams, each with an end, an error and a closed channel. It fails without the patch.
- **Sent once:** the server got exactly one request in every run with a single upload, on both builds.
- **After the page is gone:** texts and blobs in memory that the browser already has in full are still sent.

| Check | Result |
|---|---|
| Tests of `servo-net` | 502 pass and 7 fail, the same 7 without the patch. They fail on the test machine, which has no IPv6, or because of shared state between tests. |
| Upload timings, 12 rounds: 300 small ones, five of 20 MB, and one stream of 5,000 parts | No clear difference: before/after is 1.024, 1.001 and 1.037. |
| WPT on 2,094 pages for `fetch`, `xhr`, `streams`, `beacon` and `service-workers`, and the usual 14,356 | On the first set, 12 differ once with separate processes and four in one process. On the second, five and six. In 12 repeats on each build, none changes for good. `beacon-basic.https.window.html` failed 7 of 24 times after and 4 before, and then 5 of 28 after and 5 of 29 before. `event-listener-not-fully-active-navigated.html` failed 3 of 12 after and 1 before, as it varies on older builds. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 26000 | The same four fail on both builds: `layout-26083`, `svg-26195`, `canvas-26270` and `dom-26287`. `svg-26104` takes about 15 seconds, close to the limit, and timed out once. In three more runs on each build it timed out once, on the build before. |
| Speedometer 3, five rounds over 32 suites | No clear difference: the geometric mean of before/after is 1.003, and 1.001 for the build before against a copy of itself. The [results](../bench/compare/cutoffuploads) have every round. |

Servo's main branch at `752f3bc3` (29 December 2026) has the same code as the pin in all these places, so there is no upstream fix to use instead.

## The first full run

The first full run with `--multiprocess` was on macOS at stage 2978, `avifsignature`. It passed 114,672 pages, against 114,683 with one process on the same build. 46 pages crashed, against one. The pending batch that ends in `quietprocessexit` fixes these causes:

| Pages | Cause | Entry |
| --- | --- | --- |
| 31 crashes, and timeouts under `clear-site-data` and `client-hints` | The browser hung on a `Clear-Site-Data` header, and later pages in it hung too | `storageclearer` |
| 14 crashes | A response header with a lone carriage return could not be read by the page process | `carriagereturns` |
| `gpc/navigator-globalPrivacyControl.https.html` | A changed preference did not reach shared and service workers | `workerpreferences` |
| `canvas-visited-privacy.html` and `2d.imageData.createImageBitmap.svg.dataURI.html` | An SVG image was drawn without the HTML in it | `foreignobjectlists` |
| None | Page processes crashed at exit when the browser was gone | `quietprocessexit` |

The first two share a pattern. A callback runs on the router thread in this mode, and on the thread that sends in the other. It must not wait for anything there, and what it sends must be readable after serialization. I searched the callbacks in the tree for direct waits and found no other.

Not fixed: `ServiceWorkerContainer-register-from-ServiceWorker.https.html` times out, because the worker can miss `updatefound` for the worker it registers. `multiple-append-mutated-in-unload.https.html` hangs in both modes.

## The first comparison

This was at stage 1289 (`capturedeviceids`) and on the unpatched pin, on Ubuntu x86_64 with four cores.

### WPT

4,047 pages, weighted to areas that cross processes, ran twice in each mode. Pages that already timed out or passed nothing were left out. Up to 37 content processes ran at once.

| Runs | Time each |
| --- | --- |
| Single process | 551 and 567 seconds |
| Multiprocess | 606 and 621 seconds |

Of 87,201 results, 17 on four pages differ between the modes in every run. Another 55 on 19 pages vary between runs of one mode.

| Pages | With `--multiprocess` | Cause |
| --- | --- | --- |
| `cookiestore/cookieStore_delete_arguments.https.any.html`, the same in a service worker, and `cookieStore_set_limit.https.any.serviceworker.html` | `PASS` to `TIMEOUT` | Upstream. A cookie crosses processes as text, and `hyper_serde` rejects one without a name when it parses it. The network thread logs a deserialization error, drops the message and never replies. The first page fails the same way on the pin. The pin does not have service workers on in WPT, so the other two were not compared. `namelesscookies` fixes these. |
| `dom/nodes/moveBefore/moveBefore-range-iframe-crash.html` | `TIMEOUT` to `PASS` | Not traced. It depends on the pages before it: alone it passes in both modes, on both builds. |

Eight reference tests timed out once each in the multiprocess runs, and none in the single-process runs. The pin does this too. Its 343 reference tests from the sample had two extra timeouts in one multiprocess run and one in another, on different pages. `lateepochs` fixes it: a message that the painter needed for the screenshot could arrive after it was asked for one, and it did not look again. It then looked at each such message, also before the frame that shows the new content, so a screenshot could show the old picture. `epochframes` waits for that frame. That gap was found by reading the code and never seen: of 23,000 screenshots right after a color change, with and without `epochframes` and in both modes, none hung or was stale. 1,347 reference tests gave the same results in both modes, apart from `chromium-paint-holding-timeout.html`, which fails or times out on both builds.

The remaining pages that vary are service worker, redirect, popup and performance timing tests. Most vary in both modes.

The memory profiler panics about five times in each multiprocess run, with `UnregisterReporter: 'system-content-…' name is unknown`. The constellation unregisters each process that ends, whether or not the process had registered. The pin panics too. `unknownreporter` fixes it. `servo_wpt.py` still prints panics, because in builds before `endedprocesses` only one in a page's script thread ends the browser in this mode.

## Tabs

[webdriver-tabs.py](../bench/webdriver-tabs.py) drives several tabs and frames over WebDriver, and ends content processes to see what survives. It takes under a minute:

```sh
python3 servo/bench/webdriver-tabs.py path/to/servo/target/release/servoshell
```

Storage, broadcast channels, shared and service workers, locks, cookies, the clipboard, messages up to 70 MiB, history, input in frames and data channels give the same results in both modes.

These cases failed with `--multiprocess` before their fix:

| Case | Before | Fixed by |
| --- | --- | --- |
| `device-ids` | Tabs of one origin saw different ids for one device, and new ones after closing. `capturedeviceids` kept them in a static, so each process had its own | `sharedids` |
| `database-of-ended-process`, `transaction-of-ended-process` | An upgrade or a transaction stayed blocked by a process that was killed. The pin does the same with the upgrade. The transaction case is newer | `endedidbclients` |
| `frame-whose-process-ends`, `frames-after-their-process-ends`, `tab-after-its-process-ends` | Loading the site again hung. The first does so on the pin too, and the others are newer | `endedprocesses` |
| `service-worker-whose-process-ends` | The worker could not be used again | `endedprocesses` |
| `browser-that-is-killed` | Its five content processes kept running | `orphanedprocesses` |

The script lists failures it expects in `KNOWN`, each with its reason. It prints them but only exits with an error for anything else that fails, or for a known failure that passes.

`closing-a-busy-tab` sometimes panics with `parent_proxy.currently_active().is_some()` in `windowproxy.rs`, when a frame starts to load as the page around it closes. It happens in both modes and before these patches: once in 12 runs in one process on `hyphensproperty`. It isn't fixed.

Two checks fail in both modes and on the pin, so they are not about processes. A blob URL still loads after the tab that made it closes, and `popup.close()` leaves a popup on another site open. A third, `open("", name)`, did not find a named frame on another site at stage 1504. At stage 1756, `topanchormode`, it does.

The pin has no locks, media devices or data channels to compare. Its service worker case fails in both modes.

The ids still change when Servo restarts, in both modes. The specification asks a browser to keep them for sites that had access to a device, until the user clears other storage for the site.

## Checking a batch

[multiprocess-urls.txt](../bench/multiprocess-urls.txt) has 404 of the pages above. They gave the same results in all four runs of the large sample, and leave out the known differences. On the last build of a batch, run them twice in each mode, then run the tab test:

```sh
for run in 1 2
do
  for mode in single multi
  do
    "$out/servo/.venv/bin/python" scripts/servo_wpt.py --out "$out" --wpt "$wpt" \
      --harness h2flow --stage "$stage" --urls servo/bench/multiprocess-urls.txt \
      --processes 4 --report "$out/$mode$run.json" $([ $mode = multi ] && echo --multiprocess)
  done
done
python3 servo/bench/webdriver-tabs.py "$out/servo/target/release/$stage" --out "$out/tabs.json"
python3 scripts/servo_modes.py --single "$out"/single?.json --multi "$out"/multi?.json \
  --tabs "$out/tabs.json" --save batch
```

The last command writes `servo/results/multiprocess/batch-$stage.json`, even if something differs. Commit it with the batch. The dashboard shows the newest one beside the wide comparison, which `--save wide` keeps for a larger sample. Remove a saved file before saving the same stage again.

`$out` and `$wpt` are the directories from [Replay a patch](../README.md#replay-a-patch). Each run took 39 to 43 seconds with four processes, so all four add just under three minutes. The first check found no difference in 3,663 results. The report records the mode, and a run fails if no content process appeared. `device-ids` needs `sharedids`, so builds before that stage fail it.

If either script reports a difference:

1. Repeat it. `servo_modes.py` lists a page that varies within a mode apart from one that differs.
2. Run it on the build before the batch and on the unpatched pin, in both modes, to see where it starts.
3. Trace the cause. Fix it if it is ours, and note it here if it is upstream.

Don't add a failure to `KNOWN`, or drop a page from the list, without a cause. When a known failure starts to pass, remove it from `KNOWN` and from the table above.

## What `--force-ipc` shows

It sends messages through IPC inside one process. The device ids matched there, so that bug was about separate memory. The tab results were otherwise those of a single process.

## Isolation

The mode gives sites separate processes, including frames and sandboxed frames, but does not yet protect one from another. [Sandbox and site isolation](site-isolation.md) measures this, and what `--sandbox` does. From reading the code, not from an attack:

* A content process names the origin or URL itself when it asks for cookies or `localStorage`. I found no check against the sites that the process holds.
* [Opaque-response blocking](opaque-response-blocking.md) keeps some responses of other sites from the process that asked, but only by what the response looks like. It has no list of what a process may read.
* After a redirect to another site, the first process still passes on the response. [Why](site-isolation.md#http-and-https).
* Processes that run shared or service workers do not install the logger that forwards messages to the constellation.

## macOS

The batch check ran on macOS at stage 1561, `quirksbodyscroll`. The 404 pages agreed in both modes. The `clipboard` case of the tab test fails there in both modes, and also at stage 1522. The script presses Ctrl to copy and paste, where macOS uses Command, which is the likely cause.

## Not tested

Windows, a real camera or microphone, a visible window, other media backends, and memory use. The large sample leaves out pages that failed before, so a failure that this mode fixes or changes would not show. WPT results for the pin cover only the 23 pages that differed or varied and the reference tests.
