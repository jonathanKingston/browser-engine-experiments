# Sizes after a change of `@font-face` rules

When a script changed `@font-face` rules and then read a size, it could be the size with the old fonts. The next read was usually right.

One case stayed wrong, also on the screen. When a rule with a `unicode-range` was added after the text had been laid out, its font was never used, and usually not even loaded. That's how a stylesheet from Google Fonts works when it arrives late.

## Cause

Layout only finds out which rules changed while it updates the styles. It told script afterwards, and script marked the text for the next layout. The layout that was asked for had already finished, with old boxes.

Script also only marked the text for removed rules and for a new order. If only the order changed, it didn't do that either, as it first checked whether any rule was new or gone.

A font with a `unicode-range` is only loaded once layout finds a character that needs it. Old text wasn't laid out again, so layout never looked.

## What it does

Layout now tells script whether font matching can have changed at all. That covers removed rules, a new order, `local()` fonts that are ready at once, and rules with a `unicode-range`. Script then marks the text, as before, and lays out once more if it was about to read from this layout.

- **A new rule whose font has to be downloaded:** no extra layout, as nothing changes until the font is there.
- **The first layout of a page:** no extra layout either. It builds all boxes after the rules are known.
- **When the page is drawn:** the new layout waits for the next frame, as before.
- **A `local()` font with a `unicode-range`:** script loads it after the layout that found a character for it. It now waits until that script ends, like a downloaded font.

## Checks

"Before" is a build with all entries up to `fontqueue`.

| Check | Before | After |
|---|---|---|
| [`font-rule-changes.html`](../bench/font-rule-changes.html): sizes after adding, removing, disabling and moving rules, against the same text in new boxes | 25 of 76 differ | None differs, in three runs |
| [`fonts-during-layout.html`](../bench/fonts-during-layout.html), the page of `fontqueue` | None of 136 differs | None differs |
| `servo_fuzz.py --relayout`, 400 pages of each of 9 kinds from seed 48000 and 300 from 49000 | One fails, `mathml-49256` | The same one fails |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |
| WPT on the 5,834 pages of `html/canvas` and `svg` | | None changes for good |
| WPT on 4,622 pages of `css-fonts`, `css-font-loading`, `css-text`, `css-writing-modes` and `mathml` | | None changes for good |
| Speedometer 3, 32 suites in five rounds, geometric mean of before/after | 0.994 for a build against a copy of itself | 1.001 |

The WPT pages that differ in the full runs:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `initial_color_alpha_false.html` | passes | fails | 0 | 0 |
| `drawimage_css_image_value_view_fragment.html` | passes | fails | 0 | 0 |
| `createImageBitmap-colorSpaceConversion.html` | fails | fails | 12 | 12 |
| `scroll-marker-in-display-none-column-crash.html` | fails | passes | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | fails | passes | 4 | 6 |
| `moveBefore-iframe-crash.html` | passes | fails | 0 | 0 |
| `at-font-face-font-matching.html` | fails | fails | 12 | 12 |

The last page depends on when its fonts arrive, see [A web font that arrives during a layout](fonts-during-layout.md). In these repeats, 1 to 9 of its 107 tests fail before and 1 to 6 after.

### Time

`font-rule-changes.html?time` changes a rule on a page with 5,000 boxes, and then reads a size twice. These are medians of three runs with 15 rounds each:

| Change | First read before | After | Both reads before | After |
|---|---:|---:|---:|---:|
| A rule for another font is added | 4.2 ms | 4.1 ms | 4.3 ms | 4.2 ms |
| That rule is removed | 4.9 ms | 54.0 ms | 53.4 ms | 54.0 ms |
| A rule for the font of the text is added, which has to be downloaded | 3.8 ms | 3.5 ms | 3.8 ms | 3.6 ms |
| That rule is removed | 5.8 ms | 54.9 ms | 55.9 ms | 55.0 ms |

So the second layout isn't new. It only happens before the first read instead of after it. All text is laid out again, also when a rule that no text uses is removed, as before.

## Upstream

Servo's main branch has the same fault for rules that are removed or change their order. It has no fonts that wait for a `unicode-range`, so the case that was wrong on the screen comes from an earlier patch of this series.
