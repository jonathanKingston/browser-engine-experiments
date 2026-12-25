# MathML attribute lengths in container units

`mathcontainerlengths` is for [issue 561](https://github.com/jonathanKingston/browser-engine-experiments/issues/561). It was built on the series through `hyphensproperty`, on Linux x86-64. The pin without patches has no MathML layout, so the fault is the series' own.

## What was wrong

A math box resolves these attributes once, when it is built:

| Element | Attributes |
|---|---|
| `<mpadded>` | `height`, `depth`, `lspace`, `voffset` |
| `<mfrac>` | `linethickness` |
| `<mo>` | `lspace`, `rspace`, `minsize`, `maxsize` |
| `<mspace>` | `height`, for the ascent |

Styles that depend on a query container are found in rounds. The first round styles and lays out the page with no container sizes, so `cqw` and `cqh` use the viewport. Each later round gives the containers their sizes and restyles what is inside them. A box is built again or repaired only if its style changed. These lengths are in no style, so the box kept the viewport's values. The same happened whenever a container changed size later.

`mathspacecontainer` computed the ascent of `<mspace>` again when its style changed. With `style="height: 60px"` over a `height` attribute in `cqh`, the container changes no style and that was missed too.

| Page, in a 300 by 200 px container and an 800 by 600 px viewport | Before | After |
|---|---|---|
| `<mpadded height="50cqh">` beside `<mpadded height="100px">` | 304 px and 104 px tall | 104 px both |
| `<mspace height="10cqh" style="height: 60px">` beside one with `height="20px"` | baselines 60 px and 20 px down | 20 px both |

## The fix

The style traversal visits every element a container restyles, whether or not its style changes. For a MathML element it now asks whether one of the attributes above has a length in container units, and if so damages the box, as a change to the attribute from script does. The box is built again with the lengths the container gives.

The check computes the length and reads the flag that the style system sets for container units, so `calc()`, `min()` and the other functions are covered. A length in pixels returns before anything is computed.

This is coarser than it could be. Any restyle of such an element builds its box again, including one that a container did not cause, such as `:hover`. Comparing the new lengths with the stored ones would avoid that. It needs a way from the element to its math box for each kind of box that can hold one.

## Checks

[`math-container-lengths.html`](../bench/math-container-lengths.html) pairs each of 18 formulas with a twin that has the same length in pixels and is built again for each check. It compares their boxes on first load and after 23 changes: the container's width and height, zero, 0.02 px and a million pixels, `container-type` removed, restored and changed, padding and a border, `display: none` and back, the font size, attributes changed to another unit, emptied, set to `100000cqw` and to `0.001cqw`, and the formulas moved to another container. Before, 213 of 432 checks were wrong. After, none.

37 pages in the format of `scripts/servo_fuzz.py --relayout` make such changes and compare with a layout from scratch. Before, all 37 differ, the first-load page included. After, 36 agree. The one left is the next section's first fault.

On 969 WPT pages under `mathml` and `css/css-conditional/container-queries`, 833 pass before and after. Not one of 5,974 assertions changes. No WPT page covers these attributes in container units.

## Left alone

Two neighbouring faults are on the build before this entry and are not changed by it.

**An operator with spacing attributes inside `<munderover>`, after its row loses a child.** Remove the `<mn id=a>` and the formula is 33 px wide, where a layout from scratch gives 40 px. No container is involved.

```html
<math><mn id=a>1</mn><munderover><mo lspace="3px" rspace="3px" minsize="20px" stretchy="true">∑</mo><mn>0</mn><mn>9</mn></munderover></math>
```

**`rem` and `rlh`.** These follow the root element's font, which can change without changing the style of the math element. `<mpadded height="5rem">` in a `<div style="font-size: 20px">` keeps its height when script sets the root's `font-size`. `em`, `ex` and `lh` are fine, because the element's own style changes. So is a viewport that changes size, which lays the document out again.
