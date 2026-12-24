# The service worker entries together

41 pending entries, `inheritcontroller` to `partitionedcaches`, close most of the service worker gaps to Chrome and Firefox. Six groups were written and measured apart, on older stages. This note covers all of them on top of stage 1504, `svgcsstransform`, in the order that they apply:

| Entries | Note |
|---|---|
| `inheritcontroller` to `redirectedcontroller` | [Clients](service-worker-clients.md) |
| `workerredirectbase` to `cachedtiming` | [Navigations and timing](service-worker-navigations-and-timing.md) |
| `cssimagecredentials` to `svgtarget` | [Images and other subresources](service-worker-interception.md#images-and-other-subresources) |
| `workerexposure` to `xhruploadworker` | [Lifecycle](service-worker-lifecycle.md) |
| `storagekeymove` to `partitionedcaches` | [Storage partitioning](storage-partitioning.md) |

## Comparison

Release builds of `svgcsstransform` and `partitionedcaches` ran the same 13,651 pages on Linux x86_64 with six processes. The [saved pair](../pending/partitionedcaches/focused.json.gz) covers all 41 entries as one batch.

| | Before | After |
|---|---:|---:|
| Pages that pass | 10,694 | 10,767 |
| Assertions that pass | 104,531 | 104,668 |
| Timeouts | 207 | 196 |
| Of the 340 `/service-workers/` pages | 257 | 299 |
| Of the 215 there that Chrome and Firefox both pass | 200 | 213 |

The two left are `fetch-audio-tainting`, which needs `createScriptProcessor()`, and `fetch-request-redirect`, which needs a media backend that plays audio.

Every page that changed in this pair or an earlier one ran at least three more times on each build, with a new browser every time. 75 gains hold in every run: 41 under `/service-workers/`, 32 in `css/css-shapes`, one mask page and one `performance-timeline` page.

### Lost pages

Two losses come from these entries:

* **`frame-ancestors-from-serviceworker-cross-site.https.sub.html`** contradicts [the partitioning tests](storage-partitioning.md). Chrome and Firefox fail it too.
* **`connection-allowlist/tentative/service-worker-navigation.sub.https.window.html`** passed because `WindowClient.navigate()` always failed. It works now, and Servo has no Connection-Allowlist yet. Firefox and Safari fail the page too.

`serviceworker-connect-src` and `serviceworker-report-only` still pass, but with six and two fewer assertions. They test `XMLHttpRequest`, which service workers no longer have, as specified.

The other differences are not from these entries:

* `window-open-windowfeatures-values.html` crashed once because the test container ran out of memory. The page needs 3.9 GB on both builds, and gave the same 69 assertions in eight more runs of each.
* `background-size-042`, `iframe-src-204`, `execution-timing/077` and `window-open-popup` gave the same or better results than the old build in five repeats. `same-document-traversal-cross-document-traversal` passes one of five on both.
* `stale-script`, `stale-image` and `stale-css` passed 4, 8 and 8 of 15 runs before, and 5, 8 and 8 after.
* `xhr/send-redirect.htm` passed five of five before and three of five after. It also failed 12 of 30 runs [on older builds](service-worker-clients.md#comparison).

### Pages that depend on order

Some pages leave a service worker behind, which then controls later pages in the same browser. After `embed-and-object-are-not-intercepted`, `partitioned-claim` can time out. After `fetch-cors-exposed-header-names`, `static-router-subresource` and two others lose assertions. Both happen on the old build as well.

`ServiceWorkerGlobalScope/unregister.https.html` finds a registration that another page in its folder left behind. If the folder runs in alphabetical order, it fails 12 of 12 times with or without `workerendmessages`. Alone, it passes.

## Messages lost at the end of an event

`workerendmessages` follows `partitionedcaches` and fixes an older bug. `update-not-allowed.https.html` sometimes hung in its last assertion. The old service worker reported the end of its last event before the messages that it had posted left. If a newer worker was waiting, the old one was terminated first and its messages were lost.

| New browser for every run | `svgcsstransform` | `partitionedcaches` | `workerendmessages` |
|---|---:|---:|---:|
| `update-not-allowed` hangs | 10 of 200 | 19 of 200 | 0 of 400 |
| A page whose worker posts 1,000 messages and then ends its event loses some | 10 of 10 | 10 of 10 | 0 of 10 |

On 1,677 service worker, worker and messaging pages, the only difference is the `unregister` page above.

## What changed when they were combined

* **Storage keys.** The groups used the origin as the key of a service worker, and partitioning replaced it. Inherited controllers, worker clients, the shared worker manager and `Clear-Site-Data` now use the storage key too.
* **`blobworkerclaim`** kept the URL of the old document when a window went on to another one. Seven claim and activation pages failed until that was fixed.
* **`framedestination`** gives a navigation that a frame starts the destination `iframe`, so mixed content rules now apply to it. The check used the frame’s own origin, which stopped a secure frame in an insecure page from going to an `http:` URL. Other browsers go by the pages around the frame, and now Servo does too. An `https:` page can no longer send its own frame to `http:` through `location` either. `compat_frame_navigation_mixed_content_enabled` turns the first part off. With it off, `clear-site-data/resource.html` times out.
* **`cspworkerpath` and `partitionedworkers`** each had a unit test that no longer compiled or passed next to the others.
* **`partitionedsharedworkers`** did not compile without `partitionedworkers`. It now does. The last tree is the same.

## Other checks

* The unit tests of `servo-net` and `servo-net-traits`: 436 pass in `servo-net` before and 448 after. The same seven fail on both. Four need IPv6 and three start a runtime that a process can only have once.
* Every entry compiles in turn, and passes the rooting lint.
* Local pages check partitioned registrations, claims, `Clear-Site-Data` and shared workers (11 checks), and secure and insecure navigations of a frame by itself, by `location` and by a link (10 checks). All pass.

macOS, Windows and multiprocess mode were not run.
