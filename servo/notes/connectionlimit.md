# Connection limit, redirect timing and reader order

Notes for `cancelledconnections`, `connectionlimit`, `redirecttiming` and `readerorder`. They follow up six pages that lost a pass in the full run through `mapcontext`.

| Page | Cause |
|---|---|
| `encoding/single-byte-decoder-iframe.window.html`, `encoding/single-byte-decoder.any.html?XMLHttpRequest`, `encoding/unsupported-labels.window.html` | Servo opened a connection for nearly every request at once. The macOS listen backlog overflowed and connections were reset. |
| `resource-timing/fetch-cross-origin-redirect.https.html` | `redirectEnd` and `secureConnectionStart` were wrong. The earlier pass depended on timing. |
| `IndexedDB/idbtransaction-oncomplete.any.sharedworker.html` | Read-only batches on the same store could finish out of order. |
| `fetch/h1-parsing/h1-parsing.tentative.html?include=after-colon` | Not patched. Both assertions fail with and without these stages. The earlier pass was the exception. |

## Matched pair

The pair compares `visibleanchor` and `readerorder` on 5,006 pages on Linux x86_64. It covers `fetch`, `xhr`, `encoding`, `eventsource`, `IndexedDB`, resource and navigation timing, and 389 other pages that use slow or long-lived responses.

Page passes went from 3,314 to 3,311. Seven pages gained assertions and ten lost one, timed out or crashed. None of the ten losses comes from these stages:

* The two crashes, in `credentialless/iframe-coep-none.https.window.html?1-4` and `early-hints/preload-finished-before-final-response.h2.window.html`, did not recur in four repeats. The second page times out on both builds.
* Repeats of the other eight failed on both builds or passed on both. `same-document-refresh.html` failed 14 of 20 further repeats with these stages and 15 without. `navigation-unload-same-origin-fragment.html` failed 8 and 5. `multiple-content-disposition.tentative.any.html` failed 1 and 1, when Servo reused a connection the server was closing.

## Connections

The encoding failures do not appear on Linux by default. A firewall rule that resets connections beyond 128 reproduces them. Without these stages, the three pages failed 70 to 103 assertions in each of four runs. With them, three runs failed none. No macOS run has confirmed this yet.

At most six connections to the test server were open, down from 87. With the limit the three pages take 1.3 to 1.9 seconds here instead of 0.35 to 1.26. Chromium takes 1.24 to 1.88 on the same server.

A page that holds six HTTP/1.1 responses open to one origin now blocks further requests to it, as in other browsers. All 109 `eventsource`, 132 `websockets`, 96 `streams` and 18 `keepalive` pages in the pair, counted by path, kept the same results. The only new timeout, `unloading-documents/005.html`, also times out without these stages, in three of four repeats against one of four with them.

HTTP/2 requests share one connection. Fifty requests with a one-second delay finished in 1.05 seconds on both builds.

`html/canvas/element/manual/wide-gamut-canvas/canvas-display-p3-drawImage-ImageBitmap-Blob.html` timed out in one of three runs with a 16-entry listen backlog before, and in none of three after.

## Losses in the first version

An earlier version of these stages dropped an aborted POST before sending it and changed navigation timing. These pages lost assertions or timed out. All now match the build without these stages.

| Page | Cause |
|---|---|
| `sandbox-top-navigation-child-delivered.tentative.sub.window.html`, `sandbox-top-navigation-child-unsandboxed.tentative.sub.window.html`, `navigation-timing/nested-unload-timing.html` | Dropped POST |
| `navigation-timing/nav2-test-redirect-chain-xserver-final-original-origin.html`, `nav2-test-redirect-chain-xserver-partial-opt-in.html`, `nav2-test-redirect-xserver.html`, `redirect-tao.html`, `secure-connection-start-non-zero.https.html` | Navigation timing |

## IndexedDB readers

`idbtransaction-oncomplete` failed one of 18 page loads before and none of 24 after. That is too few to prove the fix, so a unit test checks the order directly. In the [reader check](../bench/indexeddb-readers.html), 128 reads over 16 transactions took a median of 6.09 ms before and 5.94 ms after in eight rounds.
