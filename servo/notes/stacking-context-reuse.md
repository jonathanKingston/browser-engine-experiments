# Reusing the positions of plain boxes

`plainboxes` is the first part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). Any change that needs a new layout, a transform or a new stacking context also needs a new stacking context tree. To build one, Servo walked every fragment of the document. The unpatched pin does the same.

## What the walk leaves on a plain box

A box is plain if neither it nor anything inside it adds to the tree. It has no positioned box, stacking context, transform, perspective, scroll container, clip, snap area or piece of a column in it. Most boxes of a long page are plain.

For a plain box, the walk only does three things: it sets the cumulative containing block rectangle and the spatial node on each fragment inside, and it clears what an earlier walk generated for boxes that were not plain. The walk now notes which boxes are plain. The next one leaves a plain box out if it has not moved. If it has, a much smaller walk sets the two values.

## What that depends on

| Input | How a change to it is noticed |
|---|---|
| The containing block, the offset of the reference frames around it, and the spatial node | The two values on the box are compared with the new ones. |
| The position and size of the box in its parent | `BaseFragment::set_rect` marks the fragment as moved. It is the only way to change them. |
| The boxes inside | A fragment's list of children never changes. A layout that changes them makes a new fragment, for the box and for each of its ancestors, and a new fragment is not marked as plain. |
| A style that changes with a new layout | The same. |
| A style that changes without one, such as `opacity` or `will-change` | The fragments stay, so all marks become void: they hold a number that `ElementDamageSet::apply_damage` increases. This doesn't look for the ancestors of the box, which can be anonymous or out of reach of any element. |
| A layout root laid out in place | The box around it holds a placeholder, so it is not plain. |
| The elements that a view transition captures | Nothing is skipped during a transition. |
| A piece of a box in a column, which shares the children of the original and moves them | Making the piece marks the original as moved. Pieces themselves are never plain, because queries need the list of them that the walk makes. |

`Au` sums are clamped at about 17.9 million pixels. Beyond that, a box can move and still get an equal position. A box is therefore not plain if a position in it is more than a quarter of the way to that limit, which is where the bounds for hit tests stop as well.

A change of `color` or of `opacity` from 0.4 to 0.5 rebuilds no tree and keeps the marks. A change of `transform` without a new layout voids them, so the walk after it visits everything, as before.

A box whose transform cannot be inverted has no spatial nodes inside. They are cleared, so nothing there compares as equal later.

The bounds and spans for [hit tests](hit-testing.md) hold the number of their tree, so those of a skipped box are not used.

## Checks

[`stacking-reuse-check.patch`](../bench/stacking-reuse-check.patch) makes a build also do the full walk for each box that the entry leaves out, and print the box if any position, spatial node or count differs. With `PLAIN_ABORT=1` in the environment it aborts too. It is not part of the entry. It found three mistakes in earlier versions. Pieces of a box in a column counted as plain, clamped positions compared as equal, and a box that moved too far out did not stop a new box around it from counting as plain.

The final version was tested as follows.

- On the checking build, 3,600 pages of `servo_fuzz.py --relayout` (400 of each of nine kinds) and 14,356 WPT pages show no difference.
- [`stacking-reuse.html`](../bench/stacking-reuse.html) compares 200 changed layouts with fresh ones for each of 16 kinds of page. All 3,200 pass, before and after.
- `servo_fuzz.py --relayout` on normal builds fails on 6 of 3,600 pages before and 5 after. Four are the same. The others, `dom-159`, `dom-397` and `edit-282`, do not fail every time. With ten copies at once, `edit-282` fails 8 times in 100 before and 6 times after.
- WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom` differs on two pages. Repeated six times, `iframe-document-preserve.window.html` fails some of the time on both builds and `moveBefore-range-iframe-crash.html` passes every time on both. The page that the comparison counts as gained is that second one, and is not due to the entry.

## Timings

Medians in ms on 8,000 sections, from eight paired rounds on a 4-core Linux container. The interval is for `head`/`plainboxes`. The [results](../bench/compare/plainboxes) have every round.

| Change | Pin | `head` | `plainboxes` | Chromium | Ratio (95% interval) |
|---|---:|---:|---:|---:|---|
| Append a section | 11.2 | 18.1 | 7.22 | 3.45 | 2.53 (2.49–2.56) |
| Text of the first section | 9.86 | 16.4 | 5.42 | 3.6 | 3.01 (2.85–3.05) |
| Text of the last section | 9.42 | 16.5 | 5.54 | 3.65 | 3 (2.68–3.06) |
| Padding of one section | 6.92 | 13 | 3.22 | 3.7 | 3.95 (2.63–4.2) |

At 500 sections the ratios are 1.54, 1.91, 1.74 and 2.56. Peak memory rises by up to 1.6%, and the time of the first layout does not change.

[`inv-restack.html`](../bench/compare/pages/inv-restack.html) has what gains less or nothing, over 20 rounds:

| Change | `head` | `plainboxes` | Ratio (95% interval) |
|---|---:|---:|---|
| Text, with every section positioned | 20.2 | 9.88 | 2.13 (1.95–2.22) |
| Text, with a positioned box in every section | 19.6 | 16.3 | 1.19 (1.06–1.63) |
| `isolation` of one section | 12.3 | 13.2 | 0.989 (0.741–1.04) |
| `transform` of one section | 12.5 | 13.5 | 0.949 (0.707–1.13) |
| `transform` of one section and text of another | 20.3 | 21 | 0.96 (0.907–1.12) |

The last three void all marks each time. No slowdown is clear there, but the intervals leave room for a small one. The pin takes about half as long as either build for them.

Speedometer 3 does not change: the geometric mean over 32 suites is 1.008 times as fast in six rounds. Two suites looked 10% slower. Over 24 more rounds `TodoMVC-JavaScript-ES5` has a ratio of 1 (0.99–1). `TodoMVC-Preact-Complex-DOM` has 1.02 (0.994–1.05) over 60, where two runs of the same `head` binary have 0.997 (0.97–1.03).

## What is left

- Marks could become void for one part of the page only, which would help an animated `transform`.
- A box with one positioned box deep inside is walked as before, down to that box.
- The walk still looks at every child of a box that is not plain, so its time still grows with the page, more slowly.

## Boxes that are not plain

`keptcontexts` does the same for boxes that do add to the tree. Many pages have few plain boxes: in the Complex-DOM suites of Speedometer 3 a positioned box, a clip or a `z-index` is almost everywhere, and the walk took 12 to 17% of their time.

A block-level box with at least 16 boxes in it now keeps what it added: its stacking contexts, spatial nodes and clips, and the list of placeholders for boxes that belong to an ancestor. The next tree adds the same again if nothing changed. Stacking contexts are shared, so that costs one reference count for each at the top.

The fragments inside hold indices of spatial nodes and clips, so both must get the same indices as before. If fewer were added in front of the box this time, unused ones fill the space, up to 64 or the number that the box has. If more were, the box is walked.

| Input | How a change to it is noticed |
|---|---|
| The box, its style and its contents | The same fragment, which has not moved. The table above has the details. |
| The containing blocks, spatial node, clip and scroll frame around it, for each kind of positioning, and `touch-action` | They are compared with the ones from the previous tree. |
| A positioned box inside, whose containing block is further out | Its placeholder must have the same fragment and the same position. |
| A style that changes without a new layout | The number that voids the marks of plain boxes also voids these. |
| The viewport's offset for anchors, shapes from SVG, view transitions | Everything is walked. |
| Sticky boxes, snap containers and areas, columns, references to SVG shapes, scrollers with a perspective | Boxes that contain these are walked, because they also change lists outside of the tree. |
| The top layer | Its boxes are walked. |

[`kept-contexts-check.patch`](../bench/kept-contexts-check.patch) makes a build walk each kept box as well with `KEPT_CHECK=1` in the environment, and print the first difference in the nodes, clips, stacking contexts or fragments. It also keeps boxes of any size. It is not part of the entry. No difference is left in 14,132 kept boxes on 540 pages of `servo_fuzz.py --relayout`, 4,370 kept boxes in Speedometer 3 and all of `stacking-reuse.html`. One page looked different at first, because the walk does not add the unused clips, which only shifts the numbers. The check now allows for that.
