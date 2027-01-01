# SVG copies and decoded image colors

Two pending patches cover different steps. [SVG viewBox copies](../pending/svgcopyviewbox/)
update cached geometry when an unqualified attribute is copied, changed or removed.
[Still image colors](../pending/decoderstillcolor/) use the converted pixels for
the default sRGB output and keep the original channels when conversion is disabled.
This happens before drawing a frame. The [VideoFrame drawing experiment](../pending/videoframep3/)
covers a later step. The [SVG corner](../pending/svgimagecorners/) and
[gradient](../pending/svgimagefades/) patches affect image painting instead.

## Measured comparison

The native check ran stage 3213, a four-change candidate and stage 3213 again
on macOS arm64. It used headless multiprocess builds with libwebrtc, dummy media,
an in-memory clipboard and an 800 × 600 viewport at device scale 1.
The combined build also contained a select label optimization and a change to
ID lookups. Neither optimization is part of this pair of pending entries.

| Check | Stage 3213 | Four changes |
| --- | ---: | ---: |
| Copied SVG geometry observations | 25/37 | 37/37 |
| Nested SVG and still image controls | 6/14 | 14/14 |
| Complete pinned WPT pages | 22/24 | 22/24 |
| Assertions on those pages | 91/106 | 91/106 |

The 177 browser launches exited naturally. The synthetic checks are separate
from WPT. The same two WPT pages had failures in all three runs, one involving
selected content and one involving JPEG orientation. Six more pages from the
30-page selection still needed fixture support. These results do not identify
a gain for either patch alone or change the WPT score.

After that comparison the nested fixture gained an explicit check that every
non-shallow copy still owns its rectangle. Previously a missing rectangle
could skip the descendant checks. The recorded counts cover the original
fixture. In headless Firefox 149, the stricter page passed the five original tests
and a new missing-rectangle control. It rejected 12 injected defects. They covered missing
rectangles at creation, nested replacement and reinsertion, an unexpected
child in a shallow copy, an incorrect width and an absent original rectangle.
The older page let two missing-rectangle controls pass. These checks verify
the fixture. Run it again on both Skim builds before activation.

## Repeat the controls

Use a fresh profile for each local fixture on both builds. Record failures as
well as the total. Run the two harness pages with the pinned
[web-platform-tests resources](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb/resources)
on a local secure origin. Keep them outside the scored WPT inventory.

* [SVG copies](../bench/image-copies/clone.html) writes 37 observations to
  `globalThis.receipt`. Check the count and the measured height after cloning,
  importing, changing and removing the attribute. The fallback height must
  differ from the expected height with a viewBox.
* [Nested geometry](../bench/image-copies/nested.https.html) has six tests.
  The extra test requires the geometry check to reject an empty inner SVG.
  Check descendant bounds and screen scale as well as the outer box. Changes
  in another namespace must leave geometry alone. Reinsert the copies and
  check that the source still has its original geometry.
* [Frame copies](../bench/image-copies/still.https.html) has nine tests.
  Compare the plain, Display P3 and oriented PNGs with conversion omitted,
  explicitly enabled and disabled. Check dimensions, rotation, native channel
  order, alpha and the bytes outside the destination. Read back the frame
  before drawing it. The default sRGB representation is a Skim control.

## Exact inputs and limits

The measured Servo trees were `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e`
and `ac6074039ceb444845c5ba953e41c40ed655d09f`, both with Stylo
`2313c7a402918c9b15266d4639c7437ddcbc84ed`. The binary SHA-256 values were
`b3b1a9ddbd4281d626c42b95703cd7fca033700e31e5ef4f145b1413cfb81f4d`
and `41874705d12e333d4c96114859f5e4b0568ee5fc4e091dd37226b13d92681d86`.

Replaying only these two source changes originally gave Servo
`158c93df63cffcbe5b5b99f60e107ae0d2170489`. The pending decoder patch
wraps one long line. Replaying the pending pair in either order gives
`de209bc4ba2bf81818237a86fa94610ec6b733aa`. Neither two-patch tree has
a browser result here. Before activation, verify the final tree with the
same controls, animated frames, codec-specific orientation, memory after
repeated decode and detach cycles, and the usual integration checks.
