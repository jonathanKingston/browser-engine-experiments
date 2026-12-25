# CSS zoom

The `csszoom` stage enables the zoom support already in the pinned Servo and Stylo. The upstream pull request adds the preference, and this stage also lists it with Servo's experimental settings. The [focused pair](../results/focused/csszoom.json.gz) covers 1,118 URLs chosen before measuring. They hold every page that mentions zoom, all of `css-viewport` and `css-shapes`, pages which enumerate CSS properties and 200 controls. It gained 74 pages and lost 22. Of those, 62 and 12 pass in both Chrome and Safari.

All 22 lost pages use zoom. They repeated the same results twice on each build. Most compare values which should not change with zoom, such as `offsetWidth`, `clientWidth`, resize observer sizes and computed border, outline and column rule widths. They passed while Servo ignored the property and now read the scaled value. Four check the viewport inside a zoomed iframe. Upstream expects 14 of the 22 to fail. Its CI enables zoom only for `css-viewport/zoom`, so its expectations don't cover seven of the other eight. The `path-zoom.html` and `scrollTo-zoom.html` reference mismatches have not been traced.

A second pair on Servo `875075355c` added zoom after seven other adapted patches. The same 74 pages gained a pass and the same 22 lost it. Two `shape-outside` pages also changed, but they vary between runs of the same build.

Three more pages lost assertions. `all-length-properties.html` skips a property when its setup checks fail. With zoom enabled it runs 55 of its 118 assertions. Those 55 pass, but the 63 it skips count as lost, and the failing setup check has not been traced. This pair ran on Linux x86_64, not macOS.

## Pages lost by the first stage

Sixteen [pending entries](../pending), from `zoomattribute` to `zoomtypedom`, fix 21 of the 22 lost pages and the three that lost assertions. Layout stores each length multiplied by the zoom. The losses came from four places that handled this wrongly:

- **Values that script reads.** Client, scroll and resize observer sizes, used values and typed OM included the zoom. `offsetLeft` was also measured from an ancestor on another scale.
- **Stylo.** Keyword and initial border widths and matrix transforms left the zoom out. An explicit `inherit` below another zoom copied the parent's length for the types missing from a list. This was also the failing setup check in `all-length-properties.html`. Registered custom properties are stored without the zoom, but reading one divided by it.
- **Iframes.** The zoom changed the size of the viewport inside. The document now gets the unzoomed size and a larger device pixel ratio, and painting scales it into the box.
- **SVG.** The viewport, `getBBox()` and path lengths included the zoom. This was the `path-zoom.html` mismatch.

The [matched pair](../results/focused/zoomtypedom.json.gz) covers 2,862 URLs, including all of `css-viewport`, `cssom-view`, `resize-observer` and `intersection-observer`. It gained 73 pages and 241 assertions and lost one page. Of the gains, 44 pass in both Chrome and Safari. Two runs of each build on these URLs, in alternating order, gave the same changes, apart from `shape-outside-ellipse-030.html`. That page fails now and then on the same build. Changing the zoom from script matched a fresh load in 144 cases, including zooms of 0, 0.001 and 50.

`scrollTo-zoom.html` still fails. A box that starts at a fraction of a pixel can show one row of its background when scrolled to a fractional offset. The series does the same without any zoom.

`iframe-zoom-scrollable-content-sharp.html` passed before and now fails. The zoomed iframe matches a page at a device pixel ratio of 4 exactly. The reference uses `zoom: 4` in the document, and Servo already places its glyphs slightly differently there.

These cases remain:

- Images without a specified size keep their unzoomed natural size. The pending `naturalzoom` patch changes that.
- Lengths inside a registered `<image>` value can include the zoom.
- A transition that starts while another one runs can use an unzoomed start value.
- `offsetX` and `offsetY` have not been checked.
