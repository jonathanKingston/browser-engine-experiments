# View transitions

Eleven entries add view transitions behind `dom_view_transitions_enabled`. Apply them in this order. The first five cover transitions within a page. The next five cover transitions between pages. The last one handles input.

| Entry | What it adds |
|---|---|
| `animatedscreenshot` | Screenshots of a page whose animation never stops |
| `viewtransitionapi` | `document.startViewTransition()`, `ViewTransition`, transition types and the two `:active-view-transition` pseudo-classes |
| `viewtransitionpseudos` | Parsing and computed style of the `::view-transition` pseudo-elements |
| `viewtransitiontree` | The named elements, the pseudo-element tree and the generated group animations |
| `viewtransitionpaint` | The old and new images |
| `viewtransitionrule` | `@view-transition` in style sheets and CSSOM |
| `pageevents` | `pageswap` and `pagereveal` |
| `crossdocument` | Transitions between documents of the same origin |
| `scriptblocking` | `blocking=render` on scripts in markup |
| `traversalswap` | `pageswap` details and transitions when history restores a page |
| `viewtransitioninput` | Input to the root element while the update callback runs |

I found no upstream Servo work to adapt. The pseudo-element parser follows Stylo's Gecko code.

## How it works

The pseudo-elements are `div`s in a closed user agent shadow root that belongs to the transition, not to the document. Style and layout visit them after the children of the root element while the transition animates. A restyle of the root also restyles them. If the update callback replaces the root element, the new root hosts them. If the root leaves the page later, the transition is skipped.

The old state is captured after every document has painted in that rendering update. An image of a page then includes the current frame of its iframes.

A named element that takes part in a transition is painted into a WebRender snapshot instead of into the page. `::view-transition-old()` and `::view-transition-new()` show the snapshots as replaced elements. WebRender 0.70 can leave out a snapshot that an element shows in the same frame. The paint thread therefore sends the snapshots in an offscreen display list before each normal one. In the same transaction it puts back the last normal list, or a frame made for another page could show the blank capture list. It waits for the offscreen frame before it draws the page or takes a screenshot. Scroll offsets are baked into the offscreen list. An iframe inside a named element keeps its own offsets, so its old image can show it unscrolled.

A page that waits for a `blocking=render` script is not revealed when a navigation starts, although Servo cancels the script then. It is revealed if the response turns out not to replace the page.

Between pages, the old document captures its elements after `pageswap` and before `pagehide`. The new document gets the names, geometry and images, and starts the transition at `pagereveal`. This works only when both documents share a script thread.

`viewtransitionname` landed `layout_css_view_transitions_enabled`, which turns on the property alone. Either preference now does that. Its style checks also cover elements that take part in a running transition.

The pseudo-elements inherit the zoom of the root element, so the geometry that layout reports has it divided out.

## Results

I compared 2,217 pages on one Linux build setup: all the view transition tests, plus Navigation API, HTML, CSS and Web Animations tests as controls. The base is stage 1504, `svgcsstransform`.

| Comparison | Entries | Pages gained | Pages lost |
|---|---|---|---|
| `viewtransitionpaint` | The first five | 325 | 0 |
| `traversalswap` | The next five | 76 | 2, both unstable |
| `viewtransitioninput` | The last | 3 | 1, unstable |
| All together | All eleven | 401 | 0 |

Of the 378 focus pages, 363 passed in this run with all eleven entries, and 365 did in another run of the focus pages alone. Four passed before. The two extra pages are unstable:

- `old-content-captures-clip-path` passed 3 of 6 repeats. The snapshot can be painted before WebRender has the polygon mask, and the element is then missing.
- `new-content-is-inline` passed 5 of 6 repeats. Its reference page measures text while the Ahem font loads. The base draws the same wrong reference in 2 of 9 runs.

The third unstable page, `navigation/chromium-paint-holding-timeout`, tests a timeout that only Chromium has. It is not a focus page. It passed once with the first five entries and failed both repeats.

I also compared 1,264 other pages with and without all eleven entries: scroll snap, scroll-driven animations, HTML browsing, color fonts, and samples of anchor positioning and canvas. Four differed, all in `html/browsers/browsing-the-web/`. In six repeats, `navigation-unload-same-origin-fragment` and `unloading-documents/005` failed every time and `unload/004` passed every time on both builds. `same-document-traversal-cross-document-traversal` failed every time on the base and passed once with the entries.

`html/semantics/scripting-1/the-script-element/execution-timing/077.html` and `html/browsers/history/the-history-interface/001.html` sometimes fail with and without these entries.

On an earlier base, I compared screenshots of all 248 reftests that started to pass with their references. One is blank: `animation-name-ua-prefix.html` is white in both, correctly, because its box fades out.

Some passes prove less than their names suggest:

- `nested/` passes do not show that nesting works. `view-transition-group` is not implemented, and those pages look the same without it. `nested-group-display-none.html` has an invalid selector list, so it passes in any engine that drops the rule.
- `scoped/shadow-roots-options.tentative.html` loses its assertion "Invalid shadowRoots values throw TypeError". It passed before because calling a missing method also throws a `TypeError`.
- Most `navigation/` tests check events and styles, not pixels. I checked the old image of a scrolled page in a separate test.

## What still fails

| Pages | Cause |
|---|---|
| `clear-pseudo-elements-nested-style-update` | Servo has no `document.caretPositionFromPoint()` |
| `transition-in-hidden-page`, `navigation/hide-before-reveal` | WebDriver cannot minimize a window |
| `modify-style-via-cssom` | `document.adoptedStyleSheets` is behind `dom_adoptedstylesheet_enabled`. The page passes with it on |
| `content-visibility-auto-ancestor-skipped-after-finish`, `content-visibility-auto-shared-element` | Servo decides later than the specification whether `content-visibility: auto` skips an element |
| `dialog-in-top-layer-during-transition-new`, `-old` | A named `::backdrop` is not captured. Images belong to elements, not to their pseudo-elements |
| `new-content-flat-transform-ancestor` | Servo's cumulative transforms do not flatten at a flat ancestor |
| `fractional-translation-from-transform`, `new-content-subpixel-last-frame` | An image is snapped to whole pixels at a different step than its element |
| `navigation/pageswap-traverse-navigation-no-bfcache` | `navigation.back()` rejects when Servo no longer has the document of the entry, which the test makes sure of. This is part of the Navigation API and also happens without these entries |
| `navigation/no-view-transition-with-cross-origin-redirect` | After a redirect through another origin, reading a same-origin `window.opener` throws `SecurityError`. This also happens without these entries |

## Differences from the specification

The old state is captured after all documents have painted in a rendering update. The specification captures it for each document before that. An image of a page would then show the previous frame of its iframes. `dom_view_transitions_enabled` turns this off together with the rest of the feature, and it is in [the list of differences](specification-differences.md).

## What I did not test

- The whole WPT suite, or any platform other than headless Linux with software rendering
- Memory use and speed. The names in view transition selectors are never freed, and Paint keeps a copy of the latest display list of each page while the preference is on
- Pinch zoom during a transition
- Transitions between documents in different script threads, which do not run
- Element-scoped transitions and `view-transition-group`, which these entries do not add
