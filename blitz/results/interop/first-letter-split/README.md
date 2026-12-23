# What can be separated from Blitz #1740?

**The text offset fix can stand alone.** Leave the pseudo node, basic styling and initial split with [@bahadirdogru’s #1740](https://github.com/DioxusLabs/blitz/pull/1740). Offer the Unicode and line-break cases as a follow-up when that work is rebased. Keep inline image painting with the work that loads images for the pseudo.

Of the URL gains in #1740’s posted WPT results, 376 qualify under our two-browser filter. All 376 also occur among the [386 gains for 0023](../replay/changes.csv). That compares names only. [Their WPT pin](https://github.com/DioxusLabs/blitz/blob/b57e836cca59a8ee0039a17340bec282e444cf0a/wpt/WPT_COMMIT) differs from [ours](../../../pins.json), and Blitz has since [changed inline layout and added text offset mapping](https://github.com/DioxusLabs/blitz/pull/1693). The paired runs below use [Blitz f2062883](https://github.com/DioxusLabs/blitz/commit/f2062883f201ee434245fd75564cfbe7f25a4a79) with WPT `c154e12b` and Vello CPU. The [port](../first-letter.patch) adapts #1740 to that checkout. Its results belong to the adaptation.

## One independent change

[Keep one source range for adjacent fragments](parley-web-fragments.patch) applies directly to Blitz main at the tested commit. It touches the offset map and its integration test. A caller can push the leading space, styled letter and suffix with a single node ID. Previously the lookup found one of several entries and lost part of the range. The fix resumes at the prior end marker, preserving source byte positions. It assumes consecutive fragments. [#1989](https://github.com/DioxusLabs/blitz/pull/1989) addresses a different problem inside case conversion of a single span.

The regression test uses `InlineBuilder` to collapse the space in `" ﬀoo"` and uppercase just the ligature. On main, `layout_range` returned `2..4` for `FFoo` instead of `0..4`. With the patch, all 42 tests in `cargo test -p parley_web` passed, including both directions of the offset mapping. Package formatting and Clippy with `--all-targets -- -D warnings` passed.

On 1,380 targeted background, first-letter, text transform and selection URLs, main and the isolated patch each had 740 passes, 635 failures, one timeout and four skips. All 3,304 named results were unchanged. This fixes the builder contract. Main ordinarily pushes a node’s text in one call, so the integration test supplies the direct evidence.

## Follow-up after the port

The [selection diff](after-port.patch) requires the local port and the offset patch. It leaves the port’s pseudo lifecycle intact. It replaces the per-string splitter with grapheme selection in `InlineBuilder`, where the white space mode and inline boundaries are available. Recheck these cases after #1740 changes and drop any it already handles.

| Build on the same 895 URLs | Passing URLs | Passing named assertions |
|---|---:|---:|
| Main | 291 | 351 |
| Local port of #1740 | 667 | 388 |
| Port plus offset fix | 667 | 388 |
| Port plus offset fix and selection diff | 674 | 396 |
| Separate comparison with 0022 and full 0023 on main | 679 | 396 |

The selection diff gains seven URLs and loses none against the port. Six cover currency symbols, flag emoji, two Hindi cases, trailing punctuation and intervening spaces. The spacing test rises from 35 to 43 of 43 assertions. The seventh restores the port’s lost pass for a preserved newline. Two background-image regressions and one font-synthesis regression remain in this experiment. The [full combination](../replay/README.md) fixes those three and gains two other font URLs. See the [individual changes](changes.csv), where instance zero denotes the URL.

## Why image painting should wait

Applying just the three `blitz-paint` files from [0023](../../../patches/0023-first-letter.patch) to main caused one loss and no gains on the 1,380 URLs. In [background-image-first-letter.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-backgrounds/background-image-first-letter.html) both baseline renders omitted the cat. The extracted painter changed only the reference span. Its PNG matches both sides of the full fix byte for byte. Coordinate image loading and painting, and check the adjacent [inline background](https://github.com/DioxusLabs/blitz/pull/1352) and [box geometry](https://github.com/DioxusLabs/blitz/pull/1018) changes before moving the painter.

## Scope and application

The [URL inventory](urls.csv.gz) records the passing products and outcomes. Blank cells are outside that build’s selection. The two samples overlap on 457 URLs. Every URL passed in full in at least two of Chrome, Firefox, Ladybird and Servo. Every changed named assertion also qualified by name and occurrence under the [replay rules](../replay/README.md#selection).

For the standalone check, apply only `parley-web-fragments.patch` on a clean checkout. For the follow-up experiment apply `../first-letter.patch`, then `parley-web-fragments.patch`, then `after-port.patch`. The standalone tree is `c11ca5665b3508d115c2df8b480548f9948acb68`. The port with offsets is `c25592de241523a6f6a9ab7b3fe48ca512042bfa`, followed by `8621ea5752a205508b41a789644eb17258a9aa83` with the selection change. These are alternative experiments. The existing 0023 already includes the implementation of both changes.
