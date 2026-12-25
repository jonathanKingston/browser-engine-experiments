# Six MathML box and paint fixes

Five entries fix the items of [issue 206](https://github.com/jonathanKingston/browser-engine-experiments/issues/206), and `mathlinegap` fixes the third item of [issue 117](https://github.com/jonathanKingston/browser-engine-experiments/issues/117). Both issues were traced through the source without a build. This note has what the builds show.

The entries were first built on the series through `quirksbodyscroll`, on Linux x86-64. `mathlinegap` was then [corrected on macOS](#the-correction-on-macos), and the saved comparison is from that build, on the series through `timerclear`. The patches also apply at stage 1756, with a new flag bit for `mathunfloated`, but haven't been built there. The pin without patches has no MathML layout, so none of the faults exists there: the page below stops at its first MathML element.

## What was wrong

| Entry | Fault on `quirksbodyscroll` | After |
|---|---|---|
| `mathunfloated` | A floated `<span>` in `<mtext>` paints its background and no text. A floated `inline-block` of 120 by 50 px is 23 by 33 px | Text is painted. The box is 120 by 50 px |
| `maththinrule` | With `linethickness="0.3px"` the bar is painted at 3 of 10 offsets a tenth of a pixel apart | Painted at all 10, one device pixel thick |
| `mathspacecontainer` | `<mspace height="50cqh">` in a 200 px container is 100 px tall with its baseline 300 px down, half of the 600 px viewport | The baseline is 100 px down, and follows the container when it changes |
| `mathwidefraction` | A 50 px `<mfrac>` with `overflow: auto` around a 150 px numerator has a `scrollWidth` of 152 px and scrolls 50 px of nothing into view | 102 px. Scrolling stops at the end of the numerator |
| `mathradicalalign` | `align-content: end` on a tall `<msqrt>` moves the base and leaves the surd and overbar at the top | They move together |
| `mathlinegap` | `<math>` is 40 px tall, and 48 px with `font-family: 'DejaVu Math TeX Gyre', math`. An HTML `<div style="font-family: math">` is 40 px where `math, serif` gives 44 px | Both formulas are 40 px and both blocks 44 px |

## How each is fixed

**`mathunfloated`.** A child of a math box stays in flow when it has `float`. CSS has already made its computed display block-level by then. The box was built as inline-level, while painting and sizing asked the computed display what it was and got "a block". The line that held it skipped its text, and its `width` and `height` were read as those of an inline box. A flag on the box now says the float didn't apply, and the two checks, for an inline box and for an atomic inline, read the display the element had before the float. A floated `<div>` becomes an inline box here, as a floated `<span>` does. That is the series' existing choice for these boxes and the entry keeps it.

**`maththinrule`.** The bar is a rectangle, and WebRender rounds each edge to a device pixel. Both edges of a thin bar often round to the same one. A rule thinner than a device pixel is now painted one device pixel thick about its middle, which is how CSS [snaps a border's width](https://drafts.csswg.org/css-values-4/#snap-as-a-line-width). Layout keeps the thickness that was asked for, and a thickness of zero still paints nothing. The same code paints a radical's overbar.

**`mathspacecontainer`.** The `height` attribute reaches the box twice. A presentational hint makes it the CSS height, added to `depth`, and the style system resolves that against the query container. Layout resolved it a second time for the ascent, with no container, so `cqh` fell back to the viewport. Layout now passes the element, and the length is found as the style finds it. The ascent is stored on the box, so it is computed again when a restyle keeps the box. That covers a container that changes size, because the hinted CSS height changes with it.

One case is left. If author CSS overrides the hinted `height` and the attribute uses container units, a change of the container changes no style, nothing is repaired and the old ascent stays. `<mspace height="10cqh" style="height: 60px">` shows it.

The same function resolves the lengths of `<mpadded>`, `linethickness` and the operator attributes. Those are stored when the box is built and nothing computes them again, so `<mpadded height="50cqh">` still uses the viewport after its first layout. This entry doesn't change that. It needs the same repair for math boxes and belongs in its own entry. That entry is `mathcontainerlengths`, which also covers the `<mspace>` case above ([notes](math-container-lengths.md)).

**`mathwidefraction`.** A fraction or a limit centers its content even when the content is wider than the box, so the content starts before the box. The line that holds the content was made as wide as the content and started at the box's edge. It reached past the content by as much as the content started early. The line now ends where the content ends.

**`mathradicalalign`.** `align-content` moves the content of a block by an offset. The offset was added to a fraction's bar and not to the two rectangles that place a radical's surd and overbar.

**`mathlinegap`.** Stage 492, `mathmlleading`, left the font's optional line gap out of `line-height: normal` when the computed family list was exactly the one generic `math`. That is the default inside `<math>`, but it is a property of the spelling. The rule now goes by the element. An inline formatting context or an inline box that belongs to a MathML element sets a flag, the inline boxes inside it inherit the flag, and `line-height: normal` leaves the gap out where the flag is set. The `display` of the element makes no difference. A `<span>` inside `<mtext>` is covered. An HTML `inline-block` inside `<mtext>` starts its own lines and is not, so it keeps the gap as it does outside a formula.

The rule itself is unchanged, so there is no new difference from a specification and no new preference. css-inline lets `normal` choose a height from the font's metrics and doesn't require the gap.

## The correction on macOS

The first `mathlinegap` tested for `display: math` in place of the element. It passed on Linux, and in the overnight run on macOS arm64 it lost `mathml/presentation-markup/mrow/legacy-mrow-like-elements-002.html`. That page has an `<annotation-xml>` with `display: inline-block`. It isn't a math box, so its line got the gap back and grew from 53.8 to 55.8 px. The reference has no such line, because the HTML parser moves its `<span>` out of `<mrow>` into the paragraph. Why Linux passes wasn't traced.

The same happened to `<math>` with `display: block`, `flow-root` or `inline`, to `<mtext>` with `inline-block` or `inline-flex`, and to text directly in `<mtd>`. All of them had left the gap out before the entry.

Each build ran the page six times, on the series through `timerclear`:

| Build | Passes |
|---|---:|
| `timerclear` | 6 |
| The five entries through `mathspacecontainer` | 6 |
| With the first `mathlinegap` | 0 |
| With the corrected `mathlinegap` | 6 |

## The page

[`mathml-boxes.html`](../bench/mathml-boxes.html) checks itself where script can see the fault, and shows the two paint faults for a screenshot. It runs its checks three times: on first layout, after the container shrinks, and after attributes and styles change. It also sets and removes `float` from script. Each value is compared with a box that never had the fault, such as an `<mspace>` with the same height in pixels.

| Build | Checks that differ, of 34 |
|---|---:|
| `quirksbodyscroll` | 25 |
| `mathunfloated` | 21 |
| `maththinrule` | 21 |
| `mathradicalalign` | 21 |
| `mathwidefraction` | 15 |
| `mathspacecontainer` | 9 |
| `mathlinegap` | 0 |

These counts are from Linux, with the page as it was then. It has since gained checks for MathML elements with another `display`, set in the page and from script, and for HTML inside a formula. On macOS arm64:

| Build | Checks that differ, of 118 |
|---|---:|
| `timerclear` | 55 |
| `mathspacecontainer` | 24 |
| The first `mathlinegap` | 43 |
| The corrected `mathlinegap` | 0 |

`maththinrule` and `mathradicalalign` change only what is painted. In a screenshot of the page, the row of ten fractions has three bars before and ten after, and the surds of the tall `<msqrt>` and `<mroot>` sit at the top before and beside their bases after.

## WPT

The saved comparison has the 2,493 pages below on macOS arm64, `timerclear` against the six entries. 2,185 pages pass before and 2,187 after, and nothing is lost. The two pages gained are the two described below, which change from run to run, so neither counts as a gain.

The first measurement, on Linux with the first `mathlinegap`:

| Pages | `quirksbodyscroll` | `mathlinegap`, with all six entries | Assertions that changed |
|---|---:|---:|---:|
| `mathml`, 635 pages | 617 | 617 | 1 of 5,313 |
| `css/css-inline`, `css/CSS2/floats`, `floats-clear`, `linebox` and `css/css-contain/container-queries`, 1,048 pages | 870 | 870 | 0 of 2,750 |
| The 810 table pages | 775 | 775 | 1 of 2,170 |

The one row is in `css/css-tables/caption-orthogonal-margin-in-table-block-axis.html`, which went from pass to fail. It isn't a loss. The page measures two tables one after the other while Ahem is still loading, and expects widths that differ by 80 px. With the font in neither or in both the difference is 80 px on every build. The failing run reports 76 px: 136 px for the first table in the fallback font, and 60 px for the second in Ahem, 4 px wider than the 56 px it has in the fallback. So the font arrived between the two measurements. Which builds see that is fixed for each binary and doesn't follow the patches: in seven or more runs each, `quirksbodyscroll` passes all, `mathwidefraction` fails all, `mathspacecontainer`, which contains it, passes all, and `mathlinegap` fails all. None of the entries touches tables or font loading.

That comparison also had one assertion of `mathml/presentation-markup/operators/mo-lspace-rspace-with-positive-scriptlevel.html` going from fail to pass. It isn't a gain. The page passes now and then on both builds: alone, once in four runs on `quirksbodyscroll` and never in four on `mathlinegap`, and among the 635 pages it failed on the first build with all six and passed twice on the reformatted one, which differs only in line breaks.

The patches were reformatted after the first measurement, with no other change, and the build with all six was measured again. The table is from that second build.

## Changes from script

`scripts/servo_fuzz.py --relayout --kinds mathml layout mixed --count 150` compares each page after its script changes with a layout from scratch. All 450 pages agree on both builds, which had the first `mathlinegap`. The corrected one was fuzzed on macOS together with [`movechildren`](move-invalidation.md#changes-from-script).
