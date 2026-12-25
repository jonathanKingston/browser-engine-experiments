# Opener policy

These entries add `Cross-Origin-Opener-Policy` (COOP) to Servo. They need the embedder policy (COEP) stages that end with `cspevaldirective`, and `noopenergroup`.

## What it isolates

When a navigation needs a new browsing context group, the documents on the two sides lose their references to each other. `opener` is null and `closed` is true. Neither side can use `postMessage()`, focus or window names to reach the other. The constellation checks the groups, so a script thread that has not heard of the switch yet cannot get around it. Going back to a document from before the switch loads it again.

A sandboxed window shows a network error instead of a document with an opener policy.

The new group starts without the agent cluster keys of the old one. With `same-origin` and COEP, all its agent clusters are origin-keyed, as in the "logical" isolation mode of the standard.

## What it does not isolate

- Without separate processes, documents on the two sides can share a script thread. This is not a defense against Spectre, and `crossOriginIsolated` is always false for that reason. With them, see below.
- Access to a window that a report-only policy would cut off is not reported.
- The URL of another origin is left out of a report.
- Reports for navigations go straight to the endpoint. A `ReportingObserver` does not see them.

## Cross-origin isolation

`crossoriginisolated` gives documents the cross-origin isolated capability, but only with one process per site (`--multiprocess`). In one process nothing changes: `crossOriginIsolated` is false and `SharedArrayBuffer` is undefined.

- A browsing context group with `same-origin` and COEP gets processes of its own. The policies arrive with the headers of the response, when another process has already started the navigation. The document then moves: a new event loop continues the navigation, and the old one passes on the rest of the response. Leaving such a group moves the document in the same way.
- The capability is part of the JavaScript realm, so the process knows it before it makes a global object.
- A frame needs `allow="cross-origin-isolated"` if it has another origin. Servo doesn't parse the `Permissions-Policy` header, so a page can't use that to turn the capability off.
- Dedicated and shared workers follow their owner and their own embedder policy.

`sharedmemoryclone` then lets `SharedArrayBuffer`, shared `WebAssembly.Memory` and `WebAssembly.Module` be posted within an agent cluster. The message holds a number, and the memory itself stays in a table of the process. A message that ends up in another process finds nothing there, and the receiver gets `messageerror`.

With `--multiprocess`, 246 of 352 pages about these policies and shared memory pass with the batch and 210 without it. None is lost. Three subtests in `cross-origin-isolated-permission-iframe` and `cross-origin-isolated-permission-worker` fail now, because they turn the capability off with `Permissions-Policy: cross-origin-isolated=()`. This run isn't in the focused comparison, which uses one process.

## Where the standard and WPT disagree

The patches were checked on 23 December 2026 against the [HTML standard](https://html.spec.whatwg.org/multipage/browsers.html#cross-origin-opener-policies), as updated on 21 December 2026. They follow WPT where the two disagree. [The list of differences](specification-differences.md) has each one with its preference.

WPT does not agree with itself about a response that has an opener policy and sandboxes itself with Content Security Policy. The standard makes it a network error. `coop-csp-sandbox.https.html` has that rule in its title, and `coop-navigate-same-origin-csp-sandbox.html` needs the response to load. The first page also passes when it loads, so both pass here. With `compat_opener_policy_enabled` off, only the first one does.

## On stage 1756

The entries were measured on older stages, and refitted on stage 1756, `topanchormode`. Their behavior is the same. The switches moved to `components/config/compat`, and the first `about:blank` document sends the new form of the `ActivateDocument` message.

All nine were then compared with stage 1756 itself on 2,235 pages: the 2,143 of the saved comparisons, and others for reports and `Connection-Allowlist`. Passing pages go from 1,496 to 1,604. No page or test is lost. The two pages that the entries add to `tests/wpt/mozilla`, `opener-policy-agent-cluster.https.html` and `opener-policy-location.https.html`, pass in one process and with `--multiprocess`, and fail without the entries.

`openerpolicyreports` and `openerpolicyreportonly` should land together with `openerpolicyreportallowlist`. Without it, a report can go to an endpoint that the page's [`Connection-Allowlist`](connection-allowlist.md#openerpolicyreportallowlist) blocks.

## Pages that still fail

These are the pages in `html/cross-origin-opener-policy` that Chrome and Safari pass.

| Page | Cause |
|---|---|
| `coep-with-cross-origin`, `coep-with-same-origin`, `coep-with-same-site` | One assertion in each expects `crossOriginIsolated` to be true. They pass with `--multiprocess` and `crossoriginisolated`. |
| `header-parsing-failures?1-4` | The HTTP library rejects a response whose header has a vertical tab, form feed or carriage return. `responsebytes`, pending, accepts them. |
