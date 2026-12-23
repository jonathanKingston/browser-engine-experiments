# View transitions

Ten entries add view transitions behind `dom_view_transitions_enabled`. Apply them in this order. The first five cover transitions within a page. The rest cover transitions between pages.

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

I found no upstream Servo work to adapt. The pseudo-element parser follows Stylo's Gecko code.

## How it works

The pseudo-elements are `div`s in a closed user agent shadow root that belongs to the transition, not to the document. Style and layout visit them after the children of the root element while the transition animates. A restyle of the root also restyles them. If the update callback replaces the root element, the new root hosts them. If the root leaves the page later, the transition is skipped.

A named element that takes part in a transition is painted into a WebRender snapshot instead of into the page. `::view-transition-old()` and `::view-transition-new()` show the snapshots as replaced elements. WebRender 0.70 can leave out a snapshot that an element shows in the same frame. The paint thread therefore sends the snapshots in an offscreen display list before each normal one. Scroll offsets are baked into that list. An iframe inside a named element keeps its own offsets, so its old image can show it unscrolled.

Between pages, the old document captures its elements after `pageswap` and before `pagehide`. The new document gets the names, geometry and images, and starts the transition at `pagereveal`. This works only when both documents share a script thread.
