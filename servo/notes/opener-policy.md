# Opener policy

These entries add `Cross-Origin-Opener-Policy` (COOP) to Servo. They need the embedder policy (COEP) stages that end with `cspevaldirective`, and `noopenergroup`.

## What it isolates

When a navigation needs a new browsing context group, the documents on the two sides lose their references to each other. `opener` is null and `closed` is true. Neither side can use `postMessage()`, focus or window names to reach the other. The constellation checks the groups, so a script thread that has not heard of the switch yet cannot get around it. Going back to a document from before the switch loads it again.

A sandboxed window shows a network error instead of a document with an opener policy.

The new group starts without the agent cluster keys of the old one. With `same-origin` and COEP, all its agent clusters are origin-keyed, as in the "logical" isolation mode of the standard.

## What it does not isolate

- Documents on the two sides can share a script thread and a process. This is not a defense against Spectre.
- `crossOriginIsolated` is always false for that reason, whatever the policies are. `same-origin` with COEP is stored as its own value, only to compare policies.
- Access to a window that a report-only policy would cut off is not reported.
- The URL of another origin is left out of a report.
- Reports for navigations go straight to the endpoint. A `ReportingObserver` does not see them.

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
| `coep-with-cross-origin`, `coep-with-same-origin`, `coep-with-same-site` | One assertion in each expects `crossOriginIsolated` to be true. That needs a process for each isolated group. |
| `header-parsing-failures?1-4` | The HTTP library rejects a response whose header has a vertical tab, form feed or carriage return. `responsebytes`, pending, accepts them. |
