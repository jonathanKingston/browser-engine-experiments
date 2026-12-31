# Curves with huge coordinates

A page with a huge circle in an SVG picture ends. The pending entry `svghugecurves` fixes this. `servo_fuzz.py` found it while working on [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

```html
<svg></svg><svg height=1e8><svg><circle r=50% /></svg></svg>
```

The page stops with `called Option::unwrap() on a None value` in `edge_clipper.rs` of `tiny-skia`, which draws SVG pictures.

## Cause

A curve that goes over the edge of the picture is cut there. `tiny-skia` first solves for the place on the curve, between 0 and 1. With huge coordinates that can fail. Then `mono_cubic_closest_t` halves its steps until it is close enough, or until the place no longer changes. The steps add up to less than one half, so in theory the place always stays below 1. But after 24 steps in the same direction, rounding makes it exactly 1. The type of the result excludes 0 and 1, so the page ended there.

Now the result is moved into the range, with `new_bounded`, as `dash.rs` in the same library already does. The cut is then a ten-millionth from the end of the curve.

The entry [`svghugearcs`](svg-direct-drawing.md#huge-radii-svghugearcs) turns a huge arc into fewer curves. Those are still huge, and the page also ended with that entry.

Skia has the same search, but its result is a plain number. So it accepts 1.

## Checks

"Before" is a build with all entries up to `tablepadding`. "After" also has the next entry, `linebreakcontents`, unless the table says otherwise.

| Check | Before | After |
|---|---|---|
| [`huge-curves.html`](../bench/huge-curves.html): 68 circles from 10⁴ to 10³⁸ pixels, and 3,100 random curves | The page ends | All are drawn, also without the next entry |
| 60 million random curves, filled by the library itself in a picture of 24 by 24 pixels | 60 panic | None panics |
| The tests of the library, with a new one for a curve like this | The new one fails | All 221 pass |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 30000 | Three fail | One fails, `canvas-30200`, which hangs in the same way before |
| The same from seed 31000 | None fails | None fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |

These are the WPT pages that differ with separate processes:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | fails | passes | 8 | 10 |
| `scroll-marker-in-display-none-column-crash.html` | fails | passes | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | fails | fails | 3 | 1 |

And in one process:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | fails | passes | 9 | 8 |
| `flexbox-align-self-horiz-001-table.xhtml` | passes | fails | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | fails | passes | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | fails | passes | 12 | 12 |

A wider search drew lines, quadratic curves, ovals and cubic curves, as fills, thin lines, strokes and clips, with coordinates up to 10³⁸. It found no other panic like this one. Strokes of quadratic curves had one, which the entry `svghugeshapes` already fixes. The stroke of a huge cubic curve can take up to 2 seconds.

There are no timings, as the result of the search only changes where the page ended before.

## Upstream

`tiny-skia`'s main branch, read on 30 December 2026, has the same `unwrap()`. A search of its issues for the function finds none. There is no upstream change to use instead. Drop this when there is.
