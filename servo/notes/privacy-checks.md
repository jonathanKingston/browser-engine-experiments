# Privacy checks

Can the dashboard's "Privacy protections" check be measured for Servo? Yes. `scripts/servo_privacy.py` runs 96 of the checks in [PrivacyTests](https://github.com/privacytests/privacytests.org) in Servo and Chrome, against servers on one machine, in well under a minute.

**Our figures are not here.** The PrivacyTests README asks people to contact its author, Arthur Edelstein, before publishing results, because the suite "is finicky and needs care to be run correctly". This repository is public. Until that is settled, reports stay in `.runs` and nothing is saved under `servo/results`.

## Run it

```sh
export RUSTUP_TOOLCHAIN=1.99.1
python3 scripts/replay_servo.py --out .runs/servo --through base --build
python3 scripts/replay_servo.py --out .runs/servo --build
release=.runs/servo/servo/target/release
python3 scripts/servo_privacy.py --browser servo=$release/STAGE --browser base=$release/base \
  --browser chrome=/usr/bin/google-chrome --report .runs/privacy.json
python3 scripts/servo_privacy.py --summary .runs/privacy.json
```

It needs `node`, `npm`, `openssl` and `chromedriver`. The first run fetches PrivacyTests at a pinned revision and five pinned npm packages. `--flag servo=--pref=NAME=false` adds a flag for one browser. The servers use fixed ports, so only one run fits on a machine at a time.

## How it works

The PrivacyTests pages and servers run unchanged, under their real host names. Every browser sends all its requests to a proxy in the script, which answers for those hosts as the project's nginx configuration does, and for the trackers and other services that the pages ask. It refuses every other host, so nothing reaches the network. [`local.js`](../bench/privacy/local.js) only replaces the certificate paths and the websocket.

Each browser starts with an empty profile. Servo runs with experimental features on, as in the WPT runs here.

## What runs locally

| Category | Checks | Runs |
|---|---:|---|
| State partitioning, with third-party cookies | 25 | Yes, except HTTP/3 connections and Alt-Svc, which need an HTTP/3 server |
| Navigation tracking, with the referrer | 3 | Yes |
| HTTPS upgrades and warnings | 5 | Yes |
| Global Privacy Control | 2 | Yes |
| Tracking query parameters | 23 | Yes |
| Tracker blocking | 19 | Yes. The proxy plays the trackers, under their real names |
| Tracker cookies | 19 | Yes, as above |
| Tor, IP address and Encrypted Client Hello | 4 | No, they need the real network |
| DNS encryption | 11 | No. Behind a proxy a browser looks up no names, and the test changes the DNS settings of macOS |
| Device, screen and settings fingerprinting | 25 | No. A check passes if a value is the same on several machines, or before and after changing a macOS setting. One machine can't show that |
| State kept between sessions | 32 | Not tried. It needs a browser that quits cleanly and starts again with the same profile |

None of these needs the project's hosted domains. Those that do not run need HTTP/3, a real network or more machines.

## Reading the result

- **The total is not a grade.** 61 of the 96 checks are three lists: query parameters, blocked trackers and tracker cookies. Each list passes or fails almost as a whole. Show the categories, or at least state partitioning, beside the total.
- **A missing feature is not counted.** The suite marks it unsupported, so the number of checks differs between browsers.
- **A pass can mean little.** The second HSTS check looks for a redirect, and passes if a browser upgrades the request without reporting one. Look at the first HSTS check instead. The TLS check compares session IDs, and the test server gave a new one on every connection in a separate check, so it may not be able to fail.
- **Chrome for Testing is not Chrome.** The insecure-site warning and both HSTS checks depend on a default that can differ between the two.

The control for the harness is the author's [published table](https://privacytests.org), whose data is in [privacytests-website](https://github.com/privacytests/privacytests-website). Compare Chrome's row with it, check by check, whenever the pinned revision moves.

## Open pull requests

Read from their notes and the source of the tests:

| Pull request | Checks it is about |
|---|---|
| [#439](https://github.com/jonathanKingston/browser-engine-experiments/pull/439), third-party cookies | `cookie (JS)`, `cookie (HTTP)`, `CookieStore` and the 19 tracker cookies |
| [#411](https://github.com/jonathanKingston/browser-engine-experiments/pull/411), partitioned workers and caches | `SharedWorker` and `CacheStorage` |
| [#448](https://github.com/jonathanKingston/browser-engine-experiments/pull/448), SameSite cookies | None. Every cookie in the suite says `SameSite=None` and `Secure` |

The [storage partitioning note](https://github.com/jonathanKingston/browser-engine-experiments/blob/claude/sw-gap-partitioning/servo/notes/storage-partitioning.md) in #411 lists the stores that should follow. IndexedDB, web storage, `BroadcastChannel`, Web Locks and the private file system each have a check here. The HTTP, image, style sheet and font caches, open connections, `blob:` URLs and HSTS have one too, and no open pull request covers them.

## What other browsers ship

| Browser | On by default |
|---|---|
| Chrome | Partitioned storage, HTTP cache and connections. Third-party cookies still work: Google [kept them](https://privacysandbox.google.com/blog/update-on-plans-for-privacy-sandbox-technologies) and is retiring most of Privacy Sandbox, including Topics, Protected Audience and Attribution Reporting. Google [planned](https://blog.google/security/https-by-defau/) to ask before opening an insecure public site from Chrome 154 |
| Firefox | Total Cookie Protection, which gives third-party cookies and storage one jar per site. Tracking Protection blocks fingerprinting and cryptomining scripts, and other trackers in private windows or in Strict mode. HTTPS-First. Stripping query parameters is off outside Strict mode |
| Safari | Intelligent Tracking Prevention, which [blocks all third-party cookies](https://webkit.org/tracking-prevention/), partitions storage and limits how long script can keep data |

Global Privacy Control is a setting that is off by default in Firefox and, [by press reports](https://9to5mac.com/2026/12/17/ios-27-3-has-hidden-new-privacy-feature-heres-how-to-enable-it/), in Safari 27.3. [MDN's data](https://github.com/mdn/browser-compat-data/blob/main/http/headers/Sec-GPC.json) lists it for Chrome from version 159. Firefox's defaults are from its [preference files](https://github.com/mozilla-firefox/firefox/blob/main/browser/app/profile/firefox.js) in December 2026. That Chrome 154 shipped its warning was not confirmed.

PrivacyTests is the shared yardstick, and it tests default settings. None of the three publishes a score of its own.

## Found in Servo

- Behind a proxy, Servo opens a tunnel for `http:` pages too. It asks for port 443 and sends plain HTTP into it, so an ordinary proxy would probably fail the page. The script allows for this. `components/net/connector.rs` uses hyper-util's `Tunnel` for both schemes, and that falls back to port 443 when a URL has no port.

## A repeatable measurement needs

1. The author's agreement to publish, or a decision to keep the figures private.
2. The same Chrome each time. Branded Chrome would settle the HTTPS checks.
3. A quiet machine. Three runs of the unpatched pin, the series through `svgcsstransform` and Chrome for Testing 159 agreed on every check, but some checks have timeouts of one to three seconds.
4. For the rest of the suite: an HTTP/3 server, a clean restart of Servo with a kept profile, and a second machine for fingerprinting.
