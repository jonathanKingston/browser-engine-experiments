# Printing, passwords, releases, crash reports and broken sites

Five checks on the readiness dashboard had no data. This says whether each has something to measure, on 23 December 2026 at Servo `875075355c`.

| Check | State | First figure | Chrome | Firefox |
|---|---|---|---|---|
| Printing and PDF | Not built | 0 of 461 print reference tests, because none can run | 416 | 311 |
| Passwords, autofill and extensions | Not built | 0 of 7 extension pages, and 1 of 16 credential management pages | 7 and 9 | 3 and 5 |
| Release channels and updates | Nightlies and releases exist. Updates are not built. | Nightlies on 90 of the last 90 days | A stable version every two weeks | A stable version every two weeks |
| Crash reports and telemetry | Not built | None | Not public | Not public |
| Reports of broken sites | Can be measured upstream | 7.3 new reports a week | Not public | About 186 a week to webcompat.com, for all Gecko browsers |

The series changes one thing here. `webkitautofill` (stage 1428) and `autocomplete` (stage 1442) gain the two autofill pages below.

## Commands

```sh
python3 scripts/servo_features.py
python3 scripts/servo_releases.py
python3 scripts/servo_site_reports.py
```

Each prints its table from saved results. To measure again:

```sh
python3 scripts/servo_features.py --save DIR
python3 scripts/servo_releases.py --save 2026-12-22
python3 scripts/servo_site_reports.py --fetch 2026-10-01 2026-12-22
```

`DIR` holds `chrome.json` and `firefox.json`, the public reports named in [browsers.json](../results/browsers.json). The last script needs `gh`, and a person to read the issues it queues.

The Servo column is the [full run at stage 1210](../results/full/svgimagesize.json.xz) on macOS. The other browsers are the public runs on the same WPT revision.

| Tests | Pages | Servo | Chrome | Firefox | Safari | Ladybird |
|---|---:|---:|---:|---:|---:|---:|
| Print reference tests | 461 | not run | 416 | 311 | not run | not run |
| WebDriver Print command | 4 | 0 | 4 | 4 | 0 | 0 |
| WebDriver BiDi print command | 10 | 0 | 7 | 9 | 0 | 0 |
| `window.print()` | 3 | 0 | 3 | 3 | 3 | 3 |
| `@page` rules | 35 | 15 | 28 | 23 | 21 | 24 |
| `autocomplete` and `:autofill` | 2 | 0 | 2 | 1 | 2 | 2 |
| Credential management | 16 | 1 | 9 | 5 | 4 | 4 |
| Passkeys (WebAuthn) | 56 | 1 | 53 | 35 | 14 | 15 |
| Federated sign-in (FedCM) | 82 | 1 | 63 | 1 | 1 | 0 |
| Web extensions | 7 | 0 | 7 | 3 | 0 | 0 |

The live checks below used the official Linux nightly of 22 December 2026 (`3ed1c03e9`, unpatched, SHA-256 checked), headless, with `--enable-experimental-web-platform-features`.

## Printing and PDF

**Not built.** Servo has no paged layout and no PDF output.

- `Window.webidl` has `print()` commented out. In the nightly, `typeof window.print` is `undefined`.
- Layout always uses `MediaType::screen()`, so `@media print` never applies.
- The WebDriver Print command answers `unsupported operation`, "Command not implemented". Servo has no WebDriver BiDi either.
- A PDF opens as an error page, "Unknown content type (application/pdf)". `navigator.pdfViewerEnabled` is always false.

`print-during-unload.html` sometimes passes, but only when a navigation beats the error message, as [another note](weblocks.md) found. It is not support.

The 461 print reference tests are missing from every Servo run. They are 461 of the 762 rows that only the Chrome and Firefox reports have. The rest are `aamtests`. The WPT runner has no print executor for Servo, so these pages cannot even fail. They are not in our 128,648 URLs. Of the 461, Chrome and Firefox both pass 287.

Of the 15 `@page` passes, 11 are crash tests and two check that invalid values are rejected. None of the 15 prints anything, so they should not be shown as print support.

**Upstream.** Printing is not planned. The only request we found, [#48158](https://github.com/servo/servo/issues/48158), asks for Ctrl+P among other things and was closed as not planned. None of the 24 roadmap issues mentions it. [#38812](https://github.com/servo/servo/issues/38812) is open and proposes showing PDFs with the pdf.js viewer. [#40892](https://github.com/servo/servo/issues/40892), a request for PDF viewing, is closed.

**Other browsers.** Chrome has `//printing` and a PDF viewer on PDFium. Firefox has pdf.js and browser tests for its print preview. Both also run the WPT print tests.

**Smallest check.** The WebDriver Print command returns a PDF, counted by the four pages under `webdriver/tests/classic/print`. That needs layout into pages, print media and a PDF writer. The 461 reference tests then need a print executor for Servo in the WPT runner. Viewing PDFs is separate, and can be counted once one opens.

## Passwords, autofill and extensions

**Not built.** Servo and servoshell do not save passwords, fill forms or load extensions.

- **Passwords.** `dom_credential_management_enabled` is off, and the experimental switch leaves it off. With it on, `navigator.credentials` exists, but `get()`, `store()` and `create()` reject every request in an active document with `NotSupportedError`. There is no passkey support. The one credential management page that passes checks that the API is absent on an insecure page.
- **Autofill.** The pin has no `autocomplete` on inputs. The two patches add the attribute's value and the `:-webkit-autofill` selector. Both pages pass in their focused pair, after the last full run. This is what a page sees of autofill. Nothing fills a form.
- **Extensions.** There is no extension system. All seven `web-extensions` pages end in an error. The nearest thing is user scripts: `UserContentManager` in the embedding API, and `servoshell --userscripts DIR`. They have no permissions, background pages or extension APIs.

**Upstream.** [#25383](https://github.com/servo/servo/issues/25383) has asked for form autofill since 2019 and is open. The same [#48158](https://github.com/servo/servo/issues/48158) asked for a password manager and was closed as not planned. A question about extensions, [#49799](https://github.com/servo/servo/issues/49799), is closed too. No roadmap issue mentions any of these.

**Other browsers.** Chrome keeps these in `components/password_manager`, `components/autofill` and `extensions`. Firefox has `passwordmgr` and `extensions` under `toolkit/components`. Each has its own unit and browser tests, so WPT shows only the edges.

**Smallest check.** For passwords, save a login on one local page and fill it on the next visit, as a yes or no. For extensions, the seven `web-extensions` pages already work as a count, and need the WebDriver commands that install an extension. The credential management pages are a poor sign of a password manager. Firefox passes only five and has one.

## Release channels and updates

**Releases exist. Updates are not built.**

- **Nightlies.** The [nightly repository](https://github.com/servo/servo-nightly-builds) has one for each of the last 90 days, and for 361 of the last 365. The four days without one are 12 April, 6, 11 and 27 August. Upstream also publishes a nightly when a platform's build fails, and marks it as a prerelease. So this counts days with a release, not complete ones.
- **Releases.** Upstream has tagged 18 versions since October 2025, 15 of them on the main line. The newest is 0.9.0, from 1 December 2026. The main line had 12 in the last 12 months, about one a month. Three more were long-term support updates of 0.1, which cover the `servo` library but not servoshell.
- **Platforms.** Both are built for Windows, macOS and Linux on x86-64, macOS and Linux on ARM, Android and OpenHarmony.
- **Channels.** Release candidates are tagged beside the nightlies, but no beta channel follows them.
- **Updates.** Nothing in servoshell looks for a new version or installs one. In March 2026 upstream closed requests for [automatic updates](https://github.com/servo/servo/issues/9831) and for [a check that a nightly is current](https://github.com/servo/servo/issues/12262) as not planned. The macOS app is not signed, by its own download page.

This repository publishes no builds, so a user cannot install the patched Servo at all.

**Other browsers.** The dashboard says that both ship every four weeks. That is out of date. [Chrome](https://github.com/chromium/chromium/blob/main/docs/process/release_cycle.md) now ships a version every two weeks and security fixes weekly. Firefox's release tags have been about two weeks apart since version 154 in August. Both update themselves, and Chrome releases a version to a growing share of its users.

**Smallest check.** Days since the last build that a user can install, for the patched series. That needs one published build. Until then, "nightlies on 90 of 90 days" describes upstream. For updates, install an old build and see whether it reaches the new one, as a yes or no.

## Crash reports and telemetry

**Not built.** Nothing is saved or sent.

- **A crash signal.** On Linux and macOS, servoshell prints "Caught signal 11" and the thread to stderr, tries to print a stack, and lets the signal end the process. We sent `SIGSEGV` to the nightly. It printed the line without any stack frames, ended with status 139 and wrote no crash file. On Windows the handler is empty.
- **A panic in a page.** Tabs that share the script thread are replaced by a page that says "Servo crashed!", with the reason, the stack and a reload button. Other tabs carry on. With `--hard-fail` the whole browser exits. The page has no button to send a report. The embedder gets `notify_crashed`, which desktop servoshell ignores.
- **Telemetry.** There is no code for it and no preference. The background hang monitor only writes to the log.

**Upstream.** [#42928](https://github.com/servo/servo/issues/42928) proposes minidumps from a separate process, partly for CI. [#39747](https://github.com/servo/servo/issues/39747) asks for reports in the Android app. [#7029](https://github.com/servo/servo/issues/7029) has asked for telemetry since 2015. All three are open.

**Other browsers.** Chrome uses Crashpad. Firefox uses Breakpad, asks before it submits a dump, and sends a crash ping. A rate needs both the crashes and the hours of use. We found no public rates on the hosts we could reach.

**Smallest check.** A forced crash leaves one file with a readable stack, as a yes or no for each platform. This needs only a handler in servoshell and no server. A rate needs users, consent, a server and a count of use, so it makes no sense before there are releases to compare. The full run and the recorded sites already count crashes in tests.

## Reports of broken sites

**This can be measured, from upstream's issues.** From 1 October to 22 December 2026, people opened 640 issues in `servo/servo`. We read the ones that might name a site and found **86 reports about 65 sites, 7.3 a week**. Of these, 47 are still open.

| Month | Reports |
|---|---:|
| October | 26 |
| November | 43 |
| December, to the 22nd | 17 |

A report names a public site, app or demo that looks wrong, fails, crashes or is slow. We left out test suites such as browseraudit.com, pages written to show one bug, and complaints about servoshell's own buttons and tooltips. The [saved list](../results/site-reports.json) has the site for each one.

Read the rate with care:

- **It follows a few people.** 22 people wrote the 86 reports, and one of them wrote 32. A quiet month can mean that this person was away. The rate says nothing about how many sites break.
- **It needs reading.** Upstream has the label `C-triggered-by-web-page`, with 73 issues in all, but only four of the 640 have it. `A-webcompat` has 112, and one of the 640.
- **It can miss some.** The script queues issues with a link or a domain in the title. We also read the other titles, except those of intermittent tests, fuzzing, infrastructure and cleanup, and added six. A site named only in the text would still be missed.

A rate can be kept. A month takes one command and a few minutes of reading.

**This repository** has six issues that name a site: [88](https://github.com/jonathanKingston/browser-engine-experiments/issues/88) (hex.pm), [90](https://github.com/jonathanKingston/browser-engine-experiments/issues/90) (crates.io and nodejs.org), [168](https://github.com/jonathanKingston/browser-engine-experiments/issues/168) (GitLab), [169](https://github.com/jonathanKingston/browser-engine-experiments/issues/169) (cpan.org), [170](https://github.com/jonathanKingston/browser-engine-experiments/issues/170) (Discourse) and [171](https://github.com/jonathanKingston/browser-engine-experiments/issues/171) (cloud.google.com). 90, 170 and 171 are open. All six were opened on 21 and 22 December, so they give no rate.

**webcompat.com** gives nothing for Servo. Its [issues](https://github.com/webcompat/web-bugs) have no Servo label, and none from these 12 weeks mentions Servo. Older mentions are about Stylo in Firefox.

**Other browsers.** Firefox has a button that reports a broken site, and it ships fixes for single sites. In the same 83 days webcompat.com got 6,622 issues, 2,204 of them labeled `engine-gecko`, about 186 a week. Some are closed at once or wait for a moderator. The counts are not comparable with Servo's, because Firefox has many more users. servoshell has no report button. A [request for one](https://github.com/servo/servo/issues/48983) was closed as not planned.

**Smallest check.** Reports still open, and new ones each month, from this script.

## Not checked

- The network rules refused `servo.org`, `book.servo.org`, `download.servo.org`, `webcompat.com`, `firefox-source-docs.mozilla.org` and `chromium.googlesource.com`. We read the sources on GitHub instead.
- Upstream's roadmap is a GitHub project board, which we could not open. "No plan" means none in the issues we searched.
- Issues came from GitHub's search, without their comments, so we saw that requests were closed as not planned but not why.
- The live checks ran on Linux only. The behavior on Windows, macOS and phones is from the code.
- We did not run the print tests in Servo. The runner would need a print executor first.
