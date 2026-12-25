**Measure an SVG `<image>` without a size by its picture.** `getBBox()` gave 0 by 0 for an `<image>` without `width` and `height`, though it was drawn at its natural size. Send upstream.
