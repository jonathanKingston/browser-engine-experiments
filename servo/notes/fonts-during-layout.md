# A web font that arrives during a layout

When a web font arrived while layout was running, that layout used the fallback font for some of the text and the new font for the rest. A script that forced the layout could read sizes that don't fit together. They stayed like that until the script ended.

## Cause

The thread that fetches a font also made it available to layout, at once. The message for the script thread, which lays out the page again, can only be handled after the script.

Even between two layouts of one script this is wrong. The second one only builds the changed boxes again, so they got the new font next to others with the fallback.

## What it does

The fetching thread now leaves the font in the list of finished loads, which it already had. The script thread takes that list when it handles the message. It then makes the fonts available and marks the text for a new layout in the same step. So until a script ends, all text keeps the fallback font.

- **The rule goes away while its font waits:** the font isn't used.
- **The clean-up of unused fonts:** it keeps the data of waiting fonts. A rule can have the same URL as one that was just removed.
- **`local()` fonts that don't need a download first:** they are still available at once. They load on the script thread, before layout begins.
- **`foreignObject` images:** these wait for their fonts, and take the same list.
- **Fonts that script loads with `FontFace`:** nothing changes, as they were already added on the script thread.
- **Several fonts that arrive together:** the text is only marked once for all of them.

## Checks

| Check | Before | After |
|---|---|---|
| [`fonts-during-layout.html`](../bench/fonts-during-layout.html): fonts that arrive while a script lays out 1,500 boxes again and again, in three runs | 30 or 31 of 136 differ | None differs |
| `servo_fuzz.py --relayout`, 400 pages of each of 9 kinds from seed 48000 and 300 from 49000 | One fails, `mathml-49256` | The same one fails |
| WPT on the usual 14,356 pages, with separate processes | | Two pages now fail each time |
| WPT on the 5,834 pages of `html/canvas` and `svg` | | One page now passes each time, and one fails |
| WPT on 4,622 pages of `css-fonts`, `css-font-loading`, `css-text`, `css-writing-modes` and `mathml` | | One page fails more of its tests |
| Speedometer 3, 32 suites in five rounds, geometric mean of before/after | 0.997 for a build against a copy of itself | 0.986 |

The four slowest suites of these are level in 20 more rounds: `TodoMVC-Preact-Complex-DOM` 1.014, `TodoMVC-React` 1.018, `Editor-CodeMirror` 1.020 and `TodoMVC-WebComponents` 1.063. The copy is between 0.955 and 1.013.

"Before" is a build with all entries up to `dashreach`.

`caption-orthogonal-margin-in-table-block-axis.html` was how this was found. It failed in 4 of 25 runs before, and in none of 25 after.

### Pages that depended on when the font arrives

These four WPT pages measure sizes in Ahem in a script that runs while the page is still loading, and don't wait for the font. They got the font if it arrived in time, during that script. Now they always get the fallback font.

| Page | Failures in 12 repeats before | After |
|---|---:|---:|
| `SVGLength-px-with-context.html` | 12 | 0 |
| `textpath-textlength-text-anchor-003.tentative.svg` | 2 | 12 |
| `position-absolute-in-inline-vertical-lr.html` | 0 | 12 |
| `position-absolute-in-inline-vertical-writing-modes.html` | 0 | 12 |

Copies of the last three show that nothing else changed. If they wait for the font, both builds pass all tests. If the font never loads, both fail the same ones.

Edge 161 on Windows has the same results in a [run on wpt.fyi](https://wpt.fyi/results/?run_id=5083965380362240) of 31 December 2026: it passes the first page and fails the same 3 of 16 and 6 of 24 tests of the other two, and the one on the text path. All nine are about the bottom edge. In the fallback font, the lines break in other places, and the last fragment of the inline box ends before the first one starts, by 53 pixels in Servo. The containing block can't have a negative height, but these tests expect the edge of the last fragment.

`at-font-face-font-matching.html` starts each test once the first of two fonts is used, and it can only pass with both. It fails before and after. Of its 107 tests, 1 to 3 failed in the 12 repeats before, and 2 to 6 after. With a simpler server it was the other way around: 8 to 14 before, and 1 to 3 after, in eight runs each. If the page waits for both fonts, the same number fails in each of eight runs on both builds, which is one.

The other pages that differ in the full runs:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | passes | fails | 12 | 12 |
| `flexbox-align-self-baseline-horiz-001a.xhtml` | passes | fails | 0 | 0 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | fails | passes | 0 | 0 |
| `flexbox-align-self-horiz-001-table.xhtml` | fails | passes | 0 | 0 |
| `grid-container-baseline-first-item-in-grid-order.html` | fails | passes | 0 | 0 |
| `scroll-marker-in-display-none-column-crash.html` | passes | fails | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | passes | fails | 4 | 1 |
| `mo-lspace-rspace-with-positive-scriptlevel.html` | fails | passes | 4 | 0 |

`mo-lspace-rspace-with-positive-scriptlevel.html` also measures its font while the page loads. See [Web font races](web-font-races.md).

## Changed rules

Sizes could also be old after a script changed `@font-face` rules. The next entry, `fontrules`, [fixes that](font-rule-changes.md).

## Upstream

Servo's main branch also makes the font available on the fetching thread, and so does the revision these patches are for.
