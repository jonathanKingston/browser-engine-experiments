# Privacy checks

Can the dashboard's "Privacy protections" check be measured for Servo? Yes. `scripts/servo_privacy.py` runs 96 of the checks in [PrivacyTests](https://github.com/privacytests/privacytests.org) in Servo and Chrome, against servers on one machine, in well under a minute.

> **Preliminary results.** They come from one Linux machine and a local copy of the servers. Chrome is Chrome for Testing, not the Chrome people install. At least one Servo pass is false. PrivacyTests asks people to contact its author, Arthur Edelstein, before publishing results, as the suite "is finicky and needs care to be run correctly", and nobody has yet. Don't quote these as PrivacyTests results.

## First figures

Checks passed, on 23 December 2026. `servo` is the series through `svgcsstransform`, `base` is unpatched Servo at the pin, and `chrome` is Chrome for Testing 159.0.8154.112. Four runs agreed on every check. The last one is saved in [`privacy.json`](../results/privacy.json).

| Category | servo | base | chrome |
|---|---:|---:|---:|
| State partitioning | 3 of 25 | 3 of 22 (3 unsupported) | 15 of 25 |
| Navigation tracking | 1 of 3 | 1 of 3 | 1 of 3 |
| HTTPS | 2 of 5 | 2 of 5 | 4 of 5 |
| Global Privacy Control | 0 of 2 | 0 of 2 | 0 of 2 |
| Tracking query parameters | 0 of 23 | 0 of 23 | 0 of 23 |
| Tracker blocking | 0 of 19 | 0 of 19 | 0 of 19 |
| Tracker cookies | 0 of 19 | 0 of 19 | 0 of 19 |
| Total | 6 of 96 | 6 of 93 (3 unsupported) | 20 of 96 |

Servo passes `SharedWorker`, `TLS Session ID`, `HSTS cache (fetch)`, `window.name`, `Upgradable image` and `Upgradable script`. The HSTS pass is false, so the real figure is at most 5. The series adds Cache Storage, `getDirectory` and Web Locks. All three share data between sites, so it fails three checks that unpatched Servo can't run.

For comparison, the same 96 checks counted from the author's [published data](https://github.com/privacytests/privacytests-website) of 9 November 2026. These were run on other machines against the hosted servers. A check counts as failed if any run failed it.

| Browser | Passed | State partitioning | Tracker cookies |
|---|---:|---:|---:|
| Chrome 157 | 23 of 96 | 17 of 25 | 0 of 19 |
| Firefox 159 | 50 of 96 | 25 of 25 | 19 of 19 |
| Safari 27.2 | 47 of 95 (1 unsupported) | 22 of 24 (1 unsupported) | 19 of 19 |

## Run it

```sh
export RUSTUP_TOOLCHAIN=1.99.1
python3 scripts/replay_servo.py --out .runs/servo --through base --build
python3 scripts/replay_servo.py --out .runs/servo --build
release=.runs/servo/servo/target/release
python3 scripts/servo_privacy.py --browser servo=$release/STAGE --browser base=$release/base \
  --browser chrome=/usr/bin/google-chrome --report .runs/privacy.json
python3 scripts/servo_privacy.py --summary .runs/privacy.json
python3 scripts/servo_privacy.py --save STAGE .runs/privacy.json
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
- **A pass can mean little.** The second HSTS check looks for a redirect, and passes if a browser upgrades the request without reporting one. Servo does that: the proxy saw its request arrive over TLS. Look at the first HSTS check instead. The TLS check compares session IDs, and the test server gave a new one on every connection in a separate check, so it may not be able to fail.
- **Chrome for Testing is not Chrome.** The insecure-site warning and both HSTS checks depend on a default that can differ between the two.

The control for the harness is the author's [published table](https://privacytests.org). Our Chrome agrees with its Chrome 157 row on 93 of the 96 checks. The other three are the insecure-site warning and the two HSTS checks. Regular Chrome's HTTPS defaults probably explain them, but turning on the two HTTPS preferences we tried in Chrome for Testing changed nothing. Compare again whenever the pinned revision moves.

## Open pull requests

Preliminary too: one run each of a single build with the patches of all three. It stops at stage `opfssync`, where those branches end, because their patches don't apply at the end of the series. Preferences switched each part on.

| Pull request | Passed | Newly passed |
|---|---:|---|
| None switched on | 6 of 96 | |
| [#411](https://github.com/jonathanKingston/browser-engine-experiments/pull/411), partitioned workers and caches | 7 of 96 | `CacheStorage`. `SharedWorker` passed already |
| [#439](https://github.com/jonathanKingston/browser-engine-experiments/pull/439), third-party cookies | 28 of 96 | `cookie (JS)`, `cookie (HTTP)`, `CookieStore` and the 19 tracker cookies |
| [#448](https://github.com/jonathanKingston/browser-engine-experiments/pull/448), SameSite cookies | 6 of 96 | None. Every cookie in the suite says `SameSite=None` and `Secure` |
| All three | 29 of 96 | State partitioning becomes 7 of 25, tracker cookies 19 of 19 |

Part of #448 has no preference, so it was present in every row.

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

1. A word with the author, as the project asks, before the preliminary label comes off.
2. The same Chrome each time. Branded Chrome would settle the HTTPS checks.
3. A quiet machine. Our runs agreed, but some checks have timeouts of one to three seconds.
4. For the rest of the suite: an HTTP/3 server, a clean restart of Servo with a kept profile, and a second machine for fingerprinting.
