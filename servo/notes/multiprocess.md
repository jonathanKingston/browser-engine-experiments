# Multiprocess mode

`servoshell --multiprocess` runs pages in content processes, one per registered domain within a browsing context group. It is off by default. These checks compare it with a single process at stage 1289 (`capturedeviceids`) and on the unpatched pin, on Ubuntu x86_64 with four cores.

The modes agree almost everywhere. The one difference traced to this series is media device ids, and the pending entry `sharedids` fixes it.

## WPT

4,047 pages, weighted to areas that cross processes, ran twice in each mode. Pages that already timed out or passed nothing were left out. Up to 37 content processes ran at once.

| Runs | Time each |
| --- | --- |
| Single process | 551 and 567 seconds |
| Multiprocess | 606 and 621 seconds |

Of 87,201 results, 17 on four pages differ between the modes in every run. Another 55 on 19 pages vary between runs of one mode.

| Pages | With `--multiprocess` | Cause |
| --- | --- | --- |
| `cookiestore/cookieStore_delete_arguments.https.any.html`, the same in a service worker, and `cookieStore_set_limit.https.any.serviceworker.html` | `PASS` to `TIMEOUT` | Upstream. A cookie crosses processes as text, and `hyper_serde` rejects one without a name when it parses it. The network thread logs a deserialization error, drops the message and never replies. The first page fails the same way on the pin. The pin does not have service workers on in WPT, so the other two were not compared. |
| `dom/nodes/moveBefore/moveBefore-range-iframe-crash.html` | `TIMEOUT` to `PASS` | Not traced. It depends on the pages before it: alone it passes in both modes, on both builds. |

Eight reference tests timed out once each in the multiprocess runs, and none in the single-process runs. The pin does this too. Its 343 reference tests from the sample had two extra timeouts in one multiprocess run and one in another, on different pages. The cause is not known, so repeat a lone reference test timeout before blaming a patch.

The remaining pages that vary are service worker, redirect, popup and performance timing tests. Most vary in both modes.

The memory profiler panics about five times in each multiprocess run, with `UnregisterReporter: 'system-content-…' name is unknown`. The constellation unregisters each process that ends, whether or not the process had registered. The pin panics too. `servo_wpt.py` prints these, because only a panic in a page's script thread ends the browser in this mode.

## Tabs

[webdriver-tabs.py](../bench/webdriver-tabs.py) drives several tabs and frames over WebDriver, and ends content processes to see what survives. It takes under a minute:

```sh
python3 servo/bench/webdriver-tabs.py path/to/servo/target/release/servoshell
```

Storage, broadcast channels, shared and service workers, locks, cookies, the clipboard, messages up to 70 MiB, history, input in frames and data channels gave the same results in both modes.

| Case | With `--multiprocess` | Source |
| --- | --- | --- |
| `device-ids` | Tabs of one origin saw different ids for one device, and new ones after closing | `capturedeviceids` kept them in a static, so each process had its own. With `sharedids`, nine of nine runs agree |
| `database-of-ended-process` | An upgrade stays blocked by a connection whose process was killed | Upstream |
| `frame-whose-process-ends` | Loading the same site in a frame again hangs | Upstream. Nothing tells the constellation that the event loop is gone, so it probably reuses it; this was not confirmed |

The script lists these failures in `KNOWN`, each with its reason, except `device-ids`. It prints them but only exits with an error for anything else that fails, or for a known failure that passes.

Two checks fail in both modes and on the pin, so they are not about processes. A blob URL still loads after the tab that made it closes, and `popup.close()` leaves a popup on another site open. A third, `open("", name)`, did not find a named frame on another site at stage 1504. At stage 1724, `topanchormode`, it does.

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
* Responses from other sites reach the process that asked, because there is no opaque-response blocking. [#425](https://github.com/jonathanKingston/browser-engine-experiments/pull/425) proposes it. That has not been run in this mode.
* Processes are grouped by domain without the scheme, so `http` and `https` pages of a domain share one.
* Processes that run shared or service workers do not install the logger that forwards messages to the constellation.

## macOS

The batch check ran on macOS at stage 1561, `quirksbodyscroll`. The 404 pages agreed in both modes. The `clipboard` case of the tab test fails there in both modes, and also at stage 1522. The script presses Ctrl to copy and paste, where macOS uses Command, which is the likely cause.

## Not tested

Windows, a real camera or microphone, a visible window, other media backends, and memory use. The large sample leaves out pages that failed before, so a failure that this mode fixes or changes would not show. WPT results for the pin cover only the 23 pages that differed or varied and the reference tests.
