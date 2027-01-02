# What a screen reader receives

The table below covers the earlier tree-only measurement through stage 1504. A separate [Orca entry trial at stage 3110](reader-entry.md) follows keyboard focus into one labeled field.

Servo can build an accessibility tree and hand it to screen readers on Linux, but it ships with this off. With it switched on, our patch series passes 36 of 155 checks on a small set of pages. Chrome 159 passes all 155. The series changes nothing here: an upstream nightly misses exactly the same checks.

| Build | Checks passed | Roles | Names | States | Other |
|---|---:|---:|---:|---:|---:|
| Chrome for Testing 159.0.8154.112 | 155 of 155 | 58 of 58 | 42 of 42 | 26 of 26 | 29 of 29 |
| Servo nightly `3ed1c03e9`, tree on | 36 of 155 | 27 of 58 | 8 of 42 | 1 of 26 | 0 of 29 |
| Servo nightly `3ed1c03e9`, as shipped | 0 of 155 | 0 | 0 | 0 | 0 |
| Series through `svgcsstransform`, tree on | 36 of 155 | 27 of 58 | 8 of 42 | 1 of 26 | 0 of 29 |
| Series through `svgcsstransform`, as shipped | 0 of 155 | 0 | 0 | 0 | 0 |

"Other" covers heading levels, landmark kinds, live region settings, text, table size, slider value and events. Ten of Servo's 27 roles are the web document itself, once per page.

This says what reaches AT-SPI, the Linux interface that Orca reads. Nobody listened to Orca. Windows and macOS were not tried.

## Where Servo's tree comes from

Servo's layout builds the tree in `components/layout/accessibility` and sends it through [AccessKit](https://accesskit.dev/). servoshell adds it to the tree of its own toolbar. There is no build feature. All of it is compiled in at the pin.

* The preference `accessibility_enabled` is off by default. The experimental features flag does not turn it on. WPT runs do, through `resources/wpt-prefs.json`.
* With the preference on, the tree is built only once assistive technology asks. On Linux that is `IsEnabled` on the session bus name `org.a11y.Bus`.
* With `--headless` servoshell does not appear on AT-SPI at all ([#48488](https://github.com/servo/servo/issues/48488)).
* With the preference off, a screen reader still gets the toolbar, but nothing of the page.

The series does not touch `components/layout/accessibility`, the role tables or the default of the preference. A few patches pass accessibility damage along when they change layout or queries. Three runs of the series gave the same result for every check.

## What arrives

| Page | Servo | Chrome | What Servo gets right |
|---|---:|---:|---|
| Headings | 8 of 13 | 13 | Roles and names of headings, role of a paragraph |
| Links | 9 of 12 | 12 | Role, name and `focusable`. A link around an image has no name |
| Landmarks | 9 of 16 | 16 | All six are landmarks, but none says which kind |
| Live regions | 3 of 10 | 10 | Roles `alert` and `status`. New messages carry no text |
| Lists | 2 of 12 | 12 | `role=list` without its label. `ul`, `ol` and `li` are missing |
| Buttons | 1 of 23 | 23 | Nothing but the document |
| Form controls | 1 of 38 | 38 | Nothing but the document |
| Images | 1 of 7 | 7 | Nothing but the document |
| Table | 1 of 14 | 14 | Nothing but the document |
| Focus changes | 1 of 10 | 10 | Nothing but the document. Focusing a link sends no event for it |

There are three causes.

* Servo gives buttons, form controls, images, lists and tables a generic role. AccessKit leaves generic nodes out, so they vanish.
* Servo does not send the page title, states or focus.
* Plain text is lost. AccessKit does not expose text runs as nodes, and Servo's paragraphs have no text interface. A screen reader gets "a paragraph" with no words. Upstream has [a report of this from Narrator](https://github.com/servo/servo/issues/50967).

Some checks cannot pass whatever Servo does. The adapter for Linux, `accesskit_atspi_common` 0.21.2, sends no heading level, landmark kind or live setting as an attribute, and no `expanded` state. That is all 12 property checks and at least one state. AccessKit has open issues for [heading levels](https://github.com/AccessKit/accesskit/issues/860), [headings read without words](https://github.com/AccessKit/accesskit/issues/854) and [combo boxes and expanded states](https://github.com/AccessKit/accesskit/issues/824).

## Upstream's plans

Work is active, with about 55 pull requests since late 2025. The tracking issues are [#4344](https://github.com/servo/servo/issues/4344) and [#46241](https://github.com/servo/servo/issues/46241) for roles and attributes. [#50407](https://github.com/servo/servo/issues/50407) covers lists, [#50418](https://github.com/servo/servo/issues/50418) names, [#50374](https://github.com/servo/servo/issues/50374) focus and [#47799](https://github.com/servo/servo/issues/47799) Orca. None gives a date. Servo's own tests read its tree through AccessKit's consumer library, one step before the platform.

## The checks

The ten pages in [bench/screenreader](../bench/screenreader) hold what they expect in `data-` attributes. The values come from the AT-SPI columns of [Core-AAM](https://w3c.github.io/core-aam/) and [HTML-AAM](https://w3c.github.io/html-aam/), not from a browser. They were written before the first Chrome run. Chrome then missed one, a name for `<figure>` taken from its `<figcaption>`. HTML-AAM says a caption gives no name, so that check was a mistake and is gone.

The total depends on which checks are in the pages. Compare it between builds, and do not read it as a share of what a screen reader needs. A missing element fails all of its checks, even one for the absence of a state. An announcement counts only if its text arrives.

```sh
apt-get install xvfb openbox dbus at-spi2-core python3-pyatspi gir1.2-atspi-2.0
/usr/bin/python3 scripts/servo_screenreader.py --servo .runs/servo-pair/servo/target/release/svgcsstransform --stage svgcsstransform --label series --save
/usr/bin/python3 scripts/servo_screenreader.py --servo .runs/servo-pair/servo/target/release/svgcsstransform --stage svgcsstransform --label series-default --pref '' --save
/usr/bin/python3 scripts/servo_screenreader.py --servo NIGHTLY/servoshell --label nightly --save
/usr/bin/python3 scripts/servo_screenreader.py --servo NIGHTLY/servoshell --label nightly-default --pref '' --save
/usr/bin/python3 scripts/servo_screenreader.py --chrome google-chrome --save
```

Use the Python that the Atspi bindings were packaged for. On this machine that was `/usr/bin/python3.12`. A run takes about 25 seconds, or 90 for a build that exposes no page, since the script waits 20 seconds for each. Three browsers run at once. Each page has its own X display, session bus and AT-SPI registry, with openbox so that the window is active. Chrome gets `--force-renderer-accessibility`, because without it the page never appeared. The results are in [screenreader.json](../results/screenreader.json), with what arrived instead for each miss.

The nightly came from the [`servo-nightly-builds` release](https://github.com/servo/servo-nightly-builds/releases) of 2026-12-22. The proxy refuses `download.servo.org`.

servoshell sometimes panics while it opens its window, before it loads a page. The backtrace ends in `HeadedWindow::screen_geometry`, in a size conversion that `euclid` cannot do. It happens in the nightly and in the series, and also with the preference off, so accessibility is not the cause. It hit one of 40 launches of the nightly in one check. We did not look further. The script starts such a page again, up to three times, and saves the number of restarts.

## WPT's own platform tests

WPT has a test type for this, [`aamtest`](https://web-platform-tests.org/writing-tests/aamtest.html). It reads AT-SPI too and has about 300 files under `core-aam`, `html-aam`, `mathml-aam` and `aria`. Our inventory leaves the type out, so no row counts it.

**Servo cannot run it yet.** Each test finds its page by the URL of the document, and Servo does not expose one ([#48487](https://github.com/servo/servo/issues/48487)). Two files whose roles Servo does expose, `role/heading.py` and `role/blockquote.py`, both timed out looking for the URL. The other files use the same lookup. Upstream tracks the whole job in [#43993](https://github.com/servo/servo/issues/43993).

Chrome passes 251 of the 299 files with an AT-SPI test at the pinned WPT revision, and 333 of 385 AT-SPI subtests. That run used two browsers at once while Servo was compiling, so a few timeouts may be noise.

To see what lies behind that, we changed the lookup in a scratch copy to accept a Servo document without a URL, and cut its waits to 3 seconds. The nightly then passes 29 of 298 files. Most of the rest never find their element. This is not a WPT result, but it agrees with our pages: headings, links and simple text roles work, and little else.

Once Servo exposes the URL, this suite should replace our ten pages. It is shared, and its results compare across browsers.

## How others test this

* **Chrome** loads HTML files and compares a [dump of the tree](https://chromium.googlesource.com/chromium/src/+/main/content/test/data/accessibility/readme.md) with a saved text file, once for its internal tree and once per platform interface, `auralinux` for Linux. Other tests dump events.
* **Firefox** has browser tests per platform. On Linux, [those under `browser/atk`](https://github.com/mozilla-firefox/firefox/tree/main/accessible/tests/browser/atk) run Python code against pyatspi, in a real window.
* WPT's runner has `aamtest` support for Chrome, Firefox, Edge, Safari, Ladybird and Servo.

## What a repeatable measurement needs

* The packages above and a window. Headless servoshell exposes nothing.
* A build of the series with `accessibility_enabled=true`. The dashboard should also say that it ships off.
* A new run when the Servo pin moves. The figure follows upstream's work and AccessKit's version, not this series.
* Orca itself, or a person using it, before anyone claims that Servo works with a screen reader.
