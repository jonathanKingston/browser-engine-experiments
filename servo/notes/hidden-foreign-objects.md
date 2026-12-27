# Contents of `foreignObject` elements that layout leaves out

Since [`svgforeignobject`](../patches/svgforeignobject.patch), layout gives the HTML in the [`foreignObject`](https://svgwg.org/svg2-draft/embedded.html#ForeignObjectElement) elements of an inline `<svg>` its own boxes. It leaves them out if the `<svg>` has no width or height, or if the transforms on the way to an element are out of range. Their boxes kept the fragments of the layout before that.

Scripts read positions and sizes from those fragments, so they got the old ones. The fragments also name a node of the scroll tree of that older layout. If the new tree is smaller, the lookup is out of bounds and panics the script thread:

```html
<div style="width: 300px"><svg width="100%" height="100"><foreignObject width="90" height="90"><p>Text</p></foreignObject></svg></div>
```

Set the width of the `<div>` to `0px`, call `getBoundingClientRect()` on the `<p>`, wait for a frame and call it again.

`hiddenforeignobjects` drops the fragments of these contents and marks their kept layouts as out of date, in both places that leave them out. `DiscardFragments` already does this for the boxes after a line clamp. Contents that come back are laid out again.

The unpatched pin doesn't have this problem, because it doesn't lay out these contents at all.

## Checks

| Check | Series through `blankframecanvas` | With `hiddenforeignobjects` |
|---|---|---|
| [hidden-foreign-object.html](../../crashes/servo/hidden-foreign-object.html) | Panics | Finishes |
| [hidden-foreign-objects.html](../bench/hidden-foreign-objects.html), 1,391 changes against a fresh layout | Panics | All the same |
| `svg` seed 26195 of `servo_fuzz.py --relayout` | Stale layout | Passes |
| 600 `svg` pages from seed 27000 | Two panics, two hangs | The same two hangs |

The hangs are seeds 27091 and 27518. They pass on the unpatched pin and have nothing to do with this change.

6,244 WPT pages for SVG, masks, filters, blending, containment, images and canvas give the same results before and after. `svg-with-outline.html` failed once before the change, and passes in 12 more runs of each build.

## What's left

A new transform on a `<g>` around a `foreignObject` only reaches the contents in the next frame. A script that asks for their position before that gets the old one. Damage to an SVG element without a box, other than the `foreignObject` itself, doesn't make layout build the `<svg>` again. The check page leaves these 13 cases out.
