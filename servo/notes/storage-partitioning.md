# Storage partitioned by top-level site

`storagekeymove` to `partitionedcaches` give a cross-site frame its own service workers, shared workers and caches for each top-level site. The [other stores](#the-other-stores) followed later.

Five pages start to pass: `cache-storage/cross-partition.https.tentative.html`, and `partitioned`, `partitioned-claim`, `partitioned-getRegistrations` and `partitioned-matchAll` under `service-workers/service-worker/`. A local page with 14 checks of redirects, inherited and sandboxed documents and workers goes from 5 passes to 14.

One page stops passing, every time: `frame-ancestors-from-serviceworker-cross-site.https.sub.html`. Its last check expects a page of `a.com` inside `b.com` inside `a.com` to use the service worker of `a.com`. `partitioned.tentative.https.html` expects the opposite, and Chrome and Firefox behave that way and fail this page too. Safari passes it, but not `partitioned.tentative`.

## Measurements

Release builds of `weblocksnames`, `partitionedworkers` and `partitionedcaches` ran on the same Linux x86_64 machine:

| Pages | Runs per build | Order |
|---|---:|---|
| 369: all of `/service-workers/` and every page that had changed | 2 | One process, fixed order |
| The 340 `/service-workers/` pages | 1 | One process, fixed order |
| 45 that had changed | 3 | A new browser for each page |
| 3,240 that use workers, storage or frames | 1 | Several processes |

The five gains and the one loss are the same in every run that has those pages. `partitioned-claim` also passed 20 more times in a new browser on the last build.

The saved comparisons, for [workers](https://github.com/jonathanKingston/browser-engine-experiments/blob/66f7527dcb652cc401427f7cdf37464bd996e4c2/servo/pending/partitionedworkers/focused.json.gz) and [caches](https://github.com/jonathanKingston/browser-engine-experiments/blob/66f7527dcb652cc401427f7cdf37464bd996e4c2/servo/pending/partitionedcaches/focused.json.gz), are the second run of the 369 pages. The reports named the builds `base0`, `fin-partitionedworkers` and `fin-partitionedcaches`. They were renamed to the stages with the same source trees before saving.

The other differences also occur without these patches:

* Checks in `clear-site-data/clear-cache.https.html` and `performance-timeline.https.html` vary from run to run on every build. `localstorage-about-blank-3P-iframe-opens-3P-window.partitioned.html` fails or times out on every build.
* `fetch-event-within-sw`, `static-router-multiple-caches` and `static-router-subresource` fail on all three builds when they run after `fetch-cors-exposed-header-names`, which leaves its worker behind.
* `partitioned-claim` times out after `embed-and-object-are-not-intercepted`. That page times out on every build before it removes its worker for `resources/`, and the worker then controls the frame of the next test.

In Servo's own tests, all of `servo-net-traits` and `servo-storage` pass, and 435 of 442 in `servo-net`. Three of the other seven pass when run one at a time, as they start a runtime that a process can only have once. Four need IPv6, which the test machine lacks. The same seven fail without the patches. Lint passes on all six patches together.

## The storage key

A storage key is an origin and, for some documents, the top-level site. The site is there if the document or any of its ancestors is not same-site with the top-level document, as in Chrome. So a page of `a.com` inside `b.com` inside `a.com` does not share storage with `a.com` itself. An auxiliary window is its own top level.

The constellation records the ancestors of a pipeline when it creates it. Whether the document itself is same-site with them depends on its origin, so that is decided when the key is needed, after redirects. A document with an opaque origin has no key. A frame whose top-level document has an opaque origin gets a key that nothing else shares.

* **Dedicated workers** use the key of their document, and so do workers nested in them.
* **Shared workers** use the key of the document that started them. Each key has its own manager, so frames under different sites never connect to the same worker. The locks, channels and databases of such a worker belong to that key too.
* **Service workers** use the key they were registered with.

Data on disk stays where it is. A key without a site has the same name in the registry as before, and service worker registrations and cache contents are only kept in memory.

`compat_storage_partitioning_enabled` turns the partitioning off. Cache Storage requests go through the constellation either way.

## Who decides the key

Script used to send Cache Storage requests to the storage thread with an origin of its choice. The constellation now gives each content process a channel of its own, checks that the pipeline in a request belongs to that process, and works out the key itself. Shared and service workers can outlive their document, so their channel is bound to their key when they start. A request for another origin is refused.

Two things are weaker than that:

* **Navigations and worker scripts.** Script starts these fetches, and tells net which ancestors the new document or worker has. The constellation's own record would not help, because net can't tell which process sent a request. A compromised content process could name any origin and any ancestors, and read what that site's service worker answers to a navigation or a worker script. It could already do so for any origin. Now it can also choose the partition. It can't reach the caches or clients that way.
* **The registry.** Content processes still ask it for storage by key, because IndexedDB does. It holds the names of caches, not their contents. A compromised process could create or delete such names for another key.

A `Cache` object keeps a channel to its own cache. It only comes from opening that cache, and has no name or number that script could guess.

The constellation can't tell that a response made its document's origin opaque through CSP `sandbox`. Script refuses storage to such a document before asking.

## The other stores

These pending entries partition the rest. The pages in the table start to pass, and Chrome and Firefox pass them too.

| Store | Entry | How it gets the key | Pages |
|---|---|---|---|
| `localStorage` and `sessionStorage` | `partitionedwebstorage` | Script names it. Storage events go by key as well | `localstorage-basic-partitioned`, `sessionStorage-basic-partitioned`, `localstorage-about-blank-3P-iframe-opens-3P-window.partitioned` |
| `BroadcastChannel` | `partitionedbroadcast` | The constellation works it out. Documents in one event loop reach each other without it, and compare their keys | `webmessaging/broadcastchannel/cross-partition.https.tentative.html` |
| IndexedDB | `partitionedindexeddb` | Script names it | `IndexedDB/idb-partitioned-basic.sub.html` |
| `navigator.storage`, with the private file system | `partitionedindexeddb` | The constellation works it out | None |
| Web Locks | `partitionedlocks` | A connection names the pipeline of its client, and the constellation works out the key | `web-locks/partitioned-web-locks.tentative.https.html` |
| `blob:` URLs | `partitionedblobs` | The entry of a URL keeps the key of the document that made it | The four `FileAPI/BlobURL/cross-partition` pages |

**Data that is already saved stays with the first party.** A third-party frame that saved something in an older version starts empty.

**Script still talks to IndexedDB and web storage directly**, as it did with an origin. A compromised content process could name any key, as it could name any origin before.

**`blob:` URLs of another partition** can't be fetched, shown in a frame or revoked. A top-level page can still open one, but without an opener, as [File API](https://w3c.github.io/FileAPI/#check-for-same-partition-blob-url-usage) and [HTML](https://html.spec.whatwg.org/multipage/#get-noopener-for-window-open) say. That rule about the opener goes by site, so the preference does not turn it off.

## Storage Access API

[`storageaccess`](storage-access.md) treats every pair of sites as allowed, since Servo withholds nothing. `hasStorageAccess()` is about unpartitioned cookies, which these patches leave alone, so its answer stays right. It does not give a frame the first party's caches or service workers, and neither does `requestStorageAccess()` without arguments. Chrome's `requestStorageAccess({caches: true})` returns a handle with the unpartitioned storage. With these patches the constellation could hand out a cache channel bound to the key without a site, once it has checked the permission itself.

## Not done

* **Partitioned cookies.** Chrome, Firefox and Safari pass `cookies/partitioned-cookies/partitioned-cookies.tentative.https.html`. Only Chrome passes the service worker page, `partitioned-cookies.tentative.https.html`. [#439](https://github.com/jonathanKingston/browser-engine-experiments/pull/439) works on them. Servo's cookie jar ignores `Partitioned`. It would need a partition for each cookie, the top-level site in every request, `document.cookie` and `CookieStore` call, and credentialless frames, which the page also uses.
* **Storage Buckets** (`cache-storage-buckets`, four pages, Chrome only). It is a new API: a manager with `open()`, `keys()` and `delete()`, and a bucket object with its own `caches`, `indexedDB`, `getDirectory()`, estimates and expiry. The registry allows one bucket for each origin, so its database also needs a migration. The four pages only use `caches`, which could come first.
* **Credentialless frames** (`html/anonymous-iframe`, Chrome only) need a key that lasts as long as their page.
