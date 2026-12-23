# Storage access and permission changes

`permissionchange` and `storageaccess` came from a list of WPT pages that time out. Both were compared on the same 873 pages on Linux: storage access, permissions, local network access, geolocation, notifications, cookies, storage, clipboard, wake lock, fullscreen, sandboxing, iframes, permissions policy and dedicated workers. The runner's HTTP/3 server was off because the container had no IPv6, so the `webtransport` result means nothing. The builds started from `opaqueorigins`. The patches were later refreshed to apply after `compositionevent`, where they pass a type check and the rooting lint but have not been built or compared.

A second run of 90 pages gave the same gains. It covered every page that changed and all of `/permissions/`, `/geolocation/` and `/notifications/`.

| Entry | Passed before | Passed after | Pages lost | Assertions lost |
|---|---:|---:|---:|---:|
| `permissionchange` | 442 | 447 | 0 | 0 |
| `storageaccess` | 447 | 454 | 0 | 0 |

## Permission changes

Servo stored a new permission state but never told the `PermissionStatus` objects. Six pages under `/permissions/` timed out waiting for `change`. Five now pass. The sixth, `non-fully-active.https.html`, finishes with one of its two assertions passing.

A state set through WebDriver reaches same-origin documents in the same script thread and their dedicated workers. It does not reach shared workers, service workers or other script threads. A new document still starts from the default state, because Servo has no permission store.

## What Servo does with third-party cookies

Servo sends and exposes the same cookies in every frame. `components/net/cookie.rs` has TODOs for `SameSite` and partitioning, and storage is keyed by origin alone. Nothing is withheld from a third-party frame. The pending [storage partitioning](storage-partitioning.md#storage-access-api) changes that for service workers and Cache Storage, but not for cookies.

The [Storage Access specification](https://privacycg.github.io/storage-access/) covers this case. When the browser's settings allow unpartitioned cookies for a pair of sites, `hasStorageAccess()` returns true and `requestStorageAccess()` resolves. Neither consults the permission or user activation. `storageaccess` treats every pair of sites as allowed. It still rejects documents that are not fully active, insecure contexts, opaque origins and sandboxed frames without `allow-storage-access-by-user-activation`. Permissions Policy is missing from Servo, so that check is a TODO. The preference `dom_storage_access_enabled` is off by default and on in the experimental configuration.

## Permission names in WebDriver

The driver accepts the names in Servo's `PermissionName` enum and answers any other with `invalid argument`. `storage-access`, `local-network`, `loopback-network` and `background-fetch` are not in it. Accepting `storage-access` now would store a state that nothing reads, so it stays rejected. All 23 pages under `/storage-access-api/` that still time out set that permission, most of them from a frame that never reports the error. The driver itself answers at once.

Making the permission mean something requires blocking or partitioning third-party cookies. That is a decision about Servo's defaults and is left open.

## A promise that may never settle

`srcdoc-lifecycle-crash-crbug-1472607.https.html` used to fail and now usually times out: eight of ten runs did, and the promise settled in the other two. It used to stop because the method was missing. Now it waits for a promise requested on the initial `about:blank` document, and the `srcdoc` navigation can drop the queued task. The build without these entries does the same to `navigator.storage.persisted()` in a new `srcdoc` frame, so the cause is older than this API.

## Local Network Access

The pages under `/fetch/local-network-access/` need a separate feature: classifying the address of each connection, comparing it with the address space of the requesting document, and asking for permission before the request goes out. Servo has none of it. These entries do not change those pages. Eight of them still time out, and all of those need permission names that Servo does not have.
