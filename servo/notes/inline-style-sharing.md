# Outdated styles after an inline style change

`inlinestylecopy` fixes an element that keeps the wrong computed style after script changes the inline style of another one. `getComputedStyle()` returned `font-kerning: auto` for an element whose inline style said `none`, and the pixels were wrong too. The value stayed wrong until something matched the element's rules again.

This is an upstream bug. The unpatched pin fails in the same way as the series, and Servo and Stylo `main` had the same code on 23 December 2026.

## Cause

1. A and B are siblings with equal inline styles. When both are matched in one pass, B can take A's computed style from the style sharing cache. The cache compares inline styles by value.
2. The shared style includes A's rule node, which points at A's declaration block. B's own block isn't used.
3. Script changes A's inline style. Servo edits the block in place, so B's rules change too, but only A is restyled.
4. B inherits a new value from its parent. It computes its style from its existing rules, which now hold A's new declarations.

A trace on the unpatched pin shows the same block in both steps:

```
share  B (own block 0x…d290) takes the style of A (own block 0x…d210), whose rule node holds 0x…d210
edit in place  A  block=0x…d210
```

No address is reused, no restyle hint is lost, and one layout thread is enough.

A first load is enough to share a style. The original report needed a new rule because its elements started with different inline styles: Servo matches every element again after `insertRule()`, but an inline change alone doesn't match rules. The new rule and the change that made the styles equal also had to land in one style update, with another update before A changed. With updates placed by hand, those orders fail every time and the others never do. In the WebDriver script a frame usually came between the first two steps, so only a few percent of runs failed.

## Fix

Stylo already has a flag on each block that says it must be copied before a change. Gecko sets it when a block enters the rule tree. Servo set it there as well but never read it.

Servo now copies a flagged block before changing it, as it already did for mutation observers. It sets the flag only when an element takes a shared style. Gecko's behavior is the same as before.

Reading the flag without moving it also fixed the bug, but nearly every styled block is in the rule tree. Changing one inline property on 1,000 elements and laying them out then took 10% to 15% longer.

## Checks

[The test page](../bench/inline-style-copy.html) covers inherited and other properties, custom properties, `!important`, removed elements, moved attributes, `::before`, shadow trees, transitions, and every way of adding or editing rules listed in the report. It has 62 checks and doesn't depend on timing. Chromium passes all of them.

| Build | Passed checks | Original script, runs with a new rule |
|---|---:|---:|
| Unpatched pin | 34 of 62 | 53 of 876 fail |
| Series through `svgimagesize` | 34 of 62 | 19 of 390 fail |
| With `inlinestylecopy` | 62 of 62 | 0 of 920 fail |

WPT results are the same before and after on 2,280 pages from `cssom`, `selectors`, `css-cascade`, `css-transitions`, `css-animations` and `css-fonts`. One assertion changed from failing to passing, in `at-font-face-font-matching.html`, which also varies between runs of one build. 200 fuzzed pages per build matched a fresh layout with and without the patch, so the fuzzer doesn't find this bug.

## Cost

Medians from release builds with one layout thread, alternating between the two. Ranges are 95% bootstrap intervals for the paired change.

| Work | Before | After | Change |
|---|---:|---:|---:|
| Change `left` on 1,000 elements, then lay out | 13.29 ms | 12.96 ms | −2.5% (−5.8 to +7.6) |
| Change `opacity` on 1,000 elements, then lay out | 8.65 ms | 8.59 ms | 0.0% (−2.3 to +4.0) |
| Insert a rule that matches nothing, 3,000 pairs of elements | 8.84 ms | 7.96 ms | −11.2% (−17.6 to −9.7) |

None of the ten [sibling restyling](../bench/sibling-restyle.md) cases is slower over 36 rounds. They ran 1% to 6% faster, but so did the case that only reads styles, so this isn't a gain from the patch. The same goes for the rule insertion.
