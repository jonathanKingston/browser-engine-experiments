# Storage access and permission changes

`permissionchange` and `storageaccess` came from a list of WPT pages that time out. Neither entry is measured yet.

## What Servo does with third-party cookies

Servo sends and exposes the same cookies in every frame. `components/net/cookie.rs` has TODOs for `SameSite` and partitioning, and storage is keyed by origin alone. Nothing is withheld from a third-party frame.

The [Storage Access specification](https://privacycg.github.io/storage-access/) covers this case. When the browser's settings allow unpartitioned cookies for a pair of sites, `hasStorageAccess()` returns true and `requestStorageAccess()` resolves. Neither consults the permission or user activation. `storageaccess` treats every pair of sites as allowed. It still rejects documents that are not fully active, insecure contexts, opaque origins and sandboxed frames without `allow-storage-access-by-user-activation`. Permissions Policy is missing from Servo, so that check is a TODO. The preference `dom_storage_access_enabled` is off by default and on in the experimental configuration.

## Permission names in WebDriver

The driver accepts the names in Servo's `PermissionName` enum and answers any other with `invalid argument`. `storage-access`, `local-network`, `loopback-network` and `background-fetch` are not in it. Accepting `storage-access` now would store a state that nothing reads, so it stays rejected. Most pages under `/storage-access-api/` set that permission from a frame that never reports the error, so they still time out.

Making the permission mean something requires blocking or partitioning third-party cookies. That is a decision about Servo's defaults and is left open.

## Local Network Access

The pages under `/fetch/local-network-access/` need a separate feature: classifying the address of each connection, comparing it with the address space of the requesting document, and asking for permission before the request goes out. Servo has none of it. These entries do not change those pages.
