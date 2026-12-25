# Fragments of embedded SVG documents

An `iframe`, `object` or `embed` with `image.svg#part` scrolled the page around it to the image, and moved the focus into the image. `svgframefragment` stops both.

## Why it happened

HTML scrolls a document to its fragment, and [CSSOM View](https://drafts.csswg.org/cssom-view/#scroll-a-target-into-view) goes on to scroll every page around it that has the same origin. This is right for an HTML document in a frame, and Servo still does it.

For other types, HTML leaves it to the specification of the type to say which part a fragment indicates. [SVG 2](https://w3c.github.io/svgwg/svg2-draft/linking.html#SVGFragmentIdentifiers) says nothing about scrolling, and [an issue](https://github.com/w3c/svgwg/issues/1219) asks what should happen. According to that issue, Chrome scrolls nothing, Firefox only scrolls an SVG document in an `iframe`, and Safari also scrolls the page. WebKit has a pull request to stop.

The unpatched pin does not scroll for an `.svg` file, because it does not load one as an SVG document. It does scroll to the same file served as XML. Stage 145 `svgdocument` made SVG files documents, and the scrolling came with it.

## What the patch does

We measured Chromium 159 and do the same, apart from one gap in the second row:

| Document | Fragment |
| --- | --- |
| `image/svg+xml` in an `iframe`, `object` or `embed` | Only sets `:target`. `#top` clears it and does not scroll |
| `image/svg+xml` in its own tab | Moves the focus, as before. Chromium also scrolls |
| Another XML type with an `<svg>` root, or HTML | Scrolls and moves the focus, as before |

It makes no difference whether the fragment is in the first URL or set by script later. `scrollIntoView()` still scrolls every document. In Chromium, Tab also goes on from where it was, not from the target.

Servo does not scroll a tall SVG document itself, in a tab or in a frame, even from script. That is a separate gap, and was there before.

## Checks

`servo/bench/embedded-svg-fragment.html` has 42 checks with the same and another origin. It needs a server, because it uses `localhost` as the other origin. Chromium passes all of them. Servo fails 18 without the patch or with `compat_embedded_svg_fragment_enabled` off, and none with it, also with `--multiprocess`.

## Results

`embedded-svg-document-fragment-does-not-scroll-parent.tentative.html` used to vary, because the test only notices the scroll if a frame comes at the right time. Many notes here list it. In 40 runs of each build, its checks passed this often:

| Element | Before | After |
| --- | --- | --- |
| `object` | 40 | 40 |
| `embed` | 7 | 40 |
| `iframe` | 29 | 40 |

We also ran 2,481 pages that use fragments, `scrollIntoView()`, SVG in frames, or focus in frames. 1,660 passed before and 1,663 after, and no check was lost. Of the three gains, only the page above comes from this patch. `navigation-unload-same-origin-fragment.html` passed 3 of 6 more runs on both builds. `clients-get.https.html` passed 6 of 6 before and 5 of 6 after.
