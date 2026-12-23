# Opener policy

These entries add `Cross-Origin-Opener-Policy` (COOP) to Servo. They follow the embedder policy (COEP) entries that end with `cspevaldirective`, and need them.

## What it isolates

When a navigation needs a new browsing context group, the documents on the two sides lose their references to each other. `opener` is null and `closed` is true. Neither side can use `postMessage()`, focus or window names to reach the other. The constellation checks the groups, so a script thread that has not heard of the switch yet cannot get around it. Going back to a document from before the switch loads it again.

A sandboxed window shows a network error instead of a document with an opener policy.

## What it does not isolate

- Documents on the two sides can share a script thread and a process. This is not a defense against Spectre.
- `crossOriginIsolated` is always false for that reason, whatever the policies are. `same-origin` with COEP is stored as its own value, only to compare policies.
- A `blob:` document does not inherit COEP. The policy container of its creator is not kept.
- Access to a window that a report-only policy would cut off is not reported.
- Reports for navigations go straight to the endpoint. A `ReportingObserver` does not see them.

The HTML standard could not be reached while writing these patches. The steps in the comments come from memory, from Servo's existing comments and from the tests. Compare them with the standard before sending any of this upstream.

## Pages that still fail

These are the pages in `html/cross-origin-opener-policy` that Chrome and Safari pass.

| Page | Cause |
|---|---|
| `coep-with-cross-origin`, `coep-with-same-origin`, `coep-with-same-site` | One assertion in each expects `crossOriginIsolated` to be true. That needs a process for each isolated group. |
| `coep-blob-popup` | A `blob:` document has to keep the policy container of its creator. That affects CSP too, so it is a separate change. |
| `header-parsing-failures?1-4` | The HTTP library rejects a response whose header has a vertical tab, form feed or carriage return. |
| `popup-coop-by-sw?1-4`, `popup-coop-by-sw?5-last` | The test calls `clients.claim()`, which `clientsclaim` adds. |
