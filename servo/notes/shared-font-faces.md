# `@font-face` rules with the same file

Two `@font-face` rules can use one file and still differ in their other descriptors. Servo cached fonts by file and requested style, not by rule, so such rules shared one font. The rule that was used first decided how all of them looked. `sharedfont` fixes this.

## What was mixed up

| Descriptor or rule | Effect |
|---|---|
| `font-feature-settings` | Features of the other rule |
| `font-variation-settings` | Axis values of the other rule |
| `font-style` | Slant limits of the other rule, and a missing or extra fake italic |
| `font-weight` | A missing or extra fake bold |
| `@font-feature-values` | Values for the other rule's family |

Page text, canvas text, workers with an `OffscreenCanvas`, `url()` and `local()` were all affected. A `local()` rule could also get the look of the installed font itself. Fonts from an `ArrayBuffer` were not, because each has its own identifier.

`unicode-range` and `@font-palette-values` were already right. Servo ignores `size-adjust`, the metric overrides and the `font-language-override` descriptor, so there was nothing to mix up.

A second bug had the same cause. A family dropped a rule if an earlier one had the same file, weight, width, style and range. A rule added later from script then had no effect.

## How it works

The cache key now also has the feature and variation settings, and the weight and style ranges with whether the rule sets them. The weight only counts for bold text, and the style only if the face or the text is not normal, because they change nothing else. Rules that agree on these still share a font, even in different families, because text is not shaped across different fonts. That keeps Arabic joining right in `css/css-text/text-encoding/shaping-join-002.html`. The bytes of the file are shared in all cases.

`@font-feature-values` depends only on the family, so it is not in the key. Layout looks for the first family in the style that has the font for the character. If one piece of text uses two such families that share a font, the first one decides.

## Checks

- [`shared-font-faces.html`](../bench/shared-font-faces.html) passes all 64 checks in Chromium and in the patched build, also in multiprocess mode. Unpatched Servo and the stage before fail the same 23.
- 800 random changes to rules that share files all looked the same as a new document with the same rules. The stage before went wrong in 16 of 150.
- For an earlier version of the patch and 200 rules with different features and one file, layout and restyling are not slower. This was measured before the weight and style were left out of the key where they change nothing, which can only lower the number of fonts. Peak memory grew from 376 to 388 MB, for 200 fonts instead of one at each size. Pages without such rules did not change measurably.

WPT ran twice on each build, over 5,538 pages for fonts, font loading, text, writing modes and canvas text:

| Page | Before | After |
|---|---|---|
| `css/css-fonts/alternates-order.html` | Failed | Passes |
| `css/css-fonts/font-feature-resolution-001.html` | Failed | Passes |
| `css/css-fonts/font-feature-resolution-002.html` | Failed | Passes |

`css/css-fonts/font-feature-settings-descriptor-01.html` passed in all of these runs, but it failed now and then before. That is a race. Layout can run after the first rule is added and before the second, and then the wrong rule made the font.

No other page changed, except `css/css-fonts/variations/at-font-face-font-matching.html`. It stops waiting as soon as any of its fonts has loaded, so its results vary from run to run. Two of its assertions failed in one run before, and two others in one run after. The saved comparison is from the first pair and shows the last two as losses. In 20 more runs of each build alone, it passed 97.85 of 107 assertions on average before and 97.80 after, with standard deviations of 1.35 and 1.74. The same seven failed every time.

## Limits

- Arabic letters no longer join across two elements if their rules share a file but have different `font-feature-settings`. They joined before only because the second rule's settings were ignored. Chromium joins them. Servo already breaks joining between elements when `font-feature-settings`, `font-kerning` or `font-variant-ligatures` differ as properties, so this needs shaping across fonts, not a change to the cache. Rules that differ only in `unicode-range`, `font-weight` or nothing still join in normal text.
- Faces that script makes with `new FontFace()` still ignore `featureSettings`, `variationSettings` and the slant limits. Servo does not pass those descriptors on.
- macOS and Windows are not tested.
