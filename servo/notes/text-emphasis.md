# Emphasis marks

`textemphasis` draws the marks set by [`text-emphasis`](https://drafts.csswg.org/css-text-decor-4/#emphasis-marks). Stylo already had the properties, behind a preference that Servo never turned on. The patch adds the experimental preference `layout_css_text_emphasis_enabled` and the layout and painting.

## Placement

Each inline box shapes its mark once, at half its font size and with the `ruby` font feature. Every typographic character then gets that mark at its center. Letter spacing after the character doesn't count. Characters in a ligature share its width equally. Spaces, control characters and most punctuation have no mark, as the specification lists.

The marks sit next to the ascent or descent of the first available font. They stay level when some characters use a fallback font. `auto` puts them under Chinese horizontal text, over other horizontal text and on the right in `vertical-rl` and `vertical-lr`. Marks stay upright in those two modes, even with sideways text.

The line height follows [the rule for ruby](https://drafts.csswg.org/css-ruby-1/#line-height), as the specification asks. A line grows only if `line-height` is less than the text and its marks need. Marks can then stick out of the first or last line of a block. Chromium adds less space than this over the first line.

A highlight that sets `color` also colors the marks that use `currentcolor`. `text-shadow` applies to the marks, except in fragments with a custom highlight.

`::first-line` can change or remove the marks of the first line, because the specification lists every text decoration property for it. Chromium ignores `text-emphasis` there.

[Ladybird's version](https://github.com/LadybirdBrowser/ladybird/commit/24c97e61d) was read for comparison. No code comes from it.

## Results

The focused pair covers 1,053 URLs: every page that mentions emphasis in its name, `css-ruby/line-spacing.html` and 900 pages picked at random from the text, inline layout, writing mode and highlight directories. Eight pages gained a pass and none lost one. Two more pages gained assertions. All ten changes repeated five times.

| Page | Passing assertions |
| --- | --- |
| `text-emphasis-computed`, `-position-computed`, `-position-valid`, `-style-computed`, `-style-computed-vertical-lr` | all |
| `text-combine-emphasis` | reference matches |
| `text-emphasis-color` and `-position` in `css-typed-om` | all |
| `css-text-decor/inheritance` | 8 to 14 of 18 |
| `marker-supported-properties` | 53 to 57 of 68 |

Most emphasis pages still fail. Their references draw the same marks with `<ruby>`, which Servo doesn't lay out, so they can't check these marks yet. The marks were compared by eye with Chromium instead, for each shape but sesame, both sides, the vertical writing modes, right-to-left text, ligatures, combining marks and wrapped lines. Chromium has older rules for two cases. It draws no mark for a space with a combining character, and it puts the marks over Chinese text.

`servo_fuzz.py --relayout`, with the emphasis properties added to its lists, found no crash in 405 pages. One page, `mixed-7013`, sometimes kept a stale layout. The build without this patch does so too, on that page without its emphasis property. A page that changes each property from script matches a fresh load exactly. A paragraph of 176,000 characters takes 0.27 seconds to load and draw with marks and 0.24 without.

## Bugs that remain

These are also in the unpatched pin.

* Servo finds no font for `﹅`, `﹆` or `、` on a Linux machine that only has Noto CJK fonts. Sesame marks, the default in vertical text, then show as empty boxes.
* Changing `text-transform` from script does not update the text.
