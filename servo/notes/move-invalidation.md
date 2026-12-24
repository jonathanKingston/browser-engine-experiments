# Styles after `moveBefore()`

`movechildren` makes `moveBefore()` restyle what depends on the child lists of the two parents. It also removes the only thing that kept `hasdependencies` out of the series.

## What was wrong

Inserting or removing a child runs `children_changed`, which restyles the elements whose selectors depend on the child list. A move leaves that method out on purpose, because element types attach other work to it, such as running a script. Nothing restyled for the move in its place. Only the moved element and its descendants, and the old parent itself, were marked.

After a move, these kept their old result until something else restyled them:

* `:has()` on the new parent, its ancestors and its siblings
* `:empty` on the new parent
* `:nth-child()`, `:last-child`, `:only-child` and the `of-type` forms on siblings in both parents
* `+` and `~` on siblings in both parents

The pin has the same gap in its source, and so did Servo's main branch on 24 December 2026. Neither was built to check.

## How `hasdependencies` showed it

`hasdependencies` starts a `:has()` update only from a change that a `:has()` argument mentions. With it, `dom/nodes/moveBefore/focus-within.html` and `fire-focusin-focusout.html` failed. Each moves a focused button into a section that `:has(button)` hides.

Without it the pages passed by accident. The new parent starts to match `:focus-within`, and any change to it started the update. A button without focus was already missed. The entry is right to ignore `:focus-within` there. It has no fault of its own, and its patch is unchanged. It is now built on `movechildren`.

The first guess was that a move was taken for a change of text only. It isn't: the new parent wasn't reported at all.

Each build ran both pages six times, on macOS arm64:

| Build | Passes, of 12 |
|---|---:|
| `timerclear` | 12 |
| `timerclear` with `hasdependencies` alone | 0 |
| `movechildren` | 12 |
| `movechildren` with `hasdependencies` | 12 |

## The fix

After the child is unlinked, the old parent goes through the same selector step as for a removal. After it is linked again, the new parent goes through the step for an insertion. For a shadow root the step runs on its host. The rest of `children_changed` still doesn't run.

## The page

[`move-invalidation.html`](../bench/move-invalidation.html) compares each style after a move with the style of a fresh copy. It has 23 fixed cases, a move of text, two shadow trees, and random trees moved several times. Add `?insert` to use `insertBefore()`, which passes on `timerclear`. The random column is from `?seed=7&rounds=1500`.

| Build | Fixed cases that are stale | Random trees with a stale style, of 1,500 |
|---|---:|---:|
| `timerclear` | 20 | 524 |
| `timerclear` with `hasdependencies` alone | 21 | 527 |
| `movechildren` | 0 | 0 |
| `movechildren` with `hasdependencies` | 0 | 0 |

[`has-invalidation.html`](../bench/has-invalidation.html) passes its 19 cases on all four.

## WPT

Both comparisons are from macOS arm64, on the series through `timerclear`, stage 1605. The series has since grown to stage 1756. The entries apply there, `hasdependencies` with new context lines only, but haven't been built there.

| Entry | Pages | Pass before | Pass after | Assertions that changed |
|---|---:|---:|---:|---:|
| `movechildren` | 1,422 | 1,137 | 1,138 | 7 gained |
| `hasdependencies` | 2,225 | 1,743 | 1,743 | 0 |

The first covers `dom/nodes/moveBefore`, `css/selectors`, `css/css-values/tree-counting` and `shadow-dom`. All seven gains are in `moveBefore-child-list-selector-invalidation.html`. The second has the pages of the entry's earlier comparison and all of `dom/nodes/moveBefore`.

## Changes from script

`scripts/servo_fuzz.py --relayout` compares a page after its script with a layout from scratch. For this run its steps that insert an element already in the page used `moveBefore()`. 100 pages each of the kinds `layout`, `mathml`, `dom` and `mixed` ran on `timerclear` and on a build with `movechildren`, `hasdependencies` and the six MathML entries. Three pages were stale before and one after, the same in three repeats. That one, `layout-57`, is 2 px too short on both builds, and wasn't traced.

## Not fixed

A live `childNodes` list keeps its place after a move and can return the wrong nodes. After `const list = a.childNodes; list[1]; c.moveBefore(list[0], null)`, `list[0]` is still the node that left. The list probably misses the move for the same reason, because it hears of changes through `children_changed`. That needs its own entry.
