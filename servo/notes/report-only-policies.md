# Reporting a report-only policy once

`reportonlyonce` and `reporttoonce` stop Servo from sending two reports for one violation. They fix different causes.

## The response check

Fetch checks a request against report-only policies before sending it, and every policy again when the response arrives. Content Security Policy reports a violation in both steps, so its own text asks for two reports. [Issue 781](https://github.com/w3c/webappsec-csp/issues/781) points this out, and is open. The [response check](https://w3c.github.io/webappsec-csp/#should-block-response) has a note that says what it is for: a service worker can answer with a file that the policy does not allow.

With `reportonlyonce`, a report-only policy does not report a response from the URL that the request check has already covered. A response from another URL is still reported, and an enforced policy still blocks it. Nothing is compared with earlier reports, so two fetches of the same URL are two violations. `compat_report_only_once_enabled` turns this off.

The response check also used the request as it was before any redirect. Two things went wrong:

* A redirect to a URL that violates the policy was reported twice, once for each check.
* Paths in a policy do not count after a redirect, but the response check applied them. An enforced `img-src https://a.test/images/` blocked a redirect from there to `https://a.test/other.png`, which other browsers and the specification allow. A report-only policy reported it.

The check now uses the redirected request. This follows the specification, so the preference does not affect it.

## What is reported

A server with two origins, A (allowed) and B (not allowed), was used to compare Servo with Chromium. Each count is the number of `securitypolicyviolation` events for one report-only policy. Images, scripts, styles, `fetch()` and `XMLHttpRequest` gave the same counts in Servo.

| Request | Before | After | Chromium |
|---|---:|---:|---:|
| B | 2 | 1 | 1 |
| A redirects to B | 2 | 1 | 1 |
| B redirects to A | 1 | 1 | 1 |
| B redirects to B | 3 | 2 | 2 |
| B, with two report-only policies | 4 | 2 | 2 |
| B, with an enforced policy that allows it | 2 | 1 | 1 |
| B, with an enforced policy that blocks it | 2 | 2 | 2 |
| A, answered by a service worker with a file from B | 1 | 1 | 1 |
| B, answered by a service worker with another file from B | 2 | 2 | 2 |
| B, answered by a service worker with the same file | 2 | 1 | 2 |
| B, answered by a service worker with a new `Response` | 2 | 1 | 2 |

Module scripts, preloads, workers and WebSockets also go from 2 to 1.

Differences from Chromium that remain:

* In the last two rows, Chromium reports the URL again though the worker did not choose another one. That is the same double report, so Servo does not copy it.
* `fetch()` fires one event more in Chromium for a request that starts at B, but sends no extra report. `XMLHttpRequest` does not.
* Chromium does not send a report that is identical to an earlier one, which no specification asks for. `report-multiple-violations-02.html` needs it.
* A worker script that is redirected is reported for each request in Servo, and only once in Chromium.
* If a page loads an image twice, Servo takes the second from its list of available images without a fetch, and reports nothing for it. Chromium reports both.

## The list of reports

A violation of a policy with `report-to` goes to the page's reporting observers and to an endpoint. Servo keeps one list for both, and added the violation to it twice. The endpoint got it twice, and so did an observer that asks for buffered reports. This happened for enforced policies too. `reporttoonce` adds it once.

## Measurements

The saved pair covers 1,104 pages on Linux: all of `/content-security-policy/` and `/reporting/`, and the service worker pages about fetches and redirects. Six pages are gained:

* `img-src/revalidated_image_reports_once.html`
* `reporting/report-multiple-violations-01.html`
* `inside-worker/dedicatedworker-report-only.html`, `serviceworker-report-only.https.sub.html` and `sharedworker-report-only.sub.html`
* `/reporting/cross-origin-reports-isolated.https.sub.html`, from `reporttoonce`
