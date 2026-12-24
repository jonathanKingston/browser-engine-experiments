# What an SVG `use` element draws

Three pending entries, `svgusexlink`, `svgusetarget` and `svgusecycle`, fix `use` elements that drew nothing or the wrong thing in inline SVG. WPT `svg/linking/reftests/href-use-element.html` passed before them, because the page and its reference were both blank.

Servo draws an inline `<svg>` from a serialized copy. For a `use` element that refers to an element outside that `<svg>`, it adds a copy of the element to the image.

## What was wrong

**`xlink:href`.** Only an unprefixed `href` was looked up, so `<use xlink:href="#id">` drew nothing unless the element was in the same `<svg>`. With both attributes, the XML serializer of stage 1756 wrote `href` twice. That is not well formed, so none of the SVG was drawn. The unpatched Servo pin does the same on the same cases, with the same lookup and the same two `href` attributes, so the series did not cause this. `svgusexlink` gives the `use` element in the image the one reference that applies, `href` before `xlink:href` as [SVG 2 says](https://svgwg.org/svg2-draft/linking.html#XLinkRefAttrs), written as `href`. It also takes out an attribute named `xlink:href` in no namespace, which `setAttribute("xlink:href", …)` makes and which is not a reference. The XML would read its name as a prefix.

The result does not depend on how the serializer writes prefixes. The pending `xmlserialization` entry changes that.

**Changes to the target.** A change inside an `<svg>` drew that `<svg>` again and no other. A `use` element elsewhere went on showing the old shape, and one whose target arrived later never drew it. This failed with `href` too. `svgusetarget` keeps, for each ID that an image looked up for a `use` element, the `<svg>` elements that did. They are drawn again when an element gets or loses that ID, which covers adding, removing and renaming, or when something changes in an element with that ID or below it. An ID that was looked up and not found is kept too.

The map holds weak references. Each drawing registers again, and a change takes the entries for its ID out. Entries for `<svg>` elements that are gone are dropped each time the map or one of its sets doubles in size.

**Cycles.** usvg skipped a `use` element that refers to itself, to its parent or to an element whose children refer back to it. A cycle through two groups went on to the depth limit, which rejects the whole image. `svgusecycle` remembers the elements being drawn and skips the `use` element that would repeat one, which is the element [SVG 2 says is in error](https://svgwg.org/svg2-draft/struct.html#UseElement). Chromium draws the same.

## Pixels

[`svg-use-paint.py`](../bench/svg-use-paint.py) draws 56 cases, each in its own cell with its own `<svg>`, on three pages:

- the case, then its changes from script
- the markup those changes lead to, loaded fresh
- a reference with the shapes written out and no `use` element

In every cell the three pictures must be equal. A marker that each `<svg>` draws directly must be blue, which shows that the image was drawn at all. The middle must be green where a shape is expected and white where none is, and the number of green pixels must be exact. No pixel may be red, which the losing target draws. Two blank pages fail.

The cases are `href`, `xlink:href`, both in either order, an empty or dangling `href` over a valid `xlink:href`, a target in the same, an earlier, a later and a hidden `<svg>`, nested `use` elements, a chain of 40, a `symbol` with a view box, four placed copies, missing targets, a reference to itself and two cycles. From script: setting, changing and removing either attribute, another prefix for the XLink namespace, `href.baseVal`, an attribute named `xlink:href` in no namespace, adding the `use` element, and changing, filling, adding, removing and renaming the target, also below a nested `use`.

| Build | Cases that pass |
|---|---:|
| Chromium 159 | 56 |
| Unpatched Servo pin `875075355c` | 15 |
| Stage 1756, `topanchormode` | 18 |
| With `svgusexlink` | 41 |
| With `svgusetarget` | 54 |
| With `svgusecycle` | 56 |

The pin also has no `href` property on the `use` element, and does not draw again after `href` is set, changed or removed. Earlier stages of the series fixed those.

[`svg-use-paint.chromium.png`](../bench/svg-use-paint.chromium.png) is Chromium's picture of the first page. `--chromium` takes it again and holds Chromium to the same checks.

```sh
python3 servo/bench/svg-use-paint.py --binary BUILD --out .runs/svg-use-paint
```

## WPT

Both comparisons ran all of `svg/` and each page elsewhere whose source or reference has a `use` element, 1,681 pages, on Linux x86_64 with the `h2flow` harness.

| Comparison | Pages passing before | After | Assertions passing before | After |
|---|---:|---:|---:|---:|
| `topanchormode` to `svgusexlink` | 1,114 | 1,116 | 10,029 | 10,029 |
| `svgusexlink` to `svgusecycle`, with `svgusetarget` | 1,116 | 1,116 | 10,029 | 10,029 |

No page or assertion got worse in either. The second comparison has no change at all: WPT has no page here that changes the target of a `use` element in another `<svg>`, or that has a cycle through two elements. The pixel check above covers both.

The three pages below were run three more times on each build, with the same results each time. The screenshots are of each page loaded by itself.

| Page | Stage 1756 | With `svgusexlink` |
|---|---|---|
| `svg/struct/reftests/use-inheritance-nth-child-of.svg` | Fails. Blank, because its `use` element has both attributes | Passes. A green square of 100 by 100 pixels, like its reference |
| `svg/struct/reftests/use-inheritance-nth-last-child-of.svg` | The same | The same |
| `svg/linking/reftests/href-use-element.html` | Passes. The page and its reference are both blank | Passes. Both draw the red square of 100 by 100 pixels that the page asks for with `href`, and not the circle that `xlink:href` names |

`scripts/servo_fuzz.py --relayout --kinds svg` found no difference in 60 seeds on stage 1756 or on `svgusecycle`. It compares boxes and not pixels, and its `use` elements have `href` only.

A page with 3,000 `<svg>` elements that each refer to one shape and to one missing ID draws again 0.2 seconds after the shape changes. With 300 it takes 0.03 seconds. Before `svgusetarget` neither drew the change.

## What stays

Style rules from outside an `<svg>` do not reach its shapes, whether they are drawn directly or through `use`. `<style>#t { fill: green }</style>` in the page leaves `<rect id="t" fill="red">` red, and Chromium draws it green. These entries do not change that.

Other elements still get `href` twice from the serializer of stage 1756. A `linearGradient` with both `href` and `xlink:href` blanks its `<svg>`, and one with `xlink:href` alone works. The pending `xmlserialization` entry keeps the prefix, which should end that. These entries leave it alone.

Drop `svgusexlink` and `svgusetarget` when upstream Servo paints inline SVG without serializing it.
