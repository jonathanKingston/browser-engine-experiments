# The move to Servo 158dd1a988

The series moved from Servo `875075355c` to `158dd1a988`, with Stylo `231ee85f10` and `usvg` and `resvg` 0.51. All 1,756 stages apply. The last one passes `mach check` and builds, with no compiler warning that unpatched Servo doesn't have. The WPT revision is the same, so the saved results still compare.

Entries cover the stages whose changes differ from the pinned patch. The stages [listed at the end](#only-the-context-moved) make the same changes and only needed new line positions.

## Dropped

Upstream now does the whole job of these stages. Their patches are empty.

| Stage | What upstream has |
|---|---|
| `windowfeaturetrue` | The same reading of `true` in window features. |
| `streamlocked` | A stream stays locked after a reader takes all its bytes. |
| `audiocompressor` | `DynamicsCompressorNode`. |
| `touchactions` | The `touch-action` property and its use when panning. We took our stage from Servo's pull request. |
| `fieldsizing` | The `field-sizing` property. We took our stage from Servo's pull request. |
| `markerdirection` | The marker angles in `resvg` 0.51. |
| `dialogpopover` | The same fix, in servo/servo#51070. |

## Pages that lost something

We ran the 13,843 pages that `affected.txt` lists on both patched builds, on Linux. The [full run on macOS](https://github.com/jonathanKingston/browser-engine-experiments/pull/595#issuecomment-8037395263) covers all 128,648 pages. It passes 108,121, up from 108,092, with 43 gained and 14 lost. These losses repeat:

* `clip-path-shape-circle-001.svg`, `-002.svg` and `-005.svg` differ from their references in 18 pixels on the edge of the circle. `resvg` 0.51 clips a layer where the canvas ends.
* `table-attribute.html` passes 28 of its 58 checks, down from 52. Upstream now maps `align` on a table's parts to `-moz-left`, `-moz-center` and `-moz-right`, and expects these failures.
* `preconnect-in-early-hints.h2.window.html` wants a connection that takes no time. Servo doesn't act on early hints. It passed because both times were taken before the request was sent, and now they are real. Unpatched Servo loses it too. `affected.txt` doesn't list this page.

Up to 45 of the 146 WebSocket pages over HTTP/2 time out when they all run together. The old build timed out on 41. A page that timed out passes on its own.

The `resvg` tests give the same result before and after the move. With our patches, 12 of the 1,829 pictures differ from the ones `resvg` saved, and they are the same 12.

After the measurement, we formatted one condition in `element.rs` and passed the resolvers in a `usvg` test. Neither changes the program.

## Checked and kept

Upstream touched the area of these stages, but doesn't have what they do.

| Stage | What upstream lacks |
|---|---|
| `touchactionboxes` | It applies `touch-action` to inline boxes and table rows too. |
| `sandboxedlocation` | It doesn't check the sandbox when `location` navigates another window of the same origin. |
| `framesandbox` | It doesn't check the sandbox when a frame traverses other frames. |
| `mutedfunctions` | It hides an error only while the script runs, and not when a function from that script throws later. |

## sizing

Upstream sizes replaced boxes in the writing mode of their containing block. `ReplacedContents::layout`, `preferred_aspect_ratio` and `tentative_block_content_size` take that writing mode, and the inline content sizes read it from the constraint space. Stylo now enables the `contain-intrinsic-size` properties in Servo behind its own `layout.css.contain-intrinsic-size.enabled` preference, which Servo does not set.

* The Stylo half is dropped. Servo sets Stylo's new preference from `layout_css_contain_enabled`, so the properties are still enabled together with containment.
* `ComputedValuesExt::contained_size` keeps its signature and the box's own axes, because eight later stages call it. `ReplacedContents::contained_size` maps an axis of the target writing mode to the box's own axis for the three replaced paths.
* The natural ratio is still suppressed by containment on the box's own inline axis. That hunk merged without a conflict but needed upstream's new argument.

Built on Linux by the build workflow with `containment` before it, on the saved pair's 228 URLs. It keeps all 608 saved gains and has the same 66 lost assertions, with no new loss. It gains 35 more assertions on `contain-intrinsic-size-028.html` and `contain-intrinsic-size-logical-003.html`.

Recheck a replaced box with size containment whose writing mode is orthogonal to its containing block. The pinned series sized it in its own axes. When Servo adds a preference for `contain-intrinsic-size`, drop the line in `components/config/prefs.rs`.

## orthogonal

Upstream had refactored containing-block stretch sizing, aspect-ratio and intrinsic-size handling, and the style-recalculation entry point, so the original orthogonal hunks no longer matched the current helpers and signatures. The resolution kept those upstream helpers, adapted the orthogonal logic to swap content and padding-border sizes into the parent axes and clear baselines, used the viewport size in the box's own writing mode as the fallback through the new stretch and content-size paths, excluded native widgets from orthogonal treatment, and threaded the device-change flag through style recalculation to invalidate affected orthogonal contributions. Please recheck floats, nested orthogonal blocks, and existing native widgets, especially shrink-to-fit and intrinsic sizing and viewport-change invalidation, before removing the viewport fallback.

Upstream sizes a replaced box in the axes of its containing block. `is_orthogonal_to` leaves replaced boxes out, as it does native widgets, so the stage no longer swaps their sizes a second time. [Pull request 593](https://github.com/jonathanKingston/browser-engine-experiments/pull/593) found the same fault on its own.

A box with a flow of its own is still sized in its own axes, so its preferred ratio has to use its own writing mode. Upstream passes the containing block's. `sizing_writing_mode` returns the one that matches the axes in use, and `orthogonal`, `absolute` and `logicalgrids` pass it on. The original stage didn't touch flex items. Upstream then read their ratio in the container's axes but their inline axis from the item, which mixed the two. The stage now uses the item's own axes for both, and the container's for a replaced item.

Upstream also gave the controls of a sideways video the size of the video in the container's axes. The stage turns it into the video's own.

Resolved by `glimmer_1_5` through `servo_resolve.py --chat` in one attempt and 5.4 minutes, with the type check on.

Resolved by a model that was shown each conflict and each compiler message in turn. It reported:

* `servo/components/layout/flow/mod.rs`, line 2,023: Kept the stage's swapped `padding_border_sums` and upstream's `containing_block_writing_mode` argument and formatting.
* `servo/components/layout/flow/mod.rs`, line 2,644: Kept the stage's `flow_stretch_sizes`, orthogonal swapping, and local `content_box_sizes`/`padding_border_sums`, and kept upstream's `container_writing_mode` argument to `preferred_aspect_ratio`.
* `servo/components/layout/formatting_contexts.rs`, line 410: Kept upstream's `preferred_aspect_ratio` call with `containing_block_writing_mode` and the stage's orthogonal-vs-inline dispatch for `constraint_space`.
* Fix 1: Upstream added a `containing_block_writing_mode` argument to `ConstraintSpace::new`, but the stage's `orthogonal_content_sizes` still called it with three arguments, so it now passes `containing_block.style.writing_mode`.

## absolute

Upstream passes the writing mode of the containing block to `preferred_aspect_ratio`. The stage keeps its swapped padding and borders, and passes the box's own writing mode when it is orthogonal. Recheck an orthogonal positioned box with a ratio and uneven padding.

## logicalgrids

The stage leaves a replaced item in the axes of the grid container, where upstream sizes it.

## ratiowidth

An image with inline size containment and no ratio used its own inline axis for the width. It now uses the axis that upstream sizes it in.

## lookuptiming

Upstream records when a connection starts, but still takes its end from before the request was sent. A new connection then ended before it started, which upstream expects several `resource-timing` pages to fail on. The connector now records the end too, and the request starts no earlier than that.

## skipping

Stylo enables `content-visibility` in Servo behind `layout.css.content-visibility.enabled`. The Stylo half is dropped, and Servo sets that preference from `layout_css_contain_enabled`.

## remembered

The stage passes the layout context to `contained_size`. Upstream reads the containment of a replaced box in the target writing mode, so `ReplacedContents::contained_size` becomes `own_axis`, which only maps the axis.

## New arguments for ratios and constraint spaces

`preferred_aspect_ratio` and `ConstraintSpace::new` take the writing mode of the containing block. `flowratio`, `griditems`, `orthorepeat`, `trybounds`, `ratiowidth`, `cellpercent`, `gridrepeatlimits` and `orthogonalcells` pass it on. `cellpercent` passes the one it already uses for the cell's padding.

## shapepref

Stylo has a preference for each shape property. The stage sets `layout.css.shape-outside.enabled` and adds none of its own.

## columnbreak

Stylo put the break properties behind `layout.css.break-properties.enabled`. The stage removes that condition, as it did the Gecko one.

## svgexecution

Upstream moved the code that marks the scripts in a parsed fragment from `range.rs` to `element.rs`. The stage changes it there.

## iframenocontent

Upstream dropped the check for a navigation in progress beside the condition that the stage changes.

## registryfragment

`Element::parse_fragment` takes the caller's parser options. The registry is one more argument after them.

## sanitizerdocument

Upstream applies the sanitizer in `Element::parse_fragment` too. That caller now uses the stage's `Sanitizer::for_parsing`.

## idbrollbackbase

Upstream dropped `parking_lot` from the storage crate. The stage still needs it, so it adds the dependency again.

## SVG parsing

`usvg` 0.51 takes the font and image resolvers as an argument of their own. `intrinsicdimensions`, `imageviewbox`, `zerodimensions`, `viewpaint`, `svgimageview`, `svgembedviewport`, `svgviewfragment`, `svguserunits`, `svgclipshapes`, `svgimagesize`, `svgtarget` and `svgnosize` put their own arguments after the resolvers. `usvg` also checks the size of an image's view box, so `svgimagesize` lost that part.

`filtercss` uses the new names of the interpolation colour spaces. `patternpixels` names version 0.51 of `usvg`.

## spacechange

Upstream no longer clones the inherited text styles before it compares them. The stage did that too.

## editinghtml

`Element::parse_fragment` takes the caller's options. The insertHTML command passes empty unsafe options, which keep the old behaviour. `editinginline`, `editingplaintext`, `editablecutpaste` and `pastehtml` follow.

## navtraverse, navapproval

Upstream replaced `WebDriverLoadStatus` with `LoadStatus` and rewrote the replies that wait for a navigation. The stages keep their own changes beside those.

## boxminimum

The main axis has a new name since `orthogonal`.

## radiogroups

Upstream now updates the group that a radio button leaves, by searching the tree again. The stage's index of groups by name does that without a search, so it still replaces upstream's code. Compare the two on time before keeping it at the next rebase.

## connectionlimit

Upstream records the start of a connection. The stage starts that clock after the wait for a free connection, which isn't part of the connection.

## redirecttiming

Upstream left a note that the secure connection time isn't cleared after a failed timing check, because navigations share it. The stage handles that, so the note goes.

## smallcaps, canvasglyphalpha

The lock file names the versions of `harfrust` and `skrifa`, because upstream has two of each.

## svgfontcache

Upstream keeps the fonts of all SVGs in one database and hands out a key for each. The stage no longer rebuilds a database for every image. It still clears the resolved fonts when web fonts change, reuses the key of a font that is in the database, and offers a fallback font once.

## rtcnegotiation

Upstream added the current and pending descriptions and the `connectionstatechange` handler. The stage keeps the state changes themselves.

## rtctrickle

Upstream has the rest of the trickle support. The stage only adds `canTrickleIceCandidates`.

## orientationnone

Stylo has a preference for `image-orientation`. The stage turns it on by default.

## responseurllist, responseinternal

Upstream keeps a response's network metadata for the cache. The stages use it instead of their own copy.

## cacheput, cachematch, cachestoragematch, cacheconstellation

Upstream wrote its own `put` and `delete`, and gives each cache an ID and one queue of events. The stages use the IDs and events, and keep these parts of ours:

* A batch is applied as one operation, so `addAll` and `put` replace several entries together or not at all.
* Script reads the whole body before it sends the entry. Upstream asks the network process to keep it instead. Nothing sets `retain_response_for_cache` any more.
* The constellation starts the storage thread and closes caches by storage key.

Recheck a cache that is deleted while a `Cache` object still points to it, and an opaque response in a cache.

## importedscripttiming

The stage moves the timing out of `Metadata`. Upstream's `Response::from_metadata` read it, and now starts with empty timing.

## workerpreload

`ChannelFetchTaskTarget` has private fields now, so the stage calls its constructor.

## workerrequestbody

Upstream leaves out a body without a source when it clones a request. The stage keeps that check.

## websocketh2

Only the layout of the lines that `connectionlimit` touches changed.

## barprop

Upstream added the `BarProp` interface. The stage keeps what that lacks:

* A popup stays one when its page moves to another script thread, because the constellation keeps the flag for each web view.
* `menubar` returns its own object. Upstream returns the one for `locationbar`.
* The rules for a window without an opener and for a discarded window. `compat_window_bars_enabled` still controls them.

## viewtransitioninput

An import that the stage added is there already.

## Only the context moved

`inlinebasis`, `shapecommands`, `registrydefault`, `registryadoption`, `registrylazy`, `backgroundtiles`, `svgboxgeometry`, `svgmedium`, `navactivationbase`, `animationqueriesupstream`, `svgtransformhints`, `editinginline`, `scrollcss`, `vectorcsspixels`, `collectionattributes`, `streamiterator`, `disconnecterrors`, `clippolygon`, `maskeffects`, `workerfetchwhole`, `workerregistrations`, `workercontroller`, `responsestart`, `timingbodysizes`, `clientids`, `workersoftupdate`, `rtctrickle`, `autostatechange`, `scrollsnap`, `editablecutpaste`, `clipboardhtml`, `weblocksthread`, `originagentcluster`, `canvasemoji`, `adoptedclear`, `deviceupdatefeatures`, `popupname`, `rtctransports`, `rtcicerestart`, `rtcgetstats`, `compattable`, `windowclientnavigate`, `clientworkers`, `workertimingallow`, `viewtransitionapi`.
