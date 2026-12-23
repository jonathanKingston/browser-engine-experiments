# Teed byte streams and moved stylesheets

`teeclose` and `stylemove` fix the last two pages in the [crash report](../../crashes/README.md#servo-panics) that still panicked. Both were measured on Linux x86_64, each against the build before it. `teeclose` follows `screenshotimages`.

| Stage | URLs | Passing assertions before | After |
|---|---:|---:|---:|
| `teeclose` | 555 | 8,491 | 8,491 |
| `stylemove` | 1,627 | 16,346 | 16,346 |

## teeclose

A tee closes both branches when its source closes. The specification asserts that this cannot throw. It does throw when a read has filled only part of an element, such as one byte of a `Uint16Array`. Closing has already errored that branch and rejected its reads by then.

[byte-tee-close](../../crashes/servo/byte-tee-close.html) reaches this through a BYOB read of the source. A default read reaches the same assertion when the first branch has a default reader with another read waiting. Four other pages covered that case, both branches part way through an element, and either branch closing normally beside one that is. They panicked before and finish now. A page that closes on an element boundary gives the same result on both builds. With the change, cancelling the other branch before the source closes still settles, for either branch. Cancelling the errored branch rejects with its error.

No URL changed in the streams, compression, encoding and Fetch body tests. None of them closes a teed stream part way through an element.

## stylemove

`moveBefore()` skips the steps that add and remove a stylesheet. The sheet stayed in its old list, with its old cascade order and implicit `@scope` root. It kept styling a document after its element had moved to a shadow tree. Removing the element then looked in the wrong list and panicked. `<style>`, SVG `<style>` and `<link>` were all affected.

One test page made 300 random moves of these three elements and their ancestors, in and out of a shadow tree. After each move it compared `styleSheets` and a computed color with the tree order, for the document and the shadow root. The build before got 525 of 600 comparisons wrong. The new build got none wrong. No sheet was listed twice, and none was left after the elements were removed.

`stylesheet-cascade-order.html` now passes. It failed in all ten repeats before and passed in all ten after.

Two other pages differed. Neither moves a stylesheet.

- `moveBefore-range-iframe-crash.html` timed out in the build before and passed after. In an earlier run of the pair it was the other way round. It passed in ten of ten repeats on both builds.
- `iframe-document-preserve.window.html` lost one assertion. It varies on both builds. All its assertions passed in seven of ten repeats before and four of ten after.

The repeats and the earlier run used a build that differed only in a lint annotation. The final patch passes crown.

Changing a `<style>` in a shadow tree without moving it still does not restyle the tree. That happens with and without this stage.
