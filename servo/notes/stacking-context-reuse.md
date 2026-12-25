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
| A query that sets the cumulative rectangles without a walk | It sets them for the contents as well, from the same rectangles. |

`Au` sums are clamped at about 17.9 million pixels. Beyond that, a box can move and still get an equal position. A box is therefore not plain if a position in it is more than a quarter of the way to that limit, which is where the bounds for hit tests stop as well.

A change of `color` or of `opacity` from 0.4 to 0.5 rebuilds no tree and keeps the marks. A change of `transform` without a new layout voids them, so the walk after it visits everything, as before.

A box whose transform cannot be inverted has no spatial nodes inside. They are cleared, so nothing there compares as equal later.

The bounds and spans for [hit tests](hit-testing.md) hold the number of their tree, so those of a skipped box are not used.

## Checks

[`stacking-reuse-check.patch`](../bench/stacking-reuse-check.patch) makes a build also do the full walk for each box that the entry leaves out, and print the box if any position, spatial node or count differs. With `PLAIN_ABORT=1` in the environment it aborts too. It is not part of the entry. It found three mistakes in earlier versions. Pieces of a box in a column counted as plain, clamped positions compared as equal, and a box that moved too far out did not stop a new box around it from counting as plain.
