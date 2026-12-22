# Upstream issues

This spike checked the 2,920 issues open in Servo on 22 December 2026 against stage 823. It asks which ones the series would close, which need a standards decision, what to speed up and what to test next. [The issue table](results/upstream.csv) lists every issue counted here.

We compared issues in three ways:

* 396 HTML cases copied from 351 issues, rendered by the pinned base, stage 823 and Chrome 159 on Linux
* WPT files and feature directories named by issues, scored with the full runs at `base` and stage 819
* Servo’s own test suite, run on the base and stage 823

## What the series would fix

Ten issue cases rendered wrongly on the base and match Chrome with the patches, apart from the noted differences.

| Issue | Change |
|---|---|
| [49556](https://github.com/servo/servo/issues/49556), [38985](https://github.com/servo/servo/issues/38985) | SVG size and `viewBox` |
| [49185](https://github.com/servo/servo/issues/49185) | Inline SVG descendants repaint after a change |
| [48611](https://github.com/servo/servo/issues/48611) | Canvas shadows |
| [44393](https://github.com/servo/servo/issues/44393) | `clip` applies after `drop-shadow()` |
| [43346](https://github.com/servo/servo/issues/43346), [41358](https://github.com/servo/servo/issues/41358) | Container queries and `@starting-style` |
| [15374](https://github.com/servo/servo/issues/15374) | `column-width` |
| [43682](https://github.com/servo/servo/issues/43682) | `word-break: break-word`. The font size still differs. |
| [24403](https://github.com/servo/servo/issues/24403) | Babylon.js loading logo. The animation phase differs. |

Four more issues name a WPT that the series fixes: [41007](https://github.com/servo/servo/issues/41007), a WebDriver panic, [45796](https://github.com/servo/servo/issues/45796), [49389](https://github.com/servo/servo/issues/49389) and [25142](https://github.com/servo/servo/issues/25142).

The largest gains are in features upstream tracks. Each cell counts passes among the URLs that Chrome and Safari both pass.

| Issue | Base | Stage 819 | URLs |
|---|---:|---:|---:|
| [25133](https://github.com/servo/servo/issues/25133) `:has()` | 8 | 55 | 55 |
| [43117](https://github.com/servo/servo/issues/43117) `@counter-style` | 12 | 244 | 244 |
| [49078](https://github.com/servo/servo/issues/49078) MathML Core | 247 | 479 | 489 |
| [36950](https://github.com/servo/servo/issues/36950) Web Animations | 31 | 147 | 160 |
| [31869](https://github.com/servo/servo/issues/31869) Navigation API | 4 | 356 | 400 |
| [43777](https://github.com/servo/servo/issues/43777) CSS Shapes | 53 | 307 | 345 |
| [43346](https://github.com/servo/servo/issues/43346) Container queries | 90 | 206 | 232 |
| [34479](https://github.com/servo/servo/issues/34479) Grid | 1,102 | 1,407 | 1,539 |
| [50272](https://github.com/servo/servo/issues/50272) Anchor positioning | 78 | 286 | 487 |

The series barely moves `background-clip: text`, `VisualViewport`, `sibling-index()`, `foreignObject`, `text-overflow` or Largest Contentful Paint. Zoom drops from 33 to 31 of 118.

Intermittent issues are left out, because one pass doesn’t show a fix. Another 58 issues name WPTs that already pass on the base. Upstream could close some of them, but check each report first. A few only mention the test in passing.

### What to fix next

Seven small crash cases from upstream still panic at stage 823: [46202](https://github.com/servo/servo/issues/46202), [47335](https://github.com/servo/servo/issues/47335), [49223](https://github.com/servo/servo/issues/49223), [49322](https://github.com/servo/servo/issues/49322), [49527](https://github.com/servo/servo/issues/49527), [49528](https://github.com/servo/servo/issues/49528) and [50379](https://github.com/servo/servo/issues/50379). They come before the 57 `queue` issues in the table, each of which names a WPT that Chrome and Safari pass and stage 819 fails. For those rows, `priority_urls` counts the failures.

[Body overflow propagation](https://github.com/servo/servo/issues/45769) and [promise `then` interception](https://github.com/servo/servo/issues/35793) cover eight failing URLs each, the most in the queue.

## What needs standards work

| Servo issue | Waiting for |
|---|---|
| [50379](https://github.com/servo/servo/issues/50379) Moved style elements | [whatwg/html 13328](https://github.com/whatwg/html/issues/13328). The panic can be fixed now. |
| [40561](https://github.com/servo/servo/issues/40561) `referenceTarget` | [whatwg/html 10995](https://github.com/whatwg/html/pull/10995) |
| [43626](https://github.com/servo/servo/issues/43626), [45337](https://github.com/servo/servo/issues/45337) `getClientRects()` on split inlines | [csswg-drafts 13711](https://github.com/w3c/csswg-drafts/issues/13711) |
| [30083](https://github.com/servo/servo/issues/30083) Intrinsic size beside floats | [csswg-drafts 9120](https://github.com/w3c/csswg-drafts/issues/9120) |
| [41016](https://github.com/servo/servo/issues/41016) Shift in WebDriver | [w3c/webdriver 1322](https://github.com/w3c/webdriver/issues/1322). Stage 187 touches this. |
| [35460](https://github.com/servo/servo/issues/35460), [44623](https://github.com/servo/servo/issues/44623), [47633](https://github.com/servo/servo/issues/47633) | No specification issue found. File one first. |

The standards work behind four other issues has landed: [48791](https://github.com/servo/servo/issues/48791), [42076](https://github.com/servo/servo/issues/42076), [49624](https://github.com/servo/servo/issues/49624) and [49653](https://github.com/servo/servo/issues/49653). They can go in the main series.

### A separate directory

Use one for new patches. Of the 8,305 URLs gained by stage 819, 829 pass in no stable browser. Three features account for 639 of them:

| Feature | Gained | Passed by no stable browser |
|---|---:|---:|
| Grid Lanes | 887 | 439 |
| Ready-made counter styles | 134 | 123 |
| `line-clamp` | 96 | 77 |

These tests can change before a browser ships the feature. The CSS Working Group is [considering removing `continue`](https://github.com/w3c/csswg-drafts/issues/14930) from `line-clamp`, for example.

`.tentative` in a filename is a poor guide. CSS Typed OM has many such tests, but all three stable browsers pass 215 of the 267 URLs it gained.

Put new work in `servo/proposals`, with its own ordered `pins.json` applied after the main series. Record the specification issue, its state, the preference that gates the feature and what would move the patch into the main series or drop it. Keep its scores out of the main table.

Leave existing stages where they are. Later grid patches build on Grid Lanes, and moving those stages would change every tree hash after stage 46.

## What to speed up

Each case ran at n, 2n and 4n in its own process, on Linux at optimization level 1. The table gives the median of three samples at 4n. A second run at stage 823 stayed within 5%. Chrome’s figures are medians of three runs. The base and stage 823 agree within 15%, so these costs come from upstream.

| Case | Size | Base | Stage 823 | Chrome | Growth |
|---|---:|---:|---:|---:|---|
| Insert same-name radios in a form | 2,000 | 8,397 ms | 8,480 ms | 2 ms | Quadratic |
| Insert same-name radios without a form | 2,000 | 3,281 ms | 3,281 ms | 2 ms | Quadratic |
| Insert checkboxes in a form | 2,000 | 1,715 ms | 1,506 ms | 3 ms | Quadratic |
| Insert text inputs in a form | 2,000 | 1,550 ms | 1,421 ms | 3 ms | Quadratic |
| Read each `getElementsByName()` item | 4,000 | 1,617 ms | 1,529 ms | 1 ms | Quadratic |
| Add options to a select | 4,000 | 854 ms | 844 ms | 9 ms | Quadratic |
| Read `labels` on each input | 1,200 | 288 ms | 270 ms | 56 ms | Quadratic in both |
| Insert named slots | 2,000 | 202 ms | 198 ms | 2 ms | Nearly quadratic |
| Insert list rows with `innerHTML` | 8,000 | 136 ms | 132 ms | 7 ms | Linear |

The `formvalidity`, `radiogroups`, `siblingorder`, `defaultbutton` and `firstlegend` patches fix the first four rows. They then take between 36 and 46 ms and grow in line with size. See the [new timings](notes/form-control-validity-and-radio-groups.md).

Take the rest in this order:

1. **`getElementsByName()`** ([46665](https://github.com/servo/servo/issues/46665)). Cache the list until the tree or a `name` attribute changes. Someone is assigned upstream, so check with them first.
2. **Labels and slots** ([48256](https://github.com/servo/servo/issues/48256), [47021](https://github.com/servo/servo/issues/47021)). `labels` scans the whole tree. Each inserted slot reassigns from the root.

We found no upstream issue for the form control or radio group costs, so report them when proposing the patches.

Stage 824 landed after these measurements. It keeps live collections cached across unrelated attribute changes, which should help [36609](https://github.com/servo/servo/issues/36609). We haven’t timed it.

[`dom-scaling.html`](bench/dom-scaling.html) reproduces each case. Open it with a case name, such as `?form-radio`.

## What to test

* **Servo’s own suite.** The WPT inventory leaves out `tests/wpt/mozilla`, which upstream CI runs. Its 1,257 pages take about two and a half minutes. At stage 823 six reftests start passing, and all six did so in five repeats. The [CSS property list and two interface lists](https://github.com/servo/servo/tree/d7997db4110b8e2e0470c4d8ee2c73c67105bad5/tests/wpt/mozilla/tests) need updating before the patches can go upstream. Three media pages fail on both builds with the dummy backend.
* **Content below the screenshot.** `descriptor-ranges.html` passes on the base and fails at stage 823. The patches didn’t break it. Its failing rows sit below the 600-pixel screenshot on the base, and column layout brings them into view. Chrome also renders those rows with the unexpected font.
* **Issue cases.** At stage 823, 203 of the 396 cases visibly differ from Chrome and five more produce no image. Fonts and form controls cause many of the differences. Keep a reduced set with a reference for each. They cover changes after load, which static reftests miss.
* **Scaling.** Run `dom-scaling.html` in the focused checks and compare 4n with n. A ratio near 16 shows a quadratic path on any machine.
* **Suites that haven’t run.** The full WebGL suite, WebGPU, Servo’s unit tests, debug assertions and sanitizers. The rebase check covered only 15 WebGL pages.
* **Lost passes.** 98 URLs passed on the base and don’t at stage 819. Chrome and Safari both pass 41 of them. Multi-column breaks in flex and tables account for 19.

## Limits

The full runs used macOS arm64, and the issue cases and timings used Linux x86_64. Both used the dummy media backend. The images were compared by eye after an automatic difference check. We didn’t test sites that need a network, and we didn’t contact upstream.
