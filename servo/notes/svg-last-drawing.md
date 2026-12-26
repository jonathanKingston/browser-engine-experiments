# Keep the last drawing of a changed SVG

Servo draws an inline `svg` element as an image. A change inside it means writing the element out as markup, reading that again and drawing it on another thread. Before `svglastdrawing`, the change also removed the old drawing at once, so the element showed nothing until the new one was finished. `foreignObject` elements stayed, because layout draws those itself. Unpatched Servo removes the drawing early too, by its source. We did not run it.

We saw this on a chart made with Recharts. Moving the pointer over it hid the bars, the logos and the grid, and left the labels under the axis and the tooltip.

## What the patch does

- The image cache keeps the last finished drawing of each element when its content changes, and layout shows that while the next one is loading or being drawn. This covers a new size too.
- If the content changes again before then, the older drawing stays.
- An SVG with `foreignObject` elements can have several images on top of each other. Each keeps its own last drawing.
- The old drawing is deleted after the first display list without it, so that no frame can refer to a deleted image.
- An element that leaves the document loses its drawings, as before. So does one whose new content can't be drawn.

Screenshots wait for unfinished images, so tests can't see the difference. A unit test in `components/net/tests/image_cache.rs` covers the cache.

## Results

Both builds ran on Linux with software rendering, at the end of the series (`serializedbodytypes`). We recorded the screen at 30 frames a second for 9 seconds, and counted the frames without the bars.

| Page | Before | With the patch |
|---|---:|---:|
| A chart with 12 bars, with the pointer moving over it | 18 of 270 | 0 of 270 |
| The same chart with 4,000 more paths, and a script that changes it on every frame for 5 seconds | 139 of 270 | 0 of 270 |

All 3,171 WPT pages in the `svg` folder or with `<svg` in their source give the same results, down to each assertion. 2,769 of them pass.

We also recorded a chart on artificialanalysis.ai itself for 14 seconds, with the pointer moving over it. The bars were missing from 139 of 420 frames before, and from none with the patch.

We did not run it on macOS.

## What is left

Each change still cancels the drawing that is under way. In the second page above, the chart therefore keeps its old look until the script stops, instead of moving slowly. Letting a drawing finish before starting the next one would fix that.
