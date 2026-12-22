# CSS zoom

The `csszoom` stage enables the zoom support already in the pinned Servo and Stylo. The upstream pull request adds the preference, and this stage also lists it with Servo's experimental settings. The [focused pair](../results/focused/csszoom.json.gz) covers 1,118 URLs chosen before measuring. They hold every page that mentions zoom, all of `css-viewport` and `css-shapes`, pages which enumerate CSS properties and 200 controls. It gained 74 pages and lost 22. Of those, 62 and 12 pass in both Chrome and Safari.

All 22 lost pages use zoom. They repeated the same results twice on each build. Most compare values which should not change with zoom, such as `offsetWidth`, `clientWidth`, resize observer sizes and computed border, outline and column rule widths. They passed while Servo ignored the property and now read the scaled value. Four check the viewport inside a zoomed iframe. Upstream expects 14 of the 22 to fail. Its CI enables zoom only for `css-viewport/zoom`, so its expectations don't cover seven of the other eight. The `path-zoom.html` and `scrollTo-zoom.html` reference mismatches have not been traced.

A second pair on Servo `875075355c` added zoom after seven other adapted patches. The same 74 pages gained a pass and the same 22 lost it. Two `shape-outside` pages also changed, but they vary between runs of the same build.

Three more pages lost assertions. `all-length-properties.html` skips a property when its setup checks fail. With zoom enabled it runs 55 of its 118 assertions. Those 55 pass, but the 63 it skips count as lost, and the failing setup check has not been traced. This pair ran on Linux x86_64, not macOS.
