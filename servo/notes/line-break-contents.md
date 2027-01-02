# Line breaks that change their contents

The `content` of a `<br>` or `<wbr>` changes, and it keeps its old kind of box. The pending entry `linebreakcontents` fixes this. `servo_fuzz.py` found it while working on [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

```html
<br id=b style="display: inline-block; content: 'x'">
<script>
b.offsetWidth;
b.style.content = "normal"; // A line break again. It stayed an inline block.
</script>
```

Like in other engines, `display`, `float` and `writing-mode` only affect a line break that `content` makes an ordinary element. This is from the entry `brfloat`. It made the kind of box depend on `content`, but a change of `content` didn't build the box again.

## What it depends on

| The box of a line break depends on | How a change is noticed |
|---|---|
| `display`, `float`, `position` and `writing-mode` | They build the box again, as before. |
| Whether `content` is `normal` | New: a change from or to `normal` builds the box of any element again. |
| Whether the element is a `<br>` or `<wbr>` | An element never changes its name. |

Other values of `content` on elements all give the same kind of box, so going from one to another needs nothing.

There is a second part. When only one box needs to be built again, layout tries to do that in place. For floats, inline blocks and items of a flex container it kept the kind of the old box. So line breaks now leave this to the box around them.

## Checks

"Before" is a build with all entries up to `tablepadding`. "After" also has the entry before this one, `svghugecurves`.

| Check | Before | After |
|---|---|---|
| [`line-break-contents.html`](../bench/line-break-contents.html): 6 values of `content`, changed to each other on 3 elements with 19 styles in 4 places, against a fresh layout | 689 of 6,840 differ | None differs |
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

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 1.007, and 1.012 for a build against a copy of itself. The lowest suites are `TodoMVC-JavaScript-ES5` at 0.908 and `TodoMVC-WebComponents-Complex-DOM` at 0.926. The copy has four between 0.934 and 0.948. A build that counts changes from or to `content: normal` found none in any suite. The [results](../bench/compare/linebreakcontents) have every round.

## Upstream

`brfloat` is from this series. The pin (`158dd1a9`) lets `display` affect every line break, whatever its `content`, so it doesn't have this fault. Keep this with `brfloat`.
