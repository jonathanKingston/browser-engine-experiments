# Resource Timing entries that Servo dropped

This started from pages in `/resource-timing/` and `/server-timing/` that time out. The stages are `resourceobserver`, `eventsourcetiming`, `servertiming`, `replacedentry`, `responsestatus`, `timingcontenttype` and `timingschemes`. All runs are Linux x86_64 release builds with WPT's WebTransport server off, because the container has no IPv6.

## Per stage

Each stage was built and run on the 186 pages in the two directories. No stage lost a page or an assertion.

| Stage | Page passes gained | Assertions gained | Cause |
|---|---:|---:|---|
| `resourceobserver` | 2 | 2 | `queue_entry()` returned before it notified observers when an entry did not fit the buffer. The return is in the pin, not from an earlier stage. |
| `eventsourcetiming` | 1 | 2 | Entries with the `Other` initiator are dropped, and event sources used it. |
| `servertiming` | 7 | 492 | `serverTiming` did not exist. Two pages wait for it before they finish. |
| `replacedentry` | 2 | 18 | See below. |
| `responsestatus` | 4 | 338 | `responseStatus` did not exist. |
| `timingcontenttype` | 0 | 107 | `contentType` did not exist. |
| `timingschemes` | 2 | 4 | `data:` URLs created entries. |

Passes in the two directories go from 65 to 83 of 186.

`resourcetimingbufferfull` can fire more than once for one full buffer. That matches the specification: the event fires again for the next entry that does not fit once the last one was handled, so it stays as it is.

## Replacing an entry after pushState()

The nested context pages call `pushState()` and then navigate before the load event, which makes the navigation a replacement. Servo replaced every history entry of the old document, not only the current one. Going back then changed the URL and kept the new document, so no message arrived. Now the older and newer entries keep the old document and reload it when traversed to. A reload still updates all of them.

`history.state` is `null` after such a traversal. Servo does not restore the state of any entry whose document it discarded.

## Comparison

The [saved pair](../results/focused/timingschemes.json.gz) covers 1,567 pages: the two directories, `/performance-timeline/`, `/navigation-timing/`, `/user-timing/`, `/eventsource/`, `/content-security-policy/reporting/`, `/html/browsers/history/`, `/html/browsers/browsing-the-web/` and `/navigation-api/`. It gains 18 page passes and loses three. Five more runs of the three on the base, `servertiming` and `replacedentry` failed on every build:

| Page | Base | `servertiming` | `replacedentry` |
|---|---:|---:|---:|
| `same-document-traversal-cross-document-traversal.html` | 4 of 5 | 5 of 5 | 4 of 5 |
| `the-history-interface/001.html` | 1 of 5 | 1 of 5 | 2 of 5 |
| `measure_associated_with_navigation_timing.html` | 3 of 5 | 3 of 5 | 4 of 5 |

`droppedentriescount.any.html` stops timing out and fails instead. Its observers now run, but `droppedEntriesCount` is missing.

## Pages that still time out

* `nested-context-navigations-embed.html` and `resource_subframe_self_navigation.html` need `<embed>` and `<frame>` to load documents. [#311](https://github.com/jonathankingston/browser-engine-experiments/pull/311) has the `embeddocument` and `framenavigable` stages for that.
* `content-encoding.https.html` needs `contentEncoding` and compression dictionaries.
* `entries-for-network-errors.sub.https.html` expects an entry for fetches that fail. Servo drops the entry for every permanent failure.
* `tentative/initiator-url/dedicated-worker-script.html` needs entries for worker scripts, and `initiatorUrl`.

## Causes left in the other failures

* A redirected navigation starts new timing information. A failed timing check and the redirect times from earlier hops are lost, so `domainLookupStart` is exposed and `redirectStart` is 0. The document's own entry needs different values from its container's, so this is not a one-line fix. It affects `SO-XO-SO-redirect-chain-tao`, `cross-origin-redirects`, `redirects` and `same-origin-from-cross-origin-redirect`.
* `nextHopProtocol` is always empty.
* A reused connection reports its own connection times instead of `fetchStart`.
* Resources that a cross-origin stylesheet fetches create entries.
* `initiatorUrl`, `renderBlockingStatus`, `deliveryType` and the interim response times are missing.
* A frame that gets a 204 or 205 never commits, so its entry has no status or type.
* `iframe-failed-commit` reports connection times for frames that never commit. The cause was not investigated.
