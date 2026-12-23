# Navigations that redirect for ever

Three recordings in the [site sample](../results/sites.json) hold only an answer that redirects to its own address: `aternos.org`, `www.merriam-webster.com` and `quizlet.com`. Chrome ends with `net::ERR_TOO_MANY_REDIRECTS` and Firefox with `redirectLoop`. Servo was still loading when the 30 seconds ran out, on the series and on the upstream nightly.

`redirectlimit` ends such a navigation with Servo's error page. `redirectcount` corrects the count behind the limit, which was one too high.

## Without a proxy

[redirect-loop.py](../bench/redirect-loop.py) serves loops and chains from a local HTTP server, and loads each in a new browser the way `scripts/servo_sites.py` does. `--browser chrome` or `--browser firefox` runs another browser. Each cell is how the load ended and how many requests the server received.

| Case | Nightly `3ed1c03e9` | `opfssync` | `redirectlimit` | `redirectcount` | Chrome 159 | Firefox 161 |
|---|---|---|---|---|---|---|
| An address that redirects to itself | timeout, 20 | timeout, 20 | error, 20 | error, 21 | error, 20 | error, 21 |
| Two addresses that redirect to each other | timeout, 20 | timeout, 20 | error, 20 | error, 21 | error, 20 | error, 21 |
| The same between two origins | timeout, 20 | timeout, 20 | error, 20 | error, 21 | error, 20 | error, 21 |
| 19 redirects, then a page | load, 20 | load, 20 | load, 20 | load, 20 | load, 20 | load, 20 |
| 20 redirects, then a page | timeout, 20 | timeout, 20 | error, 20 | load, 21 | error, 20 | load, 21 |
| 21 redirects, then a page | timeout, 20 | timeout, 20 | error, 20 | error, 21 | error, 20 | error, 21 |
| A page | load, 1 | load, 1 | load, 1 | load, 1 | load, 1 | load, 1 |

Servo's error is "Too many redirects", on the page titled "Error loading page". It arrives within a second. The builds are Linux x86_64 release builds, and the nightly is the one of 22 December 2026.

The hang did more than keep one page loading. The same server, driven step by step through WebDriver:

| Step | `opfssync` | `redirectlimit` and `redirectcount` |
|---|---|---|
| A frame whose address redirects to itself | `load` never fires | `load` fires |
| `location.href` set to a loop | Every later command fails with "Load timed out", also a navigation to a good page | The error page, and the next navigation loads |
| A form posted to a loop that answers 307 | The next command fails with "Load timed out" | The error page |
| Loops that answer 301, 303, 307 and 308 | Timeout | The error page |
| A `Location` that is empty or only a fragment, which names the same page | Timeout | The error page |

`--multiprocess` gives the same results on both new builds. A `Location` that is missing, invalid or `mailto:` does the same on all three builds, and so does one that is relative or 60,000 characters long on `opfssync` and `redirectcount`.

## Why nothing ended the load

A navigation fetches with the redirect mode "manual". Net hands each redirect to script, which adds the address to the navigation's list and sends `FetchRedirect` to follow it. `CoreResourceManager::fetch` then calls `http_redirect_fetch`. That function either returns a network error, or appends the new address to the request's list and runs main fetch, which hands the next response to the navigation. The caller dropped the returned response. After an early return nobody told the navigation anything, and it waited for a response that could not come.

The count is not lost between hops. `RequestBuilder::build` takes it from the list that script sends with every hop. In gdb, with `opfssync` loading the address that redirects to itself, 20 responses reached the navigation and `http_redirect_fetch` ran 20 times. It reached `set_requests_referrer_policy_on_redirect`, the step after the list grows, 19 times. The last call returned `TooManyRedirects`, and no `process_response` followed.

`redirectlimit` hands the response over when the list did not grow. That covers every early return, not only the limit. Script follows a redirect only to a valid HTTP(S) address and the CORS checks don't apply to a navigation, so the limit is the only one that the checks here reached. `redirectuserinfo` earlier removed another, for an address with credentials.

Neither patch departs from a specification. In Fetch, HTTP-redirect fetch returns a network error when the redirect count is 20. HTML reaches it through "process the next manual redirect" and says that this "will result in calling the processResponse we supplied above", then waits for a response. Fetch's steps for a manual redirect only run HTTP-redirect fetch and don't say where its result goes. The patch gives the navigation the response that HTML waits for.

## The first redirect counted twice

`InProgressLoad` began its list with the first address, and `handle_navigation_redirect` added that address again when it redirected. After one redirect from A to B the request's list was A, A, B, so its redirect count was 2. That showed in two ways:

* `redirectCount` in navigation timing was one too high after same-origin redirects. A frame that loads through 1, 2, 5 or 19 redirects reported 2, 3, 6 and 20, and reports 1, 2, 5 and 19 with `redirectcount`.
* The navigation ended at the 20th redirect. Fetch follows 20 and ends at the 21st, and `fetch()` in Servo already did: it makes 21 requests to the looping address before it rejects.

`redirectcount` starts the list empty. The first request adds its own address, as any request without a list does, and each address then joins once, when it redirects.

Chrome 159 also ends a navigation at the 20th redirect, so `opfssync` agreed with Chrome here and `redirectcount` agrees with Fetch and Firefox 161. The two are separate entries and `redirectlimit` does not need `redirectcount`.

## Results

Both comparisons run the same 801 pages: every WPT page with "redirect" in its address, and all of `fetch/api/redirect`, `html/browsers/browsing-the-web/navigating-across-documents`, `navigation-timing`, the WebDriver `navigate` commands, the service worker `navigation-` pages and the generated referrer policy pages for frames and top-level pages with an HTTP policy.

| Pair | Pages that pass | Assertions that pass | Changes |
|---|---|---|---|
| [`opfssync` to `redirectlimit`](../pending/redirectlimit/focused.json.gz) | 569 to 569 | 4,328 to 4,328 | None. None of these pages navigates past the limit |
| [`redirectlimit` to `redirectcount`](../pending/redirectcount/focused.json.gz) | 569 to 569 | 4,328 to 4,330 | `test-timing-server-redirect.html` and `unload-event-same-origin-check.html` each gain a `redirectCount` check |

`nav2-test-redirect-server.html` no longer fails on `redirectCount`. It now fails its next check, that `redirectStart` is not before `startTime`.

Three pages are left out because they change between runs of one build: `fetch/api/redirect/redirect-keepalive.https.any.html`, `navigation-unload-same-origin-fragment.html` and `xhr/send-redirect.htm`. Each changed in the first runs, and in six more runs each gave both results on `opfssync` and on `redirectlimit`.

Two unit tests in `components/net/tests/resource_thread.rs` send `FetchRedirect` as script does. Past the limit, the navigation is told once, of a network error, and no request is made. Without the patch that test fails, because nothing arrives. At the limit, the navigation gets its one response. The rooting lint reports no errors on `redirectcount`.

Through the proxy, hand-made recordings of both loops load as `error` on `redirectlimit` and `redirectcount`, and as `timeout` on `opfssync` and the nightly. A recording with one redirect loads on all four.

## Still open

* The site sample was not run again. Its three sites should change from `timeout` to `error`.
* Upstream `main` had both faults on 23 December 2026, at `0a72b617a8`. Drop each entry when upstream fixes its half.
* A redirect to `mailto:` shows the empty body of the redirect. Script does not follow it, and nothing hands it to another application.
* A page that WebDriver navigates reports a `redirectCount` of 0 after same-origin redirects, on all three builds. The counts above are from frames that a page of the same origin navigates.
