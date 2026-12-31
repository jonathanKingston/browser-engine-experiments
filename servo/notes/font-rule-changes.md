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

The extra layout comes last, after all results of the first one are applied. In an earlier version it came before that. When a script changed the rules and the height of an `<iframe>` at once, the frame then got the size with the old font last, and could keep it.

## Checks

"Before" is a build with all entries up to `fontqueue`. "After" is this entry, except in the two rows that say "earlier version".

| Check | Before | After |
|---|---|---|
| [`font-rule-changes.html`](../bench/font-rule-changes.html): sizes, frames and scroll positions after adding, removing, disabling and moving rules, against the same text in new boxes | 33 of 129 differ | None differs, in three runs. With the earlier version, 6 differ. |
| [`fonts-during-layout.html`](../bench/fonts-during-layout.html), the page of `fontqueue` | None of 136 differs | None differs |
| `servo_fuzz.py --relayout`, 400 pages of each of 9 kinds from seed 48000 and 300 from 49000 | One fails, `mathml-49256` | The same one fails |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |
| WPT on 4,622 pages of `css-fonts`, `css-font-loading`, `css-text`, `css-writing-modes` and `mathml` | | None changes for good |
| WPT on the 169 pages of `the-iframe-element` | | None changes for good |
| WPT on the 5,834 pages of `html/canvas` and `svg`, earlier version | | None changes for good |
| Speedometer 3, 32 suites in five rounds, geometric mean of before/after, earlier version | 0.994 for a build against a copy of itself | 1.001 |

The WPT pages that differ in the full runs:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-baseline-horiz-001a.xhtml` | fails | passes | 0 | 0 |
| `flexbox-align-self-horiz-001-table.xhtml` | passes | fails | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | passes | fails | 0 | 0 |
| `scroll-marker-in-display-none-column-crash.html` | fails | passes | 12 | 12 |
| `event-listener-not-fully-active-navigated.html` | fails | passes | 4 | 2 |
| `iframe-loading-lazy-reload-location-reload.html` | fails | passes | 2 | 1 |
| `iframe-loading-lazy-reload-navigation-reload.html` | fails | passes | 3 | 1 |
| `srcdoc-lifecycle-crash-crbug-1472607.https.html` | passes | fails | 8 | 7 |
| `at-font-face-font-matching.html` | fails | fails | 12 | 12 |
| `initial_color_alpha_false.html`, earlier version | passes | fails | 0 | 0 |
| `drawimage_css_image_value_view_fragment.html`, earlier version | passes | fails | 0 | 0 |
| `createImageBitmap-colorSpaceConversion.html`, earlier version | fails | fails | 12 | 12 |

`at-font-face-font-matching.html` depends on when its fonts arrive, see [A web font that arrives during a layout](fonts-during-layout.md). In these repeats, 3 to 10 of its 107 tests fail before and 4 to 9 after.

### Time

`font-rule-changes.html?time` changes a rule on a page with 5,000 boxes, and then reads a size twice. These are medians of three runs with 15 rounds each:

| Change | First read before | After | Both reads before | After |
|---|---:|---:|---:|---:|
| A rule for another font is added | 3.8 ms | 3.8 ms | 3.8 ms | 3.9 ms |
| That rule is removed | 4.6 ms | 49.9 ms | 50.1 ms | 49.9 ms |
| A rule for the font of the text is added, which has to be downloaded | 3.4 ms | 3.3 ms | 3.4 ms | 3.4 ms |
| That rule is removed | 5.4 ms | 50.6 ms | 51.0 ms | 50.7 ms |

So the second layout isn't new. It only happens before the first read instead of after it. All text is laid out again, also when a rule that no text uses is removed, as before.

## Upstream

Servo's main branch has the same fault for rules that are removed or change their order. It has no fonts that wait for a `unicode-range`, so the case that was wrong on the screen comes from an earlier patch of this series.
