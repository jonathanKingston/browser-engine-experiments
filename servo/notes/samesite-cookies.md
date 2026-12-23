# SameSite cookies

Servo parsed the `SameSite` attribute and ignored it. Every request carried every cookie, whichever site made it. Two pending entries change that. They need `cookiecontext`, which tells the cookie store who asks, and work with or without the [blocking of third-party cookies](third-party-cookies.md).

| Entry | What it does | Preference |
|---|---|---|
| `samesitecookies` | Enforces `Strict`, `Lax` and `None` when a cookie says so | None |
| `samesitelaxdefault` | Treats a cookie without the attribute as `Lax` | `network_cookie_lax_by_default_enabled`, on |

## `Lax` is the default

Jonathan decided on 23 December 2026 that a cookie without the attribute counts as `Lax`. Turning `network_cookie_lax_by_default_enabled` off removes the restriction again.

| | Default |
|---|---|
| [RFC 6265bis](https://httpwg.org/http-extensions/draft-ietf-httpbis-rfc6265bis.html) | `Lax` |
| Chrome and Edge | `Lax` |
| Firefox | No restriction. A preference changes it |
| Safari | No restriction |

The browser rows come from version 8.1.14 of [MDN's compatibility data](https://github.com/mdn/browser-compat-data/blob/main/http/headers/Set-Cookie.json) and match the WPT scores of the three browsers. Chromium was also measured here.

- **For:** it protects sites that never set the attribute from cross-site request forgery, the draft asks for it, and sites have had to work with Chrome's default for years.
- **Against:** a site that sends Chrome different cookies than other browsers, by its user agent string, could send Servo cookies without the attribute that it needs in a frame. Firefox has had the preference since version 69 and still ships with it off.

The entry includes the draft's optional "Lax-allowing-unsafe" mode, which is Chrome's "Lax + POST" exception. For two minutes after a cookie without the attribute is set, a cross-site top-level navigation sends it even with `POST`. It never applies to a cookie that says `SameSite=Lax`. Chromium 159 still does this.

## The rules

| Cookie | Sent | Stored from a response, or by script |
|---|---|---|
| `Strict` | Same-site | Same-site, or a top-level navigation |
| `Lax` | Same-site, or a top-level navigation with a safe method | Same-site, or a top-level navigation |
| `None` | Always | Always, but only with `Secure` |

The last `SameSite` attribute counts. An unknown, empty or missing value means no attribute, even after a valid one. A value of more than 1,024 octets is skipped.

A request is same-site if all of these have the site of its URL. The scheme is part of the site, as the draft says and as Chrome does. By the same compatibility data, Firefox and Safari ignore it by default. A page on `http:` therefore can't send the `Lax` cookies of its own `https:` host with a subresource in Servo or Chrome.

- **Subresources, workers and WebSockets:** the document or worker that asks, every document above it, and every URL in the redirect chain.
- **Navigation of a frame:** the documents that will be above the new one, the document that started the navigation, and every URL in the redirect chain.
- **Top-level navigation:** the document that started it and every URL in the redirect chain. One that the user starts in the browser is always same-site. The page that opened a popup counts, but not the pages above that one. Chromium does the same.

More cases:

- A frame of `a.example` inside `b.example` inside `a.example` is cross-site.
- A document with an opaque origin, such as a sandboxed frame, is cross-site to everything.
- `location.reload()` is same-site, because the document starts it. A reload by the user keeps the status of the first load, as the draft asks. Otherwise reloading would turn a forged request into a same-site one.
- `document.cookie` and `cookieStore` see the cookies that a request from the document to its own URL would send.
- `cookieStore.delete()` uses `SameSite=Strict`, as [its specification](https://cookiestore.spec.whatwg.org/) says. A cross-site frame therefore cannot delete with it. Chromium rejects the promise there. Servo resolves it and changes nothing, as it does for any cookie that the network process ignores.
- WebDriver and the embedder see and set every cookie. They cannot set `None` without `Secure`.

## Redirects

A redirect through another site makes a request cross-site. A `Strict` cookie is then withheld from it, and a `Lax` cookie too unless it is a top-level `GET`. For top-level navigations, Firefox and Safari pass the WPT assertions about this and Chrome fails them, because it doesn't count redirects.

It has a cost. If a frame on `a.example` goes to a login service on another site and comes back, `a.example` gets no `Strict` or `Lax` cookies on the way back.

RFC 6265bis doesn't mention redirects in its definition of same-site. [Fetch](https://fetch.spec.whatwg.org/#determine-the-same-site-mode) counts them. Its steps differ from RFC 6265bis in another way: read literally, they withhold `Lax` cookies when another site links to a page, and `Strict` cookies when a page links to its own site. No browser does that, so Servo follows RFC 6265bis. The [list of differences](specification-differences.md) has this too.

## What a compromised content process can do

The rules protect against pages, not against a content process that an attacker controls. The network process computes the answer, for each URL of a redirect chain and from the list of URLs that it keeps itself. It still takes these from the content process:

- the origin of the client, and the sites above it
- whether a request is a top-level navigation, and what started it
- what started the document that the user reloads
- that a call comes from WebDriver

A compromised process can lie about each. It could already ask for the cookies of any URL. [The note on third-party cookies](third-party-cookies.md#what-a-compromised-content-process-can-do) says what closing that would take.

## Measurements

These numbers are from the end of stage 1299. The entries now stand on `storageaccessdefault`, after stage 1504, and are being measured again there.

Each entry was compared on the same 1,701 pages on Linux, just after `cookiecontext`, so without the blocking of third-party cookies. The pages cover cookies, Cookie Store, fetch, service workers, workers, navigation, history, forms, WebSockets, XHR, beacons, storage access, Content Security Policy and WebDriver.

| Build | Pages passed | Assertions passed |
|---|---:|---:|
| `cookiecontext` | 1,268 | 11,111 |
| `samesitecookies` | 1,281 | 11,141 |
| `samesitelaxdefault` | 1,290 | 11,181 |

With the preference off, the 483 cookie and service worker pages among them give the results of `samesitecookies`, apart from one page about timing that varies on every build.

The one steady loss is the WebSocket page below. The other lost assertions are not about cookies, and vary between runs of the same build: `beacon-basic`, `iframe-src-204`, `send-redirect`, `window-open-popup`, `navigation-unload-same-origin-fragment` and `unload/004`. The last one crashed once with `samesitecookies`, in `OneshotTimers::fire_timer`: a timer fired after the list of timers was emptied. These patches don't touch that code, and ten more runs on each build passed.

An earlier version of the patches, with the same cookie code, was timed. Requests with 150 cookies are not measurably slower. In 20 rounds of 1,500 fetches, the builds with the patches took a median of 0.03 ms longer for a fetch of about 1.1 ms. A second run of the build without them took 0.02 ms longer than the first.

The entries were also built together with all of the entries for third-party cookies. With blocking off, `scripts/servo_samesite.py` gives the same results as without those entries. With blocking on, the 483 pages lose assertions that want `None` cookies in cross-site requests, which blocking withholds.

The new default needed changes to eleven existing unit tests. They used cookies without the attribute in cross-site requests.

## WPT pages that still fail

With the preference off, the rest of `/cookies/samesite/` fails only because of cookies without the attribute. Firefox and Safari fail the same assertions. With it on, as it is by default, these are left:

| Page | Why |
|---|---|
| `form-post-blank.https.html` and its reload page | The two-minute exception above. Chrome, Firefox and Safari fail them |
| `get_all_cookies-default-samesite.html`, `get_named_cookie-default-samesite.html` | WebDriver should report `Lax` for a cookie without the attribute. Only Chrome does |

The default also costs one page that passes without it, `/websockets/cookies/cross-origin-cookie-set.html`. It wants a cookie without the attribute to be stored from a cross-site WebSocket. Chrome fails it too. `third-party-cookie-accepted.https.html` in the same directory wants the opposite, and starts to pass.

## Known gaps

- Going back or forward to a page that has to load again keeps what started the load, but not the redirects before it. Such a page can get `Strict` cookies that its first load did not. Most pages come from the history cache and load nothing.
- If a service worker passes a frame's navigation on with `fetch(event.request)`, the document that started it is forgotten. The worker and the documents above it still count.
- `document.cookie` is empty in a `srcdoc` document, before and after these patches. Chromium shows the parent's cookies.
- The draft's rule that an insecure page must not replace a `Secure` cookie is still missing.

## Checking it

`scripts/servo_samesite.py` runs a server for three sites and records which cookies arrive for each kind of request, and which are stored. It also works in Chromium:

```sh
python3 scripts/servo_samesite.py servo=target/release/STAGE chrome=/path/to/chrome \
  --allow-differences
```

Add `--pref network_cookie_lax_by_default_enabled=false` to check explicit attributes only, `--webdriver` for reloads by the user and WebDriver's cookie commands, and `--multiprocess` for content processes.
