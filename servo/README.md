# Servo WPT experiments

[Running support table](results/progress.md) · [Scores by area](results/areas.csv) · [Source pins](pins.json) · [Browser runs](results/browsers.json)

The target is one more passing URL than Ladybird on the full shared WPT inventory. Start with the URLs that Chrome Stable and Safari Stable both pass. Within this group, try the ones Firefox Stable also passes first. The work queue uses the same ordering and scoring as Blitz.

## What counts

The pin includes all 128,648 URLs selected by the Servo WPT runner for testharness, reftest, crashtest, wdspec and test262. The public Servo and Ladybird reports contain exactly that set. Safari has the same URLs. Chrome and Firefox each have 762 more, which do not enter the comparison. Query variants count separately.

A passing URL requires a standalone `PASS`, or `OK` with at least one subtest and every subtest passing. Timeouts, errors, crashes, missing implementations and skips remain in the denominator. A focused pair never updates the full score. A lead in a single area or priority column does not meet the overall target.

The public nightly is a comparison point. The [original local revision](https://github.com/servo/servo/tree/eeea6a92549526fd70a8550caf68e0695ec1256f) matches the Servo source used in the Blitz experiments. The [current revision](https://github.com/servo/servo/tree/d7997db4110b8e2e0470c4d8ee2c73c67105bad5) was pinned from Servo main on 21 December 2026 at 12:12 UTC. Compare local patches on the same machine and revision.

## Reproduce the comparison

From the repository root, run these commands with Python 3.9 or newer.

```sh
python3 scripts/servo_score.py --check
python3 -m unittest discover -s tests
mkdir -p .runs
python3 scripts/servo_score.py --queue > .runs/servo-queue.txt
```

The [compressed reference](results/reference.tsv.gz) keeps the nightly status and each comparison browser’s pass flag per URL. The script verifies its SHA-256 and the sorted URL inventory before generating the tables. The inventory hash covers one URL including its leading slash and trailing newline per line. The queue omits tests that no stable browser passes. The full run retains them.

To rebuild the reference, download each `raw_results_url` in [browsers.json](results/browsers.json) to a directory as `servo.json`, `ladybird.json`, `chrome.json`, `safari.json` and `firefox.json`. The script accepts compressed or uncompressed reports, checks each uncompressed hash, browser version and WPT revision, and rejects duplicate or missing URLs.

```sh
python3 scripts/servo_score.py --import-reports .runs/servo-reports
python3 scripts/servo_score.py --check
```

## Comparing the Servo revisions

The [rebase table](results/progress.md#focused-rebase-comparison) holds the same 144 local stages through `columnlegend` constant. The [four upstream changes](https://github.com/servo/servo/compare/eeea6a92549526fd70a8550caf68e0695ec1256f...d7997db4110b8e2e0470c4d8ee2c73c67105bad5) affect WebRTC configuration, WebGL extension handling and an opt-in storage SQL check. The two files shared with our patches at the cutoff are `Bindings.conf` and `ports/servoshell/prefs.rs`. They change different entries. None of the 159 stages through `svgroot` was superseded. Both pins use the same Stylo, Taffy and WPT revisions.

Use separate output directories for each revision. Add `--build` to each replay command to save the four binaries.

```sh
for stage in base columnlegend
do
  python3 scripts/replay_servo.py --previous --out .runs/servo-old --through "$stage"
  python3 scripts/replay_servo.py --out .runs/servo-new --through "$stage"
done
python3 scripts/servo_score.py --rebase-urls upstreamfocus > .runs/upstream.txt
python3 scripts/servo_score.py --rebase-urls pincontrol > .runs/overlap.txt
python3 scripts/servo_score.py --rebase-changes rtcconfig
```

Pass each URL list to the [focused runner](#replay-a-patch) for each binary. The 123 upstream cases cover WebRTC, WebGL, WebXR, storage, Web Storage and IndexedDB. The 75 overlap cases come from the eight stages that touch the two shared files. For each stage we took the ten URLs with the lowest SHA-256 of the UTF-8 path without its leading slash, then removed duplicates. Our series retains 37 extra pages and 181 extra assertions on both pins in this selection.

Two diagnostics use different settings. `rtcconfig` reruns the WebRTC subset with `--binary-arg=--pref=dom_webrtc_enabled=true`, matching Servo's WebRTC test preference. `glfocus` mounts `tests/wpt/webgl/tests` from Servo under `/_webgl/` as an additional wptrunner manifest with empty metadata. The new storage check passed all 16 cases on both new binaries with `--headless --temporary-storage --exit --check-storage-sql-conformance about:blank`. The old pin lacks this command. None of these diagnostics counts toward the full score.

The [original trees](previous.json) also preserve replay of the first 159 patch pairs. On a separate 590-page control through `svgroot`, the old and new patched builds each passed 376 pages with identical assertion results. Full runs from `base` through `tryorder` use the original pin. Later runs measure the combined change in upstream and local code.

## Patch series

[Focused results](results/focused.md) compare consecutive builds. Each [stage](pins.json) records the Git trees of all active sources, including unchanged trees. These patches are local experiments against the pinned MPL-2.0 sources. Keep their upstream license and author notices when rebasing.

1. **Selectors** wires Servo's experimental preference to the existing Stylo `:has()` parser. [Jonathan Kingston’s Copse experiment](https://github.com/copse-dev/stylo/commit/8f3d7f370b3c021936e216f80aa52677ad1e2b47) identified the switch. On this pin, enabling parsing alone loses passing assertions under mutation. The patch uses existing selector flags, coalesces shared ancestor and sibling paths per restyle and marks dependencies outside a nested selector's search path. A parent flag avoids searching previous siblings on unrelated child mutations. Drop both halves when Servo handles these invalidations. Recheck nested `:is()`, `:not()`, sibling insertion and removal, and `has-complexity.html`.
2. **Canvas** uses the HTML unsigned integer parser for the aspect ratio hint. Bitmap defaults still apply to the surface. Missing or invalid attributes supply no hint. Remove this when explicit, zero, invalid and absent dimensions agree with `canvas-aspect-ratio.html` and flex sizing under containment still passes.
3. **Containment** uses the existing layout and overflow paths for `contain: layout` and `contain: paint`. It handles stacking contexts, containing blocks, clipped overflow, baseline isolation before flex layout and changes to the box tree. Remove covered pieces as Servo implements them. Check `will-change`, replaced elements and dynamic changes alongside the main CSS Containment cases.
4. **Sizing** wires Stylo's existing logical and physical intrinsic size properties to Servo's containment preference. Apply the override to the affected axes in intrinsic and final layout. Retire this as each formatting context implements size containment.
5. **Orthogonal flows** resolve a block's available size in its own writing mode. Use the initial containing block as the fallback and invalidate affected contributions on a viewport change. Recheck floats, nested orthogonal blocks and existing native widgets before removing the fallback.
6. **Propagation** stops body writing mode, direction, overflow and background propagation at containment boundaries. Remove this when dynamic changes also update the root and viewport.
7. **Absolute sizing** runs the existing positioned axis solver in the positioned box's writing mode. Recheck orthogonal insets, alignment, replaced boxes and floats when rebasing.
8. **Skipping** handles hidden contents, including paint traversal, positioned descendants and visibility queries. It preserves geometry needed for forced layout. The Stylo half adapts the [Blitz property definition](../stylo/patches/0002-content-visibility.patch). Keep separate tests for slotted top-layer boxes. Offscreen skipping for `content-visibility: auto` remains open. Auto contents currently remain relevant.
9. **Box reuse** rejects a cached block when a change in writing mode switches it between shared and independent formatting contexts. Keep the dynamic body propagation test when removing this guard.
10. **Grid tracks** preserve an explicit intrinsic override, even zero, in the presence of explicit tracks. Recheck both axes before dropping it.
11. **Remembered sizes** track opted-in boxes using weak references and update their logical sizes at rendering and ResizeObserver steps. Forced queries do not record a new size. Drop this when Servo preserves each remembered axis across reconstruction and clears it on opt-out or disconnection.
12. **Single-axis scrolling** preserves `clip` on the non-scrolling axis in Servo. It uses per-axis scrolling, keyboard chaining, flex minimum sizing and baseline checks. Remove both halves once Servo handles the [overflow computation](https://drafts.csswg.org/css-overflow-3/#overflow-properties) through painting and input.
13. **Inline ratio transfer** applies definite block constraints to non-replaced boxes outside the intrinsic content cache. Retain the min-content floor for automatic minima where required. Recheck overflow and aspect-ratio cases together.
14. **Select labels** keep the single-line native button label from adding a row when it has little space. Drop when the internal flex item shrinks and clips correctly in a narrow control.
15. **Block aspect ratios** use Servo's non-replaced ratio resolver for blocks in the same formatting context. Retire when this path supplies the same ratio as the independent formatting context path.
16. **Grid items** use Taffy's existing axis transposition when measuring and laying out orthogonal items in Servo. The container adapter for nested grids still uses physical style properties. Recheck percentage-sized children with and without replaced content, positioning, baseline alignment and nested grids before extending or retiring this conversion.
17. **Counter CSSOM** ties Stylo's existing parser and validation to the experimental counter preference and implements CSSCounterStyleRule. The rule gate adapts the [Stylo experiment](../stylo/patches/0001-enable-counter-style.patch). Recheck setter validation, rule replacement, layers and live mutation before dropping it.
18. **List ordinals** feed HTML start, reversed and value hints through the existing cascade and reflect the ordered list attributes. Recheck invalid values and author overrides when Servo provides these hints.
19. **Counters** resolves scopes in flat tree order before parallel box construction. It records generated strings for consumers and marks paths to changed boxes. A second pass handles reversed counters with no explicit initial value. The implementation adapts [Blitz's counter work](../blitz/patches/coverage/0004-generated-counters.patch) including [@GoCoder7's contribution](https://github.com/DioxusLabs/blitz/commit/71dad495dff04ac11cbf9d34b575071094b513af) and [containment changes](../blitz/patches/coverage/0006-counter-containment.patch). Retire as Servo handles scoped resets, implicit list items, display changes and dynamic renumbering.
20. **Symbols** shares the same formatter for counter(), counters() and markers. Markers keep their own affixes even when falling back. The formatter bounds repeated output and follows references iteratively. It uses Servo's existing ICU grapheme segmenter for padding. See the [Blitz descriptor work](../blitz/patches/coverage/0015-counter-descriptors.patch). Recheck fixed offsets, negative values, ranges, cyclic references and shadow roots on rebase.
21. **Calculated descriptors** adapts the [Stylo patch](../stylo/patches/0004-calculated-counter-descriptors.patch) for this revision. Resolve font-dependent values in the device's initial context and check computed additive weights. Remove once Stylo and Servo handle those expressions together.
22. **Built-in styles** adds 38 rules at user-agent origin to the existing decimal implementation. The same stylesheet parser and formatter handle author overrides. The kana orders follow the [Blitz implementation](../blitz/patches/coverage/0012-kana-counters.patch). Check alphabetic, numeric and additive systems, including the Hebrew exceptions, before retiring individual rules.
23. **International styles** parses 134 additional [W3C ready-made styles](https://github.com/w3c/predefined-counter-styles/blob/0705852c9edacef11520e7b30a9dfc1b283c9b8c/index.html) once, on demand. The derived stylesheet credits Richard Ishida and the W3C, describes its changes and preserves the W3C Software and Document License. Author and user rules still take priority. Remove individual definitions as the UA stylesheet gains them.
24. **Names** maps legacy East Asian names to their canonical forms in references and cascade lookup. The rule prelude keeps the name the author wrote. Recheck both serialization and the name used by a list before removing these aliases.
25. **East Asian systems** groups decimal digits in fours for Chinese, Japanese and Korean. A shared formatter handles zeroes, omitted ones, group separators and formal variants. Recheck negative signs, list suffixes and fallback at the limits of Servo’s counter range.
26. **Ethiopic** processes digit pairs and elides ones before the hundred and ten-thousand signs. Replace it when the shared formatter supports those groups.
27. **N’Ko** places the combining dot on the last digit of ordinal counters. Recheck both dot positions when removing the special case.
28. **Minimum counters** preserves the signed 32-bit minimum for ordinary counters and HTML list starts. Keep the sentinel for reversed resets until they have a separate representation.
29. **Cycles** stops a circular `extends` chain at the first participating rule. Only that rule’s own descriptors and those before it can contribute. Retain the bound on reference chains when rebasing.
30. **Disclosure markers** use inline-end for closed markers and block-end for open ones. Check both axes and directions before retiring the physical-side conversion.
31. **Tree scope** uses Stylo’s tree-scoped cascade levels for named styles in lists and generated content. Resolve each fallback or extension in the declaring rule’s tree. The layout API keeps the shadow root opaque. Keep the tests for outer `::part()` rules, shadow overrides and cross-tree fallbacks together.
32. **Container types** apply size containment on the requested axes and establish a formatting context. Recheck floats, stacking, changes to the type and which boxes are eligible when Servo handles these directly.
33. **Container rules** reuse Stylo’s parser and condition matching and expose CSSContainerRule. Size dependencies mark flat-tree paths. After layout, Servo publishes the eligible content-box dimensions to a sparse map on the document. This lets lazy pseudo-elements match against completed sizes without borrowing a box being rebuilt. Check nested queries, display changes and both marker crash cases before replacing this feedback loop.
34. **Style queries** use the container’s computed custom properties, including substitution and registered values. The existing experimental preference controls this feature. Retire this stage as Stylo provides it to Servo.
35. **Container units** find the closest eligible container separately on each axis and fall back to the small viewport. Lookup is iterative. Keep the tests for vertical writing modes, nested names and contexts that require computationally independent lengths.
36. **Depth** limits feedback according to the number of enclosing containers with an overall limit of 64 passes. That allows the 50-level dependency chain to settle without giving shallow cycles the same budget. Retire this guard once layout can resolve the queries in dependency order.
37. **Cyclic padding** uses the orthogonal intrinsic measurement before resolving percentage padding. It holds the resulting contribution across the final size-query restyle for this reflow. Recheck both the initial layout and a subsequent resize when replacing this measurement path.
38. **Block stretch** applies explicit stretch to the child’s block axis when that is the parent’s inline axis. Keep the automatic inline sizing rule separate. Check the last item in both directions of each orthogonal block alignment case.
39. **Alignment edges** compares the actual physical starts of the subject and alignment container for `self-start` and `self-end`. Both in-flow and positioned boxes use the same helper. Check inline and block alignment across opposite block progressions before removing it.
40. **Image sizes** applies the [HTML default rule for images](https://html.spec.whatwg.org/multipage/rendering.html#images-3) with auto sizes. The attribute match is ASCII case-insensitive and the containment declaration has UA priority. The intrinsic fallback remains overridable. Retire when Servo includes that rule.
41. **Grid areas** let Servo resolve the fallback aspect ratio of a replaced item when both dimensions come from the grid or specified sizes. Taffy can otherwise transfer a fallback too early. Preserve ratio transfer for one-axis stretch, auto margins and percentage maximum sizes on rebase.
42. **Orthogonal grids** use definite available inline space for grids and flex containers. Orthogonal block containers retain their shrink-to-fit calculation. Recheck auto-fill repetition inside floated and in-flow vertical parents before retiring this distinction.
43. **Logical grid axes** adapt the container, children and grid areas to Taffy's horizontal coordinates at the layout boundary. Drop when Taffy accepts the original writing modes. Check logical padding, scrollbars and absolute positioning together.
44. **Grid self-alignment** resolves physical and self-relative edges, including inherited defaults. Recheck bidirectional and orthogonal items before retiring.
45. **Grid contributions** measure an orthogonal child in its own axes while percentages keep their grid-area basis. Drop with native mixed-axis sizing.
46. **Grid lanes** route the experimental display type through Taffy's existing grid lanes algorithm. Keep the default preference off until the layout and CSSOM results agree.
47. **Grid lane tracks** retain used track positions for resolved style and absolute positioning. Drop once Servo consumes Taffy's detailed lane information upstream.
48. **Intrinsic auto-repeat** enables the [Grid Level 3 grammar](https://drafts.csswg.org/css-grid-3/#auto-repeat) behind the grid lanes preference. Retest invalid combinations and ordinary grids when Stylo adds it.
49. **Lane direction** connects the parsed axis and reversal flags to layout. Check changes to the property after initial layout.
50. **Lane packing** passes dense placement through Taffy's existing flag. Retire when both sparse and dense placement work with explicit lines.
51. **Track reversal** changes lane selection from the track end. Recheck unequal heights, ties and right-to-left placement when Taffy implements it.
52. **Fill reversal** positions items from the opposite stacking edge. Check overflow, absolute items and the combination with track reversal before removing it.
53. **Flow alignment** resolves flow-relative edges against the chosen axis and reversal. Recheck the legacy flex keywords, computed values and logical start and end together.
54. **Repeat percentage basis** supplies available inline space for percentage min/max constraints during shrink-to-fit. Keep the unresolved intrinsic cache separate. Recheck dynamic containing block changes when removing the extra measurement.
55. **Orthogonal repetition** distinguishes stretch constraints from intrinsic grid sizing. Recheck auto-fill after changing an orthogonal parent's size.
56. **Subgrid syntax** connects Stylo's existing [subgrid](https://drafts.csswg.org/css-grid-2/#subgrids) preference to Servo's experimental features. Apply with the layout stages below. Enabling syntax alone changes fallbacks.
57. **Shared tracks** lend a view of the placed span and line names to the child grid. Servo converts them to its track list in the child's writing mode. Retire with native subgrid track sharing.
58. **Shared names** bound fixed and auto-fill repeats by the parent span. Test empty groups and very large repeat counts on rebase.
59. **Placement limits** use hypothetical implicit lines during placement and then clamp to the shared tracks. Check out-of-range and negative lines.
60. **Resolved subgrid style** serializes the local line groups, including trailing empty groups. Retire once inherited names no longer leak into resolved values.
61. **Subgrid edges** charge margins, border and padding at outer lines and distribute the difference between child and parent gutters. Check asymmetric and percentage gaps.
62. **Shared-axis alignment** stretches the item in each shared axis and leaves independent sizing in the other. Recheck auto margins and preferred sizes.
63. **Subgrids in lanes** supply the placed span before measuring the stacking axis. Auto-placed items omit inherited names. Recheck named lines on both lane axes.
64. **Shared column widths** update a child's available inline sizes before intrinsic row measurement. Check text wrapping and nested grid resize.
65. **Initial measurement** supplies the placed span before sizing. This prevents the previous layout's tracks from affecting the next measurement.
66. **Fixed tracks** expose definite lengths during that measurement. Leave percentage tracks indefinite until their basis is available.
67. **Subgrid containment** uses Servo's existing formatting context boundary when choosing shared axes. Check size containers and dynamic changes to containment.
68. **Intrinsic track contributions** pass sizes from shared tracks back to intrinsic parent tracks before expansion. This is still an approximation for spanning descendants. Retire when Taffy sizes descendants as part of the parent grid.
69. **Subgrid measurement reuse** keeps one previous set of shared inputs with Servo's intrinsic size cache. Clear it with the cached measurement. Retest repeated resizes at several depths if the cache changes.
70. **Overlapping gutters** preserve the parent's track positions when a wider gap would require negative track sizes. Adjust interior edges after alignment. Recheck both directions and items spanning the full width.
71. **Empty shared tracks** avoid adding interior gap offsets to zero contributions. The outside edges still include the subgrid's insets. Check oversized gaps and empty cells when rebasing.
72. **Grid item sizing inputs** reuse the existing item data for final placement. Read self-alignment again because grid lanes override it for measurement. Retire when Taffy avoids the duplicate conversions. Include the grid lanes stretch tests.
73. **CSS Shapes** enables Stylo's existing three properties behind Servo's experimental preferences. Drop the switches when the properties ship.
74. **Float reference boxes** reuse the existing persistent float bands for line placement. The bands diverge only at the first shaped float. Keep the original margin boxes for float placement, clearance and independent formatting contexts.
75. **Inset contours** resolve percentages and reduce crossing insets proportionally. Recheck asymmetric reference boxes when rebasing.
76. **Shared geometry** moves the existing clip-path ellipse and circle calculations into layout. Retire the extraction when both callers can use upstream geometry.
77. **Curved floats** intersect a line with the curves spanning its block range. Search from the first prefix whose lowest edge can still intersect. Check both writing directions and unequal radii.
78. **Rounded boxes** reuse the display list's radius normalization and offset calculations. Recheck rounded insets and margin corners.
79. **Shape margins** expand circular corners directly and solve for the offset on elliptical corners with a bounded search. Retire when upstream handles unequal axes and percentage margins.
80. **Polygons** project the edges intersecting a line onto its inline axis. Recheck horizontal edges and negative offsets when changing the projection.
81. **Polygon margins** move the segments outwards and include the round joins at their endpoints. Check sloped edges and both float directions.
82. **Line retries** narrow the interval between a rejected line and the next fit along a curve. Retest a line wide enough to fit only partway down a float.
83. **Linear gradients** use the existing direction and stop resolution to find opaque intervals. Check repeating patterns and threshold changes before dropping this.
84. **Radial gradients** share paint geometry for opaque centers with a transparent exterior. Keep these tests when replacing the ellipse shortcut with general image support.
85. **Half-border boxes** use half of each border width for float and clip geometry. The [corner convention](https://github.com/w3c/csswg-drafts/issues/14794) is tentative. Recheck the two radii references on update.
86. **Contour storage** keeps the corners inline and shares polygons and gradient intervals across float snapshots. Retest repeated layout when retiring this representation.
87. **Shape commands** enable Stylo's path and shape grammars for experimental float shapes. Remove when both functions parse and serialize on the upstream pin.
88. **Path contours** convert Stylo commands to Kurbo geometry and reuse the polygon projection. Preserve line commands during path conversion. Retest relative, curved and multiple subpaths before replacing the approximation.
89. **Zero-width lines** retain their offset at an oversized float's edge in either direction. Recheck independent formatting contexts before retiring the distinction.
90. **Style queries** reject random dependencies at computed value time. Drop once Stylo tracks this through value substitution.
91. **Rectangular floats** skip shape calculations when the float has no active exclusion shape. Keep an ordinary-float timing check on rebase.
92. **Anchor syntax** connects Servo's existing property preference to the experimental shell configuration. Drop when upstream enables this group.
93. **Typed attributes** propagate random dependencies through attribute parsing. Retest container style queries when rebasing.
94. **In-flow anchors** collect border geometry only when a positioned descendant needs it. Resolve inset functions in containing block coordinates.
95. **Positioned anchors** visit existing dependencies before later boxes. Preserve parallel layout where those dependencies are absent.
96. **Declaring trees** recover the scope of an anchor name from its declaring cascade level. Replace when layout gets scoped names directly.
97. **Named boundaries** walk flat-tree scopes, including elements with no box. Retain display-contents and slot tests on rebase.
98. **Outer scope matching** permits a reference to an ancestor tree's names according to [CSS Scoping](https://drafts.csswg.org/css-shadow-1/#tree-scoped-name). Keep the reverse direction isolated.
99. **Size references** resolve anchor sizes in insets and margins, including fallback chains. Retire when the common style resolver accepts box geometry.
100. **Box constraints** resolve anchor sizes before normal preferred, minimum and maximum sizes. Keep the existing box-sizing conversion.
101. **Position areas** choose physical tracks before resolving percentages. Recheck writing modes and overflow.
102. **Anchor centering** resolves auto offsets and aligns with the default anchor on the requested axes.
103. **In-flow alignment** uses center for anchor-center in flex and grid layout, with no anchor lookup.
104. **Area fallbacks** check available space before laying out positioned children. Replace with upstream option selection when available.
105. **Named options** reuse Stylo's position-try cascade for rules and flips. Bound the number of candidate styles examined.
106. **Option ordering** compares usable dimensions and preserves source order for ties. Keep the ordering and dynamic cases on rebase.
107. **Top layer** orders dependent positioning by the existing top-layer painting order. Recheck modal and popover cases.
108. **Math functions** substitute references and fallbacks on a copy of the calculation. Leave the shared cascade intact.
109. **Resolved style** reports used lengths from the positioned fragment for CSSOM queries. Drop when upstream uses the same style for both paths.
110. **Dependency flag** records whether a box may query anchors and updates that flag on style repair. Keep the resize measurement when rebasing.
111. **Rule changes** invalidate positioning during the existing restyle walk when fallback rules change.
112. **Viewport scrolling** attaches the affected axes to the existing scroll tree. A sticky frame holds the other axis still when needed.
113. **Focus scrolling** follows an anchored fixed subtree when bringing a target into view. Preserve ordinary fixed boxes and scrollParent semantics.
114. **Bounded sizes** eliminate options that overflow their minimum even before layout. Use cached inline measurements when the block size is bounded.
115. **Column filling** parses the three fill modes behind the experimental multicol preference.
116. **Break properties** support column and page keywords and translate legacy page-break shorthands. Keep the shorthand and invalid-value cases.
117. **Paragraph limits** parse positive inherited orphans and widows counts using Stylo's integer type.
118. **Column width** establishes the available inline size before laying out a flow. Replace with upstream column sizing once both percentages and auto counts agree.
119. **Line placement** distributes existing complete line boxes without laying out the text a second time.
120. **Sequential columns** respect definite, maximum and indefinite block sizes when filling in order.
121. **Floats** use the column's available width and carry clearance into the content height.
122. **Block balancing** searches the existing border edges for a usable height. Recheck forced breaks and margins when upstream fragments blocks.
123. **Intrinsic sizes** include widths and gaps in shrink-to-fit layout. Ignore indefinite percentage gaps at this stage.
124. **Spanners** use the full inline size for blocks spanning the formatting context.
125. **Rows** lay out runs of spanning children together and balance the content between them.
126. **Scope** stops spanners crossing a containing block for fixed descendants.
127. **Block continuations** retain the box tag, style and outer margins. Cap extra fragments from tiny columns and extreme heights.
128. **Fragmented anchors** use the union of same-element fragments. Keep pseudo-elements distinct.
129. **Positioned descendants** contribute to balancing when their containing block participates. Recheck partial relayout after a resize.
130. **Outside markers** stay beside the first spanning list child.
131. **Rule properties** use the existing Stylo preference alongside experimental columns.
132. **Rule painting** uses the occupied gaps, logical coordinates and WebRender border sides. Keep the ridge and groove comparisons.
133. **Rule serialization** shares Stylo's directional border parser and serializer. Drop when the upstream shorthand omits default components.
134. **Break avoidance** moves a box to a fresh column before allowing a necessary split. Keep its leading margin in the minimum height.
135. **Row properties** parse column height and wrapping and reset them via the columns shorthand.
136. **Overflow rows** account for the row gap and wrapping direction. A zero-height row still makes progress.
137. **Height alone** establishes a single column per row when count and width are automatic.
138. **Spanner placement** moves content past a row gap when a spanning block protrudes into it.
139. **Continuous blocks** use the exact balanced height when there are no gaps or prohibited breaks. Keep the resize check on rebase.
140. **Fractional progression** rounds each column's final position independently. Recheck the far edge over hundreds of columns.
141. **Paragraph splitting** groups lines at allowed break opportunities and keeps the original line positions intact for reuse.
142. **Sibling breaks** keep adjacent blocks together where a column break is discouraged and both fit.
143. **Size containment** retains the intrinsic contribution of an empty column set unless a size override replaces it.
144. **Fieldsets** keep the first in-flow legend outside the columns. Drop this when upstream lays out the anonymous fieldset content box.
145. **Standalone SVG** sends SVG navigations through the XML parser while preserving image decoding for image consumers.
146. **Object store options** normalize the legacy key arguments and the dictionary form of bulk reads. Preserve count conversion and exception order when upgrading.
147. **Record snapshots** reuse the same SQL query for values, keys and records. Drop when object stores expose `getAllRecords()` and support reverse reads.
148. **Editing joins** move the first line across a deletion boundary. Existing editing commands preserve the authored white space and keep the remaining lines in their original block.
149. **Sliced decorations** keep the block-start and block-end borders and padding on their respective fragments.
150. **Request sources** expose the originating store, index or cursor. Cursor iteration retains its original opener.
151. **Cloned decorations** subtract repeated edges when counting continuations and placing the next box.
152. **Storage shutdown** propagates disconnection through the existing reply channels and finishes failed queue entries. Keep the disconnected-channel test.
153. **Database deletion** waits for outstanding worker connections to close before removing their files.
154. **SVG scripts** share HTML script preparation, policy checks, loading and scheduling. Detached and imported scripts from inert parsing must stay inert, including SVG in HTML fragments.
155. **Parallel boxes** split leaf children at column boundaries within the same cap on additional fragments. Grid metadata stays on the first fragment.
156. **Media initialization** reports a missing decoder on the dummy player and releases the pending load through the existing error path. Keep actual playback tests in the checks.
157. **Text direction** shares a resolved direction between `:dir()` matching and layout, including auto direction, shadow hosts and assigned nodes.
158. **Direction changes** skip neutral text appends and unaffected subtrees and check both parents on moves.
159. **Document root** returns the SVG document element through the existing downcast, including null for HTML roots.
160. **Index writes** extract keys from the structured clone, handle multi-entry keys and update a record's index entries together with the record.
161. **Index reads** use index order for individual and bulk value and key lookups.
162. **Index creation** snapshots the definition and extracts existing record keys in the owning realm. Keep the abort and completion checks from stage 166.
163. **Cursor iteration** seeks from the previous position or a validated explicit key. Unique cursors skip the previous equal-key group.
164. **Media candidates** track the selection position as source children change and deliver errors through the media task queue.
165. **SVG geometry** adapts Jonathan Kingston’s Copse [shape](https://github.com/copse-dev/servo/commit/fdbfe675891dd18b09f31129af042141d6bd605a) and [path](https://github.com/copse-dev/servo/commit/521444718094147eb8fa2c68e940f798137c766f) work. Length and point queries share the same path traversal.
166. **Upgrade completion** claims an aborted transaction once, even when the backend replies to both a commit and an abort.
167. **Request events** keep the request as the target through the transaction and database. The existing node and shadow retargeting rules still apply to DOM trees.
168. **Nested column tracks** split eligible descendants at the parent's column edges. Keep the recursion and fragment limits and the margin check in stage 180.
169. **SVG styles** adapt Jonathan Kingston’s [Copse stylesheet work](https://github.com/copse-dev/servo/commit/323f4795f05cdedd001efa7b5f156fe90d04832a) to the shared HTML and SVG style machinery. Recheck policy enforcement, sheet order, mutation and removal together.
170. **Responsive images** select a candidate in one pass. Preserve the first equally suitable candidate and handle an empty source set.
171. **HTML documents** account for document elements and doctypes inserted by script during parsing. Foster parenting respects document child constraints.
172. **Parser reparenting** stops if a reaction has moved a formatting element into the subtree being moved. Keep cycle and mutation cases in the checks.
173. **Registry validation** rejects a foreign global custom element registry even on a document without its own registry.
174. **Port targets** snapshot the destination before serialization can invoke script. Transfer still happens with a disconnected destination.
175. **Router shutdown** detaches ports that other globals may retain before releasing their backing state.
176. **XML aborts** wait for the current token to finish before ending a parser detached during a custom element reaction.
177. **Paragraph insertion** keeps the caret in its editing host if there is no wrappable content. Reuse the existing line break fallback.
178. **Exception messages** avoid invoking object conversion hooks while reporting a thrown value. Keep the original exception if formatting a primitive fails.
179. **Native promises** use SpiderMonkey's executor-free creation path when Servo itself resolves or rejects the promise.
180. **Trailing margins** keep nested boxes with end margins in block placement. A margin discarded at a soft break cannot create an extra column.
181. **Aborted images** release pending listeners on cancellation, including a queued response or a multipart stream the decoder cannot process.
182. **Empty frame responses** unblock the parent after HTTP 204 or 205 without generating a load event for the canceled navigation.
183. **Frame timing** captures the requested URL for container-initiated navigations. Recheck canceled responses and changes to the document base URL.
184. **Option growth** avoids rescanning a whole select for each new blank option. Keep the first enabled option's selection logic and the live collection and index checks.
185. **Opaque ancestors** retain nonmatching origins when evaluating frame policies. Check enforced and report-only dispositions separately.
186. **Violation samples** count UTF-16 code units and stop at a scalar boundary. Check BMP and supplementary characters at the truncation boundary.
187. **WebDriver modifiers** distinguish explicit Shift from the Shift synthesized for text and release normalized modifier keys once.
188. **Implicit registries** represent the document default without allocating per-element registry storage. Scoped and explicitly null choices stay distinct.
189. **Creation options** validate the registry supplied to createElement and createElementNS before choosing a definition.
190. **Shadow registries** carry the root's choice through insertion and initialization.
191. **Cloning and import** preserve scoped registries and resolve global registries in the destination document.
192. **Constructor lookup** tracks the active custom element registry through nested constructor calls.
193. **Definition lookup** checks the definition's local name. Include disconnected upgrade candidates.
194. **Selection filtering** follows the flat tree when resolving user-select. Walk ancestors iteratively.
195. **Selection movement** maps transformed text back to DOM endpoints. Use a single layout snapshot for a modify operation.
196. **Registry adoption** updates document defaults without replacing a scoped registry.
197. **Registry reflection** maps the string property `htmlCustomElementRegistry` to the `customelementregistry` content attribute.
198. **Null registry markers** survive insertion into a tree with a default registry.
199. **HTML fragments** use the context registry before insertion can enqueue upgrades.
200. **Parser insertion** resolves the intended parent's registry when a fresh candidate enters the tree.
201. **Filtered fragments** keep the temporary document inert until filtering completes. Nested shadow and template contents keep their own scopes.
202. **Input completion** delivers the pending notification after event dispatch even if the handler removes its own frame.
203. **Reaction order** queues upgrades of surviving custom elements before disconnected callbacks from the old children.
204. **Declarative templates** use the same element and attribute filters during parsing and tree sanitization.
205. **Document order** processes scoped registry documents in association order when upgrading definitions.
206. **Inert images** defer image selection until the existing adoption steps can resume it in the destination.
207. **Sanitizer options** copy caller-owned configurations before removing unsafe entries for safe parsing.
208. **Document parsing** shares its sanitizer with declarative template handling during parsing.
209. **Construction attributes** apply filtering to the is value and registry marker before element creation can act on either.
210. **Registry serialization** emits HTML registry boundaries without changing the live attributes.
211. **Element internals** use the effective registry directly now that adoption maintains it.
212. **Constructor returns** use the Web IDL conversion for HTMLElement before inspecting the returned object.
213. **Lazy global registry** delays creation until a caller needs the registry's identity. Keep the implicit default distinct from a detached document or an explicit null.
214. **DNS timing** uses the existing filtered connection timestamp when there is no separate lookup interval.
215. **Module fetches** use the script initiator in the resource timing entry.
216. **Image inputs** retain the identity of the initiating form control without changing how ordinary images are reported.
217. **Single columns** retain the full formatting context height, including floats, when there are no forced breaks.
218. **Client rectangles** use the split pieces recorded while building the display list. Unfragmented documents keep the original lookup.
219. **Offset geometry** uses the first fragment for position and the union of fragments for size.
220. **Spanning elements** end a balanced multicol line even when the container otherwise fills sequentially.
221. **Sequential columns** use the in-flow border edge for placement when an absolute descendant overflows.
222. **Calculated numbers** clamp early numeric and integer results using the range carried by the calculation.
223. **Overflow wrapping** respects grapheme boundaries and shaped clusters while reusing glyph slices.
224. **Intrinsic text sizes** account for the wrap opportunities that affect min-content width.
225. **Physical alignment** resolves left and right in grid and flex formatting contexts with the same writing-mode logic.
226. **Legacy word breaking** enables Stylo’s `word-break: break-word` value under the experimental feature flag. Use the same behavior as `overflow-wrap: anywhere` even when an element overrides overflow wrapping.
227. **Inline line breaking** uses the line-break and word-break values on each run. A cursor per distinct policy preserves surrounding text for ICU.
228. **CSS keywords** expose identifiers through CSSKeywordValue.
229. **Unparsed values** preserve variable references and their fallback lists. Serialization walks an explicit stack and bounds expansion.
230. **Unit values** use Stylo’s numeric dimensions and conversions.
231. **Numeric factories** provide the CSS namespace functions for supported units.
232. **Math objects** retain typed operands and expose them as numeric arrays.
233. **Arithmetic** uses dimensional checks and compatible-unit conversions.
234. **Numeric parsing** uses the CSS math grammar.
235. **Style value parsing** respects the target property and any list structure.
236. **WebIDL unions** accept the undefined arm only for an undefined argument.
237. **Declared property maps** read and write CSS declarations for elements and rules.
238. **Computed property maps** share layout queries with computed style.
239. **Images** retain image values through a typed property map.
240. **Transform lists** expose components and matrix operations.
241. **Translations** preserve length and percentage operands.
242. **Rotation and scale** reuse the geometry matrix code.
243. **Skew** supports both axes together or separately.
244. **Perspective** accepts typed lengths and the none keyword.
245. **Parsed transforms** return their component list through CSSStyleValue.
246. **Numeric sums** convert the requested units and retain the remaining dimensions.
247. **Property registration** invalidates styles affected by a new initial value or inheritance rule.
248. **Indexed lengths** honor the context required by inherited WebIDL length getters.
249. **Computed property names** follow the current layout snapshot.
250. **Dimensions** preserve typed units for properties including frequencies.
251. **Typed zero** must have a unit compatible with the property grammar.
252. **Shorthand reads** use the existing declaration map.
253. **MathML inline styles** share the element style interfaces.
254. **Registered properties** distinguish specified tokens and typed computed values.
255. **Property lists** keep objects rooted until parsing and map access have completed.
256. **Unparsed lists** maintain rooting order when a fallback cannot be converted.
257. **Operand lists** avoid repeated insertion ahead of an existing sum or product.
258. **Fallback whitespace** preserves spaces exposed by Typed OM.
259. **Comments** preserve token boundaries when omitted from a value.
260. **Relative units** can be converted to themselves without a layout basis.
261. **Direct sums** reduce compatible units in source order.
262. **Clamp** uses the same bound ordering as CSS calculations when the minimum exceeds the maximum.
263. **Transform roots** are released in reverse order if component construction fails.
264. **Grid padding** chooses once between normal and orthogonal percentage resolution for all four sides.
265. **Grid axes** borrow the original size constraints in the item’s writing mode. Only measurement inputs and the padding and border sums need to be transposed.
266. **Canvas shadows** paint a colored, offset copy of the source alpha before the source. Limit Gaussian blur to the renderer’s available coordinates and preserve existing pixels and clips across flushes.
267. **Canvas pattern sources** apply the tile boundary and global alpha to the source before compositing it over the canvas clip.
268. **Filtered child indices** expose Stylo’s `:nth-child(An+B of S)` and `:nth-last-child()` matching in experimental builds and recheck sibling groups whose membership can change.
269. **Sibling-dependent styles** recheck descendant subjects after a sibling mutation and track structural dependencies for direct children of a shadow root.
270. **Implicit anchors on pseudo-elements** use the originating element’s box for automatic anchor queries and for normal queries with a position area.
271. **Clipping of filtered groups** preserves source pixels outside an inherited clip until the filter has computed the group’s output.
272. **Breaks on outer grid rows** propagate to the grid’s column boundaries before balancing.
273. **Parallel fragmentation flows** continue visible descendants past a fixed block while letting later siblings start at its border end.
274. **Sibling restyle precision** preserves the sibling and shadow-tree fixes while avoiding descendant matching for direct forward and edge rules.
275. **Forced flex breaks** propagates forced breaks from flex lines and honors interior column boundaries during balancing and placement.
276. **Retained column styles** shares the current computed values with continuations across repaint-only changes.
277. **Sliced column decorations** paints repeated backgrounds and shadows using the joined geometry of the original box.
278. **Root filter groups** paint the authored canvas background and the root foreground in one isolated group.
279. **Single-inset area alignment** aligns an anchor-positioned box toward the specified edge when the opposite inset is automatic.
280. **Conditional hiding on overflow** suppresses painting and hit testing when a positioned box still overflows after fallback placement.
281. **Screen color media queries** report the precision and palette of Servo’s RGB output.
282. **NodeIterator removal** keeps traversal on surviving nodes when a filter removes a subtree.
283. **Object data URLs** resolve the data attribute against the object’s current document.
284. **XML decoding errors** stop the XML input stream at the first invalid byte sequence.
285. **Iframe SVG documents** return the active SVG document from an iframe when the parent can access it.
286. **Parser completion callbacks** notify the tree sink for every element removed by a bulk pop.
287. **Object child documents** load supported HTML, XML, SVG and text resources in real child browsing contexts.
288. **Object document getters** expose the current child window and the accessible document of an object element.
289. **XML end tag matching** stops tree construction at the first mismatched closing tag.
290. **Zero-size font metrics** keep native font minimums from displacing CSS line boxes.
291. **Keep non-rendering SVG descendants out of CSS box construction.** The outer viewport paints the image while descendant computed display values remain observable.
292. **Invalidate the enclosing SVG image when its subtree changes.** Attribute and child updates use the existing serialization invalidation path.
293. **Implement SVG length values and unit conversions.** Parse and serialize length units, preserving the distinction between CSS units and legacy numeric SVG unit codes.
294. **Connect animated SVG lengths to their owner elements.** Create reflected objects on demand and resolve percentage lengths against their current viewport.
295. **Exclude non-rendered SVG subtrees from focus.** The SVG focus path checks rendering eligibility before honoring links and tab order.
296. **SVG text character counts** expose `getNumberOfChars()` on text, tspan and textPath elements.

In the selector pair the `:modal` fullscreen-exit assertion changed from timeout to failure, and the next assertion changed from not run to timeout. Neither passed on the baseline. The separate fullscreen-removal assertion passed after a timeout. The three `contain-size-replaced-003` media cases crashed on both dummy-media builds. All remain visible in the saved evidence.

### Layout regression checks

The per-patch table includes intermediate losses. The sizing patch temporarily lost two URLs and 64 assertions. Grid tracks, remembered sizes, hidden contents and the single-line label address these cases. Orthogonal flows temporarily lost four URLs. Propagation, absolute sizing and box reuse handle those. Skipping temporarily lost 20 assertions on remembered sizes. Both ratio changes together recover the four lost absolute-sizing assertions.

A separate run from `containment` to `griditems` covered all 12 affected URLs plus 15 controls. The run improved from 13 to 22 fully passing URLs, with 33 assertion gains and no lost passes. Incomplete cases remain in the results even if some assertions improved.

The [combined layout report](results/batches/containment-griditems.json.gz) uses the union of the focused URLs for stages 4 through 15, including the 27 controls and regression cases. The first combined run exposed two more failures in grid items with percentage-sized children. Stage 16 addresses both. A repeat from `containment` to `griditems` went from 3,437 to 4,089 of 5,248 URLs (65.49% to 77.92%). Of 652 gains, 596 are in the Chrome and Safari priority group. There were 897 assertion gains and no lost passes. Seven crashes, 30 timeouts and four errors remained unchanged.

The combined report uses the same format as a focused pair. Its uncompressed SHA-256 is `52f9c6e36941c18975aae67fe68309728df8dee1cbad76ea7844612390ac7ae3`. Use the keys of `before` with a leading slash to rerun this set. Keep the separate grid-item pair for additional subgrid coverage.

### List and counter regression checks

The [combined report](results/batches/griditems-builtin.json.gz) compares `griditems` and `builtin` on 1,045 URLs, including every focused URL for stages 17 through 22 and extra list and reflection cases. It went from 353 to 737 passes (33.78% to 70.53%). There were 384 URL gains, 289 in the Chrome and Safari priority group, and 534 assertion gains. No passing URL or assertion was lost. The uncompressed SHA-256 is `61ef26481bfda2ce6c1605111350a171578ee8f501f0a488d715eac8b9ee9601`.

The symbols patch temporarily lost `descriptor-calc.html`. The calculated descriptor patch recovered it. The mutation reference in `list-marker-counter-style-mutation.html` uses the same custom system as the test, so check literal-text references as well. The constructable stylesheet concatenation test timed out on both builds. The next nine patches cover shadow-scoped rules, circular extensions, numbering systems and marker direction.

The [international styles report](results/batches/builtin-treescope.json.gz) repeats all focused cases in stages 23 through 31 with the earlier list controls. It went from 737 to 954 passes out of 1,046 URLs (70.46% to 91.20%). Of the 217 URL gains, 61 are in the Chrome and Safari priority group. There were 37 assertion gains and no lost URL or assertion. The stylesheet concatenation timeout persisted. The uncompressed SHA-256 is `8b157383e9f02556b6ad263e42480d3a7755a6f23529a727015c484d709435c2`.

The optional styles contribute to the full inventory even where Chrome or Safari lacks them. Gaps include numbers outside Servo’s signed 32-bit range, the Hebrew nested-counter range and spacing around disclosure markers. The tests for some extended systems use values beyond the engine’s counter range. Keep the existing range checks until the underlying representation changes.

### Container query regression checks

The [combined report](results/batches/treescope-cyclicpadding.json.gz) covers all focused URLs from stages 32 through 37. It went from 604 to 731 passes out of 971 URLs (62.20% to 75.28%). Both Chrome and Safari pass 109 of the 127 gains. The report includes 711 assertion gains and no lost passes. The uncompressed SHA-256 is `583453662f0e2496e4b51efe1b260c0543cf42d09bf2d9c8ff4929abcdd94a96`.

The rules stage lost one assertion in `query-container-name-dynamic.html` and two in `percentage-padding-orthogonal.html`. The style and cyclic padding stages recover those assertions. Seven crashes and nine timeouts were unchanged. The bounded loop can still stop before very deep or cyclic dependencies settle. Remaining gaps include hidden subtrees, scroll-state and animation cases. Avoid extrapolating the focused percentage to the full inventory.

### Alignment and replaced element regression checks

The [combined report](results/batches/cyclicpadding-orthogrid.json.gz) covers the 377 distinct focused URLs from stages 38 through 42. It went from 221 to 256 passes (58.62% to 67.90%). Both Chrome and Safari pass 17 of the 35 gains. There were 91 assertion gains and no lost passing URLs or assertions. One timeout remained. The uncompressed SHA-256 is `824e6ee8cae2a57be377cb523ae5e472f5d131a2cc8031715a1a263ffd9fb65f`.

These cases include losses found in the first three shards of the first patched full run. In particular, the old engine could pass the image stylesheet comparison while ignoring containment on both sides. Check the computed values and author overrides. Remaining work includes grid baseline groups, the percentage maximum on auto-fill and mixed writing modes.

### Grid and subgrid regression checks

The [combined comparison](results/batches/orthogrid-gridinputs.json.gz) for stages 43–72 goes from 1,804 to 2,810 of 3,384 passing URLs (53.31% to 83.04%). It gains 1,017 URLs and loses 11. Chrome and Safari both pass 217 of the gains and five of the losses. Individual assertions gain 2,475 passes and lose two. This set includes experimental grid lanes cases outside the stable browser intersection. The uncompressed SHA-256 is `ba7430ebc79c446bc0447267068ecfbac3aabf6c46d1f3a880d8be065ea72677`.

Grid lanes and the initial subgrid track implementation lost 40 and 45 URLs respectively at those intermediate steps. The [last two builds rerun on all 122 URLs with a loss at any step](results/batches/subempty-gridinputs.json.gz) agree on every outcome. Two flexbox failures seen when testing stage 72 did not reproduce there. The original results stand. The rerun’s uncompressed SHA-256 is `698b265340c84c3f2c7b695a009ba1f4fdb97761961494b403d2ea3bc76b8888`.

Ten grid losses reproduced. They cover aspect-ratio alignment, row auto-repeat, standalone columns, percentage sizing, nested lane placement, three row line-name cases and one orthogonal subgrid. The two assertion losses involve baseline alignment. Recheck these individually on rebase. Cases where both the test and reference used to ignore a display type can pass before support is added.

The [local resize check](bench/grid-resize.html) takes a fragment such as `#plain`, `#nested-8` or `#shared-12`. Run the same headless builds with experimental features enabled. Each sample measures eight width changes with a synchronous layout read. Discard the first sample and take the median of the remaining eight. These are medians in milliseconds from 16 interleaved runs per build on this machine while WPT was active.

| Page | Before stage 43 | Stage 71 | Stage 72 |
| --- | ---: | ---: | ---: |
| Plain grid | 2.48 | 2.56 | 2.50 |
| Eight nested grids | 4.17 | 4.47 | 4.31 |
| Four shared grids | 2.29 | 2.29 | 2.25 |
| Eight shared grids | 3.23 | 3.48 | 3.42 |
| Twelve shared grids | 4.21 | 4.77 | 4.67 |

The earlier engine ignores subgrid, so the shared cases do different layout work. Ordinary nested grids also show some extra cost. Treat this as a local comparison and repeat it on a quiet machine when assessing performance.

### CSS Shapes regression checks

The [combined comparison](results/batches/gridinputs-linezero.json.gz) for stages 73–89 covers 1,070 URLs. Passes rose from 451 to 746 (42.15% to 69.72%). There were 295 gains, including 256 URLs passed by both Chrome and Safari, and no URL losses. Within CSS Shapes the result changed from 56 to 343 of 399 (14.04% to 85.96%). All ten linear-gradient regressions from the first full comparison now pass here. The full-run table will count them only after a complete run.

The two servers used different ports. Two clip-path animation pages put the port in generated assertion names. The raw comparison counts 7,209 gains and 18 losses. The [same-port rerun](results/batches/gridinputs-linezero-clip-names.json.gz) agrees on every one of those pages' 582 assertions, including 418 passes. Accounting for the names leaves 7,191 gains and no assertion losses. Both larger runs have 71 timeouts, one error and one crash. The uncompressed report hashes are `e6d52f68e8813a800a4784891f7cd3c2fb8c2850264302b05944c92272059d50` and `54763fefddcbc82eb84e5f836b2b68dd9a32324822b4ed19913e9bc67fdec761` respectively.

The intermediate losses include two half-border radius references, two curve references and the ellipse and example cases. Each passes by stage 89. The circle-031 result varied during the storage refactor. Treat that change as intermittent. The original pairs remain in the [focused table](results/focused.md).

URL images, radial rings, exact arbitrary path fill rules and general polygon clipping still need work. A shape image can change observable layout. Preserve anonymous CORS fetch and cache semantics before using fetched pixels. The existing float fallback stays in place for unsupported images. The line retry search can miss an earlier fit in a nonmonotonic contour.

The [float resize check](bench/float-resize.html) measures eight synchronous resizes of 24 text sections. Use fragments `#text`, `#plain`, `#circle`, `#polygon`, `#path` and `#gradient` with the same experimental features. After discarding the first sample per launch, a repeated interleaved comparison of 80 samples per build gave 2.2 ms for text and 2.6 ms for plain floats on both builds. An earlier 30-sample check showed plain floats at 2.7 and 3.0 ms. On that shorter run curved paths took 3.0 ms versus 2.6 ms when the shape was ignored. Other new contours took 2.5–2.6 ms. These local measurements overlap other WPT runs and do not establish a performance guarantee.

### Positioning regression checks

The [combined report](results/batches/linezero-trybounds.json.gz) covers 2,231 URLs for stages 90–114. Overall passes rose from 1,502 to 1,701 (67.32% to 76.24%). All 199 gains survived retesting against the initial build. Chrome and Safari both pass 188 of them. There were no URL losses. CSS anchor positioning alone rose from 82 to 279 of 564 (14.54% to 49.47%). The uncompressed report SHA-256 is `3d088ce557d736842a0b438fb3deab912ade0f2e791fc6d305ab153431cb65e5`.

The 11,417 assertion gains and six losses include four renamed assertions in `scrollable-containing-block-dynamic.html`. They now use the actual anchor name instead of `undefined` and all four pass. Two genuine losses reproduced on a 14-page rerun. The fourth target in `anchor-position-multicol-001.html` needs fragmentation. The intersection observer in `anchor-scroll-js-expose.html` needs nested scrolling. Both builds had four timeouts, with the latter replacing `chrome-377324991-crash.html`, which now passes. Errors fell from nine to seven.

After the initial positioning changes, six scroll-to-focus cases, a changing position area and a scrollbar fallback lost their URL pass. Each passes at stage 114. Intermediate gains that still fail include `anchor-center-scroll-003.html`, `anchor-scroll-position-try-012.html` and `anchor-name-in-shadow.html`. The last expects isolation in a direction where the [tree-scoped name rules](https://drafts.csswg.org/css-shadow-1/#tree-scoped-name) allow an outer name. Retest both shadow directions together.

The viewport case uses the existing scroll tree. Inner scroll containers, implicit anchors, cycles, visibility, mixed scrolling contexts and options requiring full intrinsic block layout remain incomplete. Avoid unbounded descendant layout when extending fallback selection. The current limit is five resolved alternatives. Recheck the axes of explicit scrollIntoView calls and anchor functions inside math expressions on rebase.

The [position resize check](bench/position-resize.html) measures eight synchronous resizes of 300 boxes. Use fragments `#plain`, `#named`, `#anchor` and `#area` with experimental features enabled. The table shows median milliseconds on the local machine with WPT active, after discarding the first sample per launch. The first two rows use 80 interleaved samples per build and the other rows use 40. The baseline ignores anchor positioning. The timing differences are small enough to warrant a repeat on a quiet machine.

| Page | Stage 89 | Stage 109 | Stage 110 |
| --- | ---: | ---: | ---: |
| Ordinary absolute positioning | 1.61 | 1.63 | 1.62 |
| Anchor name only | 1.60 | 1.63 | 1.63 |
| Anchor functions | — | 2.34 | 2.32 |
| Position area | — | 1.95 | 1.89 |

### Multicolumn regression checks

The [combined report](results/batches/trybounds-columnlegend.json.gz) compares stages 114 and 144 on 2,433 identical URLs. Passes rose from 638 to 935 (26.22% to 38.43%). Of 343 gains and 46 losses, 231 gains and 25 losses were on URLs passed by both Chrome and Safari. The uncompressed SHA-256 is `cc19e2ac122daaf450702fff339532c764370a834e17fc1b7e217c611b3abba6`.

| Directory | URLs | Before | After |
| --- | ---: | ---: | ---: |
| CSS Multicolumn | 733 | 319 (43.52%) | 520 (70.94%) |
| CSS Fragmentation | 1,330 | 242 (18.20%) | 332 (24.96%) |

The 46 URL losses and eight assertion losses repeated exactly on 51 pages. Twelve URL losses involve flex fragmentation, seven involve tables, eight involve CSS2 float clearance, twelve are in Multicolumn and seven are other fragmentation cases. The assertion losses concern transformed, relatively positioned and repeated table hit testing. Both builds had seven errors and one timeout on this set. The separate containment check hit the same three replaced-element crashes on both builds.

The baseline ignored the column layout in many of the failing pairs. In some cases the test and its reference both rendered as a single block. In `widows-block-in-inline-001.html` the reference now splits a paragraph, while the nested block inside the inline still overflows. Keep the lost cases in the checks when replacing these patches. Remaining work includes splitting descendants across parallel flows, spanners inside mixed wrappers, absolute positions across columns and rules in nested flows. The experiment limits the number of extra continuations generated from extreme dimensions to 1,000 per row group. It leaves any remaining content in the last piece.

The [column resize check](bench/column-resize.html) measures eight synchronous resizes of 300 children or lines in milliseconds. These are medians of 80 measurements per build with experimental preferences, interleaved while WPT was running. Stages 138 and 144 gave matching geometry checksums. Stage 114 had no column layout, so only the ordinary block workload does equivalent work across all three builds.

| Fragment | Stage 114 | Stage 138 | Stage 144 |
| --- | ---: | ---: | ---: |
| `#plain` | 1.44 | 1.63 | 1.57 |
| `#balanced` | 1.74 | 2.12 | 1.95 |
| `#fixed` | 1.71 | 1.78 | 1.94 |
| `#lines` | 5.83 | 5.74 | 5.65 |
| `#wrap` | 1.52 | 1.71 | 1.69 |

A dedicated repeat of 200 samples per build for ordinary blocks measured 1.34 ms both before and after, with identical checksums. The continuous-block shortcut saved time in the balancing case. The fixed-height result deserves further measurement. These checks cover layout on a single host and do not measure paint throughput.

### Editing, SVG, storage and layout checks

The [combined check](results/batches/columnlegend-svgroot.json.gz) covers 590 pages at stages 144 and 159. Passes rose from 188 to 376 (31.86% to 63.73%). Of the 188 new passes, 148 were in the Chrome and Safari agreement set. No URL lost a pass. The check includes the earlier layout losses, but only a subset of the larger fragmentation and editing suites. Its uncompressed SHA-256 is `4f4363eed32ecfd30ae9bc3afff655fbe6a99c93660d816bc5bf7d9c3feac555`.

The [editing comparison](results/batches/idbrecords-editjoins.json.gz) expanded the 19-page check to 249 pages. Passes rose from 3 to 192 (1.20% to 77.11%). Chrome and Safari pass 177 of the 189 gains. No page lost a pass. Of the individual assertions, 7,592 improved and five regressed. The uncompressed SHA-256 is `75b6eb8e3abeb7a51f508505e6eb365d80a4f94a0986d4649d3c749bb2104baf`.

The five lost assertions cover deletion across a line break. Four checks in `delete.html?5001-6000` and `forwarddelete.html?5001-6000` leave two paragraphs, `<p>foobar</p><p>baz</p>`. The fifth in `forwarddelete.html?1001-2000` leaves two list items. Both pinned Chrome and Safari reports show the same five failures and the same resulting markup as patched Servo. Keep these cases in future comparisons.

The 1,034-page fragmentation check gained 95 pages and lost one. In `grid-lanes-fragmentation-003.html` the grid-lanes container has leaf children. Its reference uses nested track grids, which still need to split across columns. This case is outside the Chrome and Safari agreement set.

Standalone SVG exposed a second failure when inline scripts did not execute. The later script check gained 17 of 148 pages and 517 assertions without losses. The check includes sandbox, CSP, nonce, Trusted Types, import and clone cases. An earlier trial ran an imported SVG script from a document parsed as inert HTML. The series includes the inertness fix in the initial SVG script patch. The document-root change then made the remaining assertions on that page pass.

The first 31-page object store check had worker timeouts. Repeating both sides with three workers restored all earlier passes and gained six assertions. The 33-page request-source repeat used two workers after another chain of timeouts. The shutdown regression test reproduced a disconnected-channel panic before stage 152. It passed afterward with the 43 other storage tests. Stage 153 removed three SQLite open or I/O errors on an identical 31-page check with unchanged WPT statuses.

### Media controls

The 23-page media check went from five to twelve passes with no losses. Sixteen reported crashes became seven passes, six incomplete harness results, two timeouts and one error. A separate diagnostic selected 235 media-related crashes from the earlier `flowedges` report. With the dummy player reporting unavailable playback, 43 passed, 94 completed with failing assertions, 53 timed out, 44 errored and one failed. None reported a crash. The diagnostic uses several intervening patches and does not measure the isolated effect of stage 156. The dummy backend still cannot decode media. A timeout while WebDriver waits for the page can appear as a crash.

### Index, layout and SVG controls

The [109-page index comparison](results/batches/idbindexwrite-idbcursorseek.json.gz) rose from 39 to 109 passes and gained 606 assertions. The separate [cursor control](results/batches/idbindexfill-idbcursorseek.json.gz) kept all 85 pages and 387 assertions passing. The seek runs against the current cursor position and key range. Keep direction, duplicates and intervening writes in the control.

The first index creation pair lost 14 passing assertions and had a new crash. A failed upgrade could receive two completion notifications. With the completion and event changes, the [41-page repeat](results/batches/idbindexread-idbeventpath.json.gz) retained 29 full passes, gained 21 assertions and lost none. Shared worker metadata timed out intermittently on both sides during investigation. The [broader transaction check](results/batches/svggeometry-idbeventpath.json.gz) went from 59 to 68 passes on 86 pages, gained 52 assertions and removed two crash reports.

The initial nested track check gained 27 pages and lost two. The extra columns came from trailing margins. After the correction, the [same 1,034 pages](results/batches/idbeventpath-trackmargin.json.gz) went from 309 to 336 passes without a lost page or assertion.

The two extended SVG checks use separate page lists. [Geometry](results/batches/mediacandidate-svggeometry.json.gz) went from 34 to 52 passes on 187 pages and gained 162 assertions. [Stylesheets](results/batches/columntracks-svgstyle.json.gz) went from 82 to 98 passes on 130 pages and gained 53 assertions. Neither lost a passing page or assertion.

### Document and worker lifetimes

| Stages | Selection | Full passes | Crash reports | More passing assertions | Newly visible failing assertions |
|---|---:|---:|---:|---:|---:|
| 171–174 | 138 | 76 → 83 | 8 → 0 | 17 | 3 |
| 175–179 | 213 | 105 → 108 | 4 → 0 | 114 | 112 |
| 181–184 | 66 | 41 → 44 | 3 → 0 | 25 | 3 |
| 185–186 | 134 | 110 → 114 | 5 → 0 | 22 | 5 |

None of these pairs lost a passing page or assertion. Once a crash stops, a page can run more checks and still finish with failures. Keep these results separate from the [full score](results/progress.md). The large select case hit a 72-second watchdog before the option growth change. It completed in 258 ms in the later batch. These are individual test durations.

The policy crate ran 106 passing tests before the changes, 107 after adding the ancestor check and 108 after adding the sample check. One test stayed ignored. With both WebDriver regression tests present, keyboard-types went from two to four passing tests out of four. The 14-page keyboard and editing check went from nine passes to ten when the modifier combinations case began passing all four assertions.

### Recurrent crash reports

Select pages reporting CRASH in all four local full runs through `tryorder`. Of 267 pages, 233 were in the media investigation. Of the other 34, the pinned nightly reported 24 crashes. We repeated those 34 pages with two workers on the current Servo pin before and after stages 160–187.

| Observation at stage 159 | Pages | Fully passing at 187 | Still reporting CRASH |
|---|---:|---:|---:|
| Panic trace | 20 | 17 | 0 |
| Watchdog with no panic trace | 7 | 2 | 4 |
| Did not report CRASH | 7 | 1 | 0 |
| Total | 34 | 20 | 4 |

The [paired results](results/batches/svgroot-keymodifiers.json.gz) went from 1 to 20 full passes (2.94% to 58.82%), with 184 new passing assertions. Nine of the 19 new page passes are in the Chrome and Safari agreement set. Four former crashes finished with failing assertions. The other seven pages kept their earlier status. No page or assertion lost a pass. The uncompressed SHA-256 is `ca53575f0539df6d4c6c67298dc5dbe229a842cce5ea0c6a0a0d297b51065e54`.

The [per-page table](results/recurring.csv) includes the nightly and both local outcomes. The 27 initial reports came from distinct browser processes. Watchdogs expired after about 22 or 72 seconds. The four remaining cases involve a detached clipboard target, repeated frame insertion during unload, form pattern matching and pointer boundaries across documents. The worker FontFace case was intermittent in isolation, with one of three earlier attempts passing and all three later attempts passing.

### Registries, selection and input

The first registry changes exposed incorrect global defaults during adoption and fragment parsing. The 12-page repeat after fixing them recovered ten full passes and 127 assertions with no losses. The wider 569-page check still lost four custom element reaction assertions and one declarative shadow assertion. Apply the filtering and reaction changes together before evaluating scoped registries.

The [643-page repeat through 204](results/batches/keymodifiers-sanitizerdeclarative.json.gz) gained 88 full passes. One WebDriver assertion about reading a closed window's URL failed. On the isolated pointer file, both test orders with stages 187, 201, 202 and 204 passed that assertion. The related case that releases the mouse button after closure still failed in all eight runs. Keep both as controls.

The intermediate checks also exposed variation in cross-document upgrade order and image loading in an inert document. Stage 205 preserves document association order. Stage 206 defers image updates until the existing adoption steps can run. The [704-page check through 212](results/batches/keymodifiers-constructorresult.json.gz) gained 95 full passes and 714 assertions, with no losses. The [lazy registry build](results/batches/keymodifiers-registrylazy.json.gz) gained the same 95 pages and 713 assertions. The one difference between stages 212 and 213 was a fractional touch action that failed on the stage 187 control too. A two-page repeat in both build orders found identical results on stages 212 and 213.

The [same 34 recurring crash URLs at stage 204](results/batches/svgroot-sanitizerdeclarative.json.gz) produced 22 full passes and two watchdog expirations, up from one pass and 27 crash reports at stage 159. Eleven of the 13 pages that both Chrome and Safari pass now pass here. The remaining two watchdogs involve repeated mutation during unload and the tentative form backtracking test. Across all 34 URLs, 188 assertions started passing and none stopped passing.

### Blitz overlap

Start with the 4,105 URLs that passed in the [Blitz coverage run](../blitz/results/coverage/full.json.gz) and missed a pass in the pinned public Servo nightly. Chrome and Safari Stable both passed 2,267 of them. This selection deliberately favors Blitz. Its percentages describe only these 2,267 URLs.

| Servo build | Full passes in selection | Remaining | Timeouts | Crash reports |
|---|---:|---:|---:|---:|
| Full run, `base` | 149 / 2,267 (6.57%) | 2,118 | 155 | 2 |
| Full run, `builtin` | 717 / 2,267 (31.63%) | 1,550 | 154 | 2 |
| Full run, `flowedges` | 902 / 2,267 (39.79%) | 1,365 | 154 | 2 |
| Full run, `tryorder` | 909 / 2,267 (40.10%) | 1,358 | 153 | 3 |
| Full run, `svgroot` | 1,041 / 2,267 (45.92%) | 1,226 | 154 | 3 |
| Focused run, `sanitizerdeclarative` | 1,058 / 2,267 (46.67%) | 1,209 | 153 | 0 |

The [per-page comparison](results/blitz-overlap.csv) and [assertions](results/batches/tryorder-sanitizerdeclarative.json.gz) compare the relevant part of the stage 106 full suite with a focused run at stage 204. The worker count, test order and Servo source pin differ. Use the list to prioritize shared work. Only complete runs contribute to the [overall support table](results/progress.md).

### Timing and layout

The 53 resource and navigation timing tests gained two complete pages and three assertions. The lookup timing uses the connection boundary only when available through the existing timing filter. Image inputs and modules no longer report an ordinary image or a generic fetch as the initiator.

The layout check includes column, CSSOM, text shaping, alignment and calculated value tests. The first wrapping build lost the reftest for the interaction of `word-break: break-word` with `overflow-wrap`. A 203-page bisection reproduced it at the first wrapping change. The legacy keyword was still behind a disabled Stylo preference. Stage 226 connects that preference to Servo’s experimental features.

The [geometry check](bench/column-geometry.html) exercises column placement, the height of a float, hit testing, offsets and client rectangles after resize. Reflow each block, grid and flex case with room for all content, then check that no geometry from the earlier split remains. There were eight failures at stage 216 and none at stage 227. The visual reftest alone had missed the zero-size rectangles because both the test and the reference were fragmented.

On the same 3,335 URLs, the final layout batch gained 86 passes and lost one, with 20 additional passing assertions and no assertion losses. The one loss was `shape-outside-ellipse-031.html`. Both versions passed it on four paired repeats of 32 pages and ten further pairs on four pages. Its neighbor `shape-outside-ellipse-030.html` failed once in the larger repeats with the same pair of image hashes. The [repeat results](results/column-repetitions.csv) are separate from the original score. The cause of the intermittent image difference remains open.

A separate zoom change was left out after regressions in the preliminary batch. The text and alignment changes were coordinated with the Blitz experiment and use Servo’s existing segmentation, shaping and writing mode APIs.

### CSS Typed OM

The initial value and arithmetic check went from 6 to 63 complete passes on 95 URLs. The property and transform check went from 62 to 220 on 388 URLs. Newly reachable tests account for 10,538 of the 11,113 assertion gains in the second check.

Two previously passing assertions in `css/css-typed-om/idlharness.html` now fail. The transition is between stages 244 and 245 on a seven-page repeat. Previously, parsing a translation returned a generic CSSStyleValue. A CSSTransformValue inherits the static methods `parse` and `parseAll` from CSSStyleValue. The pinned IDL harness requires own properties on the returned instance’s constructor. The pinned Chrome, Safari and Firefox reports fail both checks with the same message. The [direct check](bench/typed-inheritance.html) verifies the component type, method inheritance and TypeError for too few arguments. It fails on stage 244 and passes on 245. Both WPT losses remain in the table.

The [seven-page bisection](results/batches/typedperspective-typedtransformparse.json.gz) retains the original assertion names. The two subsequent batches used the same 494 URLs. The [end-to-end pair](results/batches/inlinebreaks-typedtransformroots.json.gz) compares stage 227 with stage 263 on all of them, including the first two batches’ tests. Whole-page passes increased from 70 to 333 (14.17% to 67.41%), gaining 263 and losing none. There were 12,274 newly passing assertions and no lost assertions against stage 227. Of those gains, 11,242 had no earlier result. Both builds had one timeout. These are focused scores.

The [value checks](bench/typed-values.html) cover relative units, clamp bounds, large operand lists, transform method lookup and token boundaries. All eight groups pass on stage 263.

### Grid measurement cost

The [paired measurements](results/grid-cost.csv) use [nested-8](bench/grid-resize.html#nested-8) with 41 iterations instead of nine, dropping the first sample. They compare the two changes on stage 144 with both dependencies built from local paths, using 20 interleaved pairs in a quiet window. Time is in milliseconds per eight forced resizes. Instructions cover the entire process. The controls are separate builds of the unmodified stage 144 sources.

Against the rebuilt stage 144, the pair reduced instructions by 0.54%. The median time change was −0.42% with an interval of −1.06% to +1.70%. The interval includes zero and the timings are sensitive to rebuilds. The pair was still 3.58% slower than the local unpatched base. Skipping measurements with known dimensions was slower and is excluded.

The WPT pair compares stages 263 and 265 on 5,257 grid, alignment and flex URLs. No pass or assertion was lost. The single apparent gain in `flexbox-align-self-baseline-horiz-001a.xhtml` passed on both builds in a nine-page reverse repeat. There is no confirmed support gain from this change.

### Canvas shadows

[HTML’s drawing model](https://html.spec.whatwg.org/multipage/canvas.html#drawing-model) applies global alpha before [making the shadow](https://html.spec.whatwg.org/multipage/canvas.html#when-shadows-are-drawn). Apply offsets and blur in bitmap coordinates, then clip and composite the shadow and the source separately. The old rectangle and image path allocated an intermediate surface sized to the transformed object and discarded its drawing. The [Gaussian tolerance test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/canvas/element/manual/shadows/shadowBlur_gaussian_tolerance.1.html) crashed on a 60,000 × 60,000 rectangle outside a 400 × 400 canvas. It now passes.

The [paired run](results/focused/shadowpaint.json.gz) compares stages 265 and 266 on 1,450 URLs. Complete passes rose from 1,192 to 1,312. Of the 120 gains, 114 also pass in Chrome, Safari and Firefox, and six in Chrome and Firefox. There were 116 newly passing assertions and no lost pages or assertions. The [drawing checks](bench/canvas-shadows.html) cover both sides of the renderer’s worker threshold. The [stress page](bench/canvas-shadow-stress.html) checks 100 blurred draws under a transformed clip. Use its `#bounds`, `#overscan`, `#limits` and `#paths` variants for thin canvases near the tile limits. These direct checks are separate from WPT.

Vello CPU 0.4 requires single-threaded filtering. The first positive blur switches that target to a single thread. The renderer flushes accumulated filtered layers using an estimated 128 MiB budget, which allows one larger layer and excludes scratch and backing memory. The blur standard deviation is capped at 128 pixels and reduced further near the renderer’s coordinate limits. Recheck these bounds when Vello changes. Existing limits on very large unfiltered canvases and on destination-out through an isolated clip remain. Drop this patch when upstream handles clipped, transformed and off-canvas shadows for images, shapes and text.

### Canvas pattern composition

[HTML pattern rendering](https://github.com/whatwg/html/blob/main/source#L75893-L75936) leaves transparent black outside the repeated tiles. The [drawing operator](https://html.spec.whatwg.org/multipage/canvas.html#drawing-model) still acts on those pixels. Restricting the entire operation to a non-repeating tile kept old pixels outside it. Apply the transformed tile clip while constructing the source. Apply global alpha in Vello’s image sampler so a pattern and the equivalent image use the same precision.

The [171-page comparison](results/focused/patternsource.json.gz) went from 135 to 153 passes. The 15 [uncovered pixel cases](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/canvas/element/compositing/2d.composite.uncovered.pattern.source-in.html) pass in all three peers. The three shadow pattern grids pass in Chrome and Firefox. No page or assertion lost a pass. All 18 remaining failures use CSS filters. The [pattern boundary probe](bench/canvas-pattern.html) rose from 24 to 70 of 70 checks. The [sampler comparison](bench/canvas-pattern-alpha.html) rose from five to 52 of 52 over 26 operators with and without shadows.

Keep separate the existing limits on the extent of a repeating axis, pattern transforms and isolated user clips. Remove the patch when upstream composites transparent tile exteriors and applies alpha with image sampling precision.

### Filtered child indices

[Selectors Level 4](https://drafts.csswg.org/selectors-4/#child-index) counts an element among its inclusive DOM siblings matching the filter, including elements assigned to different slots. Servo forwards the experimental preference to Stylo’s parser and reuses the existing match cache and specificity calculation. A class, state or descendant change can renumber other siblings or change a `:has()` result. Visit each parent with a filtered-index dependency once per restyle and recheck its descendants. A shadow host carries the dependency for direct shadow-root children. Unrelated attribute changes may still rematch a marked group. Drop this patch once upstream handles the preference and the dynamic cases together.

The [882-page comparison](results/focused/nthof.json.gz) rose from 714 passes to 787 with 28 additional passing assertions and no lost passes. All 73 newly passing URLs test filtered indices. Chrome, Firefox and Safari pass 65, Chrome and Firefox pass six more, Chrome and Safari pass one more, and Firefox alone passes one. One timeout and three page errors remained on each side. The [membership checks](bench/nth-of.html) improved from zero to eight groups and the [batched mutation checks](bench/nth-of-mutations.html) from 1,255 to 1,534 of 1,534. Both syntax forms remain disabled by default.

The [checkbox width test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/selectors/invalidation/nth-child-of-checked.html) still reports 8px for both declared widths. The direct state probe uses color to check matching independently of sizing. A form validation control varied between earlier runs when a second click selected previously typed text. It failed on both sides of this pair.

### Sibling changes and descendants

The [sibling combinators](https://drafts.csswg.org/selectors-4/#adjacent-sibling-combinators) and [child indices](https://drafts.csswg.org/selectors-4/#child-index) depend on the inclusive list of DOM siblings. In `.a + .b > .c`, removing an earlier sibling changes the style of `.c` even when that element and its parent are untouched. Preserve Servo’s existing selection of affected siblings and ask for a descendant rematch on structural damage. Keep parent flags on the shadow host, using the actual mutation to walk the correct sibling list. This can rematch more descendants than needed when only the sibling itself is the subject. Drop the patch when upstream handles these structural dependencies in both trees.

The [same 882 URLs](results/focused/siblingsubtree.json.gz) on stages 268 and 269 gained six complete passes and four assertions with no losses. All six pass in Chrome, Firefox and Safari. Three insert-sibling cases and [a nested selector in XML](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/selectors/old-tests/css3-modsel-d2.xml) exercise descendant matching. Both child-index directions also pass inside shadow roots. All seven [subtree checks](bench/sibling-subtrees.html) now pass. The [ordinary and shadow tree probe](bench/sibling-shadow-roots.html) covers 14 selector and tree combinations through removal and reinsertion.

### Implicit anchors on pseudo-elements

[CSS Anchor Positioning](https://drafts.csswg.org/css-anchor-position-1/#implicit) gives a pseudo-element its originating element as an implicit anchor. Keep the full fragment tag so a query can remove its innermost pseudo and identify that origin. During the existing walk of laid-out boxes, collect only the requested origins and union their fragments. Leave explicit names to the scoped name lookup. [Normal](https://drafts.csswg.org/css-anchor-position-1/#position-anchor) uses the implicit anchor only when a position area is set. A boxless origin or one that generates the pseudo’s own containing block supplies no implicit geometry.

The [paired Linux comparison](results/focused/pseudoorigin.json.gz) went from 37 to 46 complete passes on 61 URLs, with 235 of 263 assertions passing, up two. All nine new passes also pass in stable Chrome, Firefox and Safari. No passes were lost. The [dynamic offset test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-anchor-position/anchor-function-pseudo-element-implicit-anchor.html) checks both pseudo-elements after movement. Open the [direct check](bench/pseudo-anchor.html) with experimental features enabled for 14 geometry, fallback and hit-test checks. Seven passed before and all pass after.

Combining a centered position area with an explicit anchor inset still fails in `position-anchor-normal-pseudo-element-implicit-003.html`. Popover anchors, remembered scroll offsets and `match-parent` remain separate. Drop this patch when upstream supports implicit origins across movement, sizing and both keyword modes.

### Clipping of filtered groups

[Filter Effects](https://drafts.csswg.org/filter-effects-1/#FilterProperty) applies clipping after filtering the group. Servo passed the inherited clip to WebRender on the output and again on the source. A box beyond the visible edge could no longer [cast a shadow into view](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/filter-effects/drop-shadow-clipped-001.html). Start a fresh clip chain for a filtered group’s contents and keep its own overflow clips. Hit testing still walks the captured clips, including those from reference frames.

The [495-URL Linux comparison](results/focused/filteroutsets.json.gz) went from 269 to 275 complete passes with no losses. Five visual references now match, including two with passes in all three comparison browsers and three with passes in Chrome and Firefox. An additional fixed-position inline hit test gained one assertion and completed its page in this pair. It had already passed on the earlier Linux baseline, so it contributes no new coverage to the historical gap count.

Open the [clipping fixture](bench/filter-clipping.html) at 640 × 640 CSS pixels and device scale 1. Each tile’s small marker should be lime. The larger samples check horizontal and vertical shadows, blur, nested opacity, clip paths, rounded clips and dynamic changes. Rendering improved from 3 to 16 passing tiles, with all 16 hit tests passing in both builds. Transformed shadow scaling is a separate issue. Drop this patch when upstream preserves filter source pixels and applies the inherited clip to the output with the same hit-test behavior.

### Parallel fragmentation flows

[CSS Fragmentation](https://drafts.csswg.org/css-break-3/#parallel-flows) allows overflowing descendants to continue independently of the following content. Use the parent’s border end for sibling placement and the extent of visible descendants for column balancing. Give overflow-only pieces an empty parent box, keep block-end decoration on the final ordinary piece, and respect block-axis clipping.

The new extent changes where columns balance. During initial testing this exposed an ignored [forced break after a subgrid](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-break/grid/subgrid/subgrid-container-fragmentation-005.html). Apply [CSS Grid’s break propagation](https://drafts.csswg.org/css-grid-2/#pagination) first. Resolved first and last row lines determine which item breaks pass to the grid’s boundaries, including placements out of source order.

The [paired Linux comparison](results/focused/parallelflow.json.gz) covers all 1,330 CSS Break URLs and five multicolumn controls. The starting build passed 470, the grid prerequisite passed 473, and the complete change passed 506. The 36 gains were visual references. No URL or assertion lost a pass. Stable Chrome, Firefox and Safari pass 24 of the gains. Leave one of these, `abspos-in-offset-relpos.html`, to the existing relative positioning work, giving 23 new three-browser cases. The other 12 observed gains include four Chrome and Safari cases, five Safari-only and three Chrome-only controls.

The [grid boundary check](bench/grid-outer-breaks.html) went from 9 to 26 passing checks. The [parallel flow check](bench/parallel-flow.html) went from 10 to 29. Both now match Chromium on these cases. The splitter retains its 16-level nesting bound and 1,000-fragment budget. Internal grid breaks, floats, scroll containers and varying capacities from repeated decorations remain separate. Retire the two patches when upstream handles row boundary propagation and the [overflowing sibling cases](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-break/overflowed-block-with-room-after-001.html) together.

### Sibling restyle precision

[Child-indexed selectors](https://drafts.csswg.org/selectors-4/#child-index) count positive indices. For [An+B](https://drafts.csswg.org/css-syntax-3/#anb-microsyntax), A = 1 and B ≤ 1 reaches every positive index. A ≤ 0 and B ≤ 0 reaches none. For these unfiltered cases Stylo can answer before computing an index or recording a sibling dependency. The selector keeps its specificity. Filtered indices still depend on their selector list.

Stylo records when a sibling combinator or child index is tested outside the subject compound. For example, inserting a row before `div:nth-child(4n+1) i` can change which descendants match. For a direct rule such as `div:nth-child(4n+1)`, Servo rematches the affected siblings and lets the cascade propagate inherited changes. Ancestor, relative, scope and filtered dependencies keep the descendant fallback. Reverse indexing shares a parent invalidation with container queries and stays on that path to avoid walking the entire preceding list on every append. Retire both patches together when upstream tracks the same dependencies.

Direct checks preserve the 3,024 dynamic assertions with experimental features, the 2,352 checks available by default and all 312 checks for moving siblings across slots and shifting shadow hosts. An independent enumeration of 90 An+B formulas passes 6,480 comparisons. The constant-predicate checks improve from 296 to 360 of 360. For large negative offsets such as `n-2147483646`, subtracting the offset previously overflowed a signed 32-bit integer from the second child onward.

The [paired sibling benchmark](bench/sibling-restyle.md) checks every computed color after insertion and removal. In 36 matched rounds, the optimization reduced the median paired time relative to the subtree fix by 55.74% for `div:nth-child(n) i` and 22.27% for direct `div:nth-child(4n+1)` matches. Reverse-index descendants took 6.36% longer (95% interval +1.90% to +11.29%). Inserting a text node still cost 14.62% more than before the subtree fix. Both corrected builds returned all expected colors. The earlier build returned stale colors for every-fourth descendants, reverse indices and adjacent siblings, so those comparisons are excluded.

A separate 48-pair run found reductions of 53.85% and 22.71% on the same cases. The reverse-index change was +2.14% (95% interval −5.89% to +7.70%). CPU throttling increased during 31 of 96 launches in the repeat, compared with 3 of 108 initially. These Linux timings do not establish a general speedup.

The [mutation](bench/selector-subjects.html), [constant](bench/selector-constants.html), [arithmetic](bench/selector-arithmetic.html) and [slot](bench/selector-slots.html) probes supplement 882 matched WPT URLs. All page and assertion statuses stayed the same. The guard for scope conditions has no dynamic coverage while Servo disables the feature.

### Forced flex breaks

[Flexbox fragmentation](https://drafts.csswg.org/css-flexbox-1/#pagination) propagates an item's outer breaks through its row line or the first and last items of a column. Use order-modified line membership and the positions before relative shifts. [Adjoining forces](https://drafts.csswg.org/css-break-3/#forced-breaks) count once. Balancing and placement advance the same groups at each distinct interior boundary. A force at the start of the first group does not create an empty leading column.

Interior cuts require forward flow, one sequence of row lines or a single column line, automatic block size, no block-axis gap, border or padding, no out-of-flow placeholders and strictly increasing cuts. Reversed or parallel flows, splitting within a group and progress under a constrained block size still need separate layout work. Replace this path when upstream fragments flex lines during layout.

A [36-check probe](bench/flex-breaks.html) covers ordering, balancing, propagation, dynamic updates and hit testing. Both Chromium and the patched Servo build passed it. In 1,335 matched CSS break tests, 16 URLs and six named checks began passing with no losses. Ten of the URLs pass in Chrome and Firefox, including two that pass in Safari.

### Retained column styles

[CSS Fragmentation](https://drafts.csswg.org/css-break-3/#transforms) applies effects to each piece of a broken box. The [scrollable overflow region](https://drafts.csswg.org/css-overflow-3/#scrollable-overflow-region) includes the child contributions. A continuation with a copy of the style kept painting and hit testing with the old values after a repaint-only change. Share the style cell with the retained source and refresh overflow for the affected pieces. Retire the workaround when fragment construction and retained updates use the same style and overflow storage upstream.

The [repaint control](bench/column-repaint.html) improves from 18 to 21 checks and from 11,200 to 32,000 matching pixels out of 32,000. All 20,800 pixels in the three continuation rectangles turn green, with the white area unchanged. The [dynamic background reftest](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-break/change-block-background.html) is the only change in the 1,335-URL CSS Break selection. It passes in Chrome, Firefox and Safari.

### Sliced column decorations

[CSS Fragmentation](https://drafts.csswg.org/css-break-3/#break-decoration) treats a sliced box as a single decorated box cut at the breaks. Use [the column container's block axis](https://drafts.csswg.org/css-break-3/#joining-boxes) and the existing ordered pieces to derive the joined border, padding and content boxes. Position scroll-attached images and gradients against the appropriate joined rectangle. Clip each [box shadow](https://drafts.csswg.org/css-backgrounds-3/#shadow-shape) at the cuts and keep blur and spread at the exterior edges.

The change covers tagged multicolumn box fragments. Fixed images, explicitly overridden positioning, cloned and unsplit decorations keep their own geometry. It leaves border images, masks, anonymous boxes and line fragmentation for separate work. Remove the extra painting geometry when upstream exposes joined decoration rectangles to the painter.

Seven of 1,335 CSS Break URLs gained a full pass, all shared by Chrome and Firefox and six by Safari. The [standalone comparison](bench/column-slice.html) retains all 30 geometry checks and improves the sampled pixels from 1,101 to 1,746 of 1,746. Comparing the entire 800 × 600 frame with Chromium's unbroken clipped reference gives 480,000 matching pixels. Chromium's own fragmented rendering differs on some controls, including inset shadows.

### Root filter groups

The [root element group](https://drafts.csswg.org/compositing-1/#pagebackdrop) contains the authored canvas background. Apply [root and body propagation](https://drafts.csswg.org/css-backgrounds-3/#special-backgrounds) before painting it inside the root effect group. Preserve the parent canvas coordinates, the viewport attachment of fixed layers and the placement of top-layer siblings outside root effects. This applies filters and opacity once to the group. The [propagated background](https://drafts.csswg.org/css-transforms-1/#transform-rendering) stays in canvas coordinates under root transforms. Retire this path when upstream places the propagated background in the root group.

In 560 matched filter and rendering URLs, the [HiDPI invert test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/filter-effects/hidpi-invert-filter-background.html) and seven compositing controls gained a full pass. No page or assertion regressed. The [group](bench/root-filter-group.html) and [boundary](bench/root-filter-edges.html) fixtures include root transforms, propagated backgrounds, clipping, opacity and fixed scrolling. Across both 512 × 384 frames, 296,960 pixels match Chromium exactly and the remaining 96,256 differ by one channel level from opacity rounding.

### Single-inset area alignment

[CSS Anchor Positioning](https://drafts.csswg.org/css-anchor-position-1/#position-area-alignment) requires unsafe alignment toward the one specified inset on an axis. Read each pair in the containing block’s writing mode after resolving anchor functions. The [sizing rules](https://drafts.csswg.org/css-anchor-position-1/#position-area) still resolve automatic insets to zero. Keep explicit alignment and the existing area defaults when both insets are automatic or both are specified.

The [writing-mode test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-anchor-position/position-area-alignment-inset-001.html) exercises both axes. The [implicit pseudo-element case](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-anchor-position/position-anchor-normal-pseudo-element-implicit-003.html) combines a centered area with a top inset at the origin’s bottom edge. Retire this change when upstream preserves that distinction through sizing and placement.

The [standalone probe](bench/anchor-inset.html) improved from 9 to 26 of 26 checks. In 103 matched WPT URLs, three new passes brought the total from 71 to 74 without losses. All three pass Chrome, Firefox and Safari.

### Conditional hiding on overflow

[CSS Anchor Positioning](https://drafts.csswg.org/css-anchor-position-1/#position-visibility) applies `position-visibility: no-overflow` to absolutely positioned boxes with or without an anchor. Compare both edges of the [final margin box](https://drafts.csswg.org/css-anchor-position-1/#fallback-apply) against the inset-modified containing block. Include the result in fragment reuse so a same-size box can become visible after moving.

Build the geometry used by CSSOM before dropping a hidden stacking context and its [positioned descendants](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-anchor-position/position-visibility-no-overflow-stacked-child.html) from painting. A fitting parent stays visible when only a descendant overflows. Rechecking after live scrolling and the other visibility conditions remain separate. Retire this patch when upstream handles conditional hiding across size changes, fallbacks and dynamic toggles.

The [standalone probe](bench/anchor-overflow.html) improved from 15 to 32 of 33 checks. After restoring visibility the target is visible and receives hits, but its vertical origin still overflows the original containing block. The same placement failure existed on the baseline. Five of 103 matched WPT URLs gained a full pass, all shared by Chrome, Firefox and Safari. No URL or named assertion regressed.

### Screen color media queries

Servo exposes 24-bit RGB through `Screen.colorDepth`. [Media Queries Level 4](https://drafts.csswg.org/mediaqueries-4/#color) counts bits in the least precise color component. Each channel has eight bits. Direct RGB has no palette, so [color-index](https://drafts.csswg.org/mediaqueries-4/#color-index) and [monochrome](https://drafts.csswg.org/mediaqueries-4/#monochrome) both report zero. Use Stylo’s integer range evaluator for all three features. The values describe Servo’s current fixed output model. Variable output modes would need device-specific values.

On Linux, [the standalone checks](bench/color-features.html) improve from 102 to 184 of 184 across stylesheet rules, `matchMedia` and screen depth. The 43 paired WPT URLs go from 24 to 30 full passes. Test 46 brings the numbered Acid3 page from 90 to 91 of 100. Its separate visual comparison still fails.

The [media-query harness](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/mediaqueries/test_media_queries.html#L390-L431) chooses its checks using the detected color mode. Switching to its color branch replaces twelve assertions, six previously passing and six failing. All twelve replacements pass. The other 24 assertion gains have matching names. No retained assertion or previously passing URL regressed.

### NodeIterator removal

The [DOM pre-remove steps](https://dom.spec.whatwg.org/#nodeiterator-pre-removing-steps) adjust a node iterator’s public reference and the candidate currently being filtered. Servo previously tried to resume traversal from an already detached node. This could end a backwards walk early and miss a surviving sibling.

Track iterators weakly in their root’s document and transfer them after adoption. Before removal or an atomic move, place each affected pointer before the next surviving node or after the preceding one as the standard requires. An [accepting filter](https://dom.spec.whatwg.org/#concept-nodeiterator-traverse) can still return the detached node. The next call starts from the adjusted position. Removing an iterator’s root leaves its internal positions alone.

[Removal during filtering](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/dom/traversal/NodeIterator-removal-during-filtering.html) and [live iterator removal](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/dom/traversal/NodeIterator-removal.html) cover both positions. The [41 direct checks](bench/node-iterator.html) also exercise callbacks that throw or reenter traversal, detached trees, atomic moves and cross-document adoption.

Across 17 paired Linux WPT URLs, both removal pages became full passes. 28 assertions changed from fail to pass and none regressed. This includes test 2 on the numbered Acid3 page, which now passes 92 of 100. The separate visual reftest still fails.

The [child-window reduction](bench/iterator-window.html) improved from 21 to 34 of 34. The wider checks improved from 15 to 41 of 41. Chromium 156 passed every child-window check and 39 of the other 41. The two differences involve a filter that catches a nested traversal exception and then removes itself. The DOM active-flag check requires an exception. Servo protects the original filter’s candidate during that check. These extra observations are separate from the numbered test.

### Object data URLs

[HTMLObjectElement.data](https://html.spec.whatwg.org/multipage/iframe-embed-object.html#dom-object-data) was missing from Servo’s WebIDL. Reading it after `setAttribute` returned `undefined`, and assigning a URL created a JavaScript property without changing the attribute.

Use the existing [URL reflection rules](https://html.spec.whatwg.org/multipage/common-dom-interfaces.html#reflect) with scalar string conversion and custom element reactions. The getter resolves a relative URL against the current base, returns an empty string for a missing attribute and preserves an unparseable string. The setter uses the normal attribute mutation path. Resource loading and embedded documents are unchanged.

The [embedded element reflection tests](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/dom/elements-embedded.js#L55-L57) include the object URL property. The [15 direct checks](bench/object-data.html) cover detached elements, base changes, adoption, missing and empty attributes, invalid URLs and Unicode conversion.

The nine matched Linux URLs retained all five full passes. 45 previously failing assertions passed with no losses, including numbered Acid3 test 64. This takes the experimental numbered page to 93 of 100. The visual reftest still fails. Both the default and experimental builds passed all 29 direct observations, up from 13, including a [second check for attribute and collection behavior](bench/object-attributes.html).

### XML decoding errors

[XML 1.0 §4.3.3](https://www.w3.org/TR/xml/#charencoding) makes an illegal byte sequence in the determined encoding a fatal error. The [Encoding Standard](https://encoding.spec.whatwg.org/#error-mode) calls for fatal decoding in XML processors. Servo used a shared replacement decoder that also forwarded all later markup. An XML document served with an explicit UTF-8 charset could therefore create elements beyond an invalid byte.

Keep a valid decoded prefix and stop forwarding the stream when the XML decoder reports an error, including at end of input. If that leaves no document element, show an inert error element following the [XML navigation rules](https://html.spec.whatwg.org/multipage/#read-xml). HTML and plain text continue to use replacement decoding. Script-supplied strings and syntactic XML errors are separate paths.

The [byte-level reduction](bench/xml-bytes.html) distinguishes a lone continuation byte from a correctly encoded replacement character and from a valid two-byte character. It also checks that the same bad byte in an HTML response allows parsing to continue.

The 15 matched Linux URLs retained all 12 full passes. The only change among the 151 assertions was numbered Acid3 test 70, taking the experimental harness from 93 to 94 of 100. The separate visual reftest still fails. The reduction passed all four cases, up from three. Across all 36 local checks, including delayed byte splits and script execution before and after an error, passes rose from 19 to 36 in both modes. These tests follow XML’s fatal-error rule even in cases where other engines still expose later content.

### Iframe SVG documents

[HTML’s getSVGDocument() algorithm](https://html.spec.whatwg.org/multipage/#dom-media-getsvgdocument) first obtains the [content document](https://html.spec.whatwg.org/multipage/#concept-bcc-content-document). The iframe getter uses the existing active-pipeline lookup and origin-domain comparison with its owner document. It returns that same document for XML navigations with MIME type `image/svg+xml`. It returns null for inaccessible, detached, ordinary XML and HTML cases. Removing the SVG root does not change the document’s MIME type.

The [15 direct checks](bench/iframe-svg.html) cover SVG identity, root removal, ordinary XML with an SVG root, HTML containing SVG, an opaque origin, navigation and removal. The [cross-origin WPT](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/embedded-content/the-iframe-element/document-getters-return-null-for-cross-origin.html) requires null from both getters. [Acid3 test 74](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/acid/acid3/test.html#L2580-L2596) also requires a loaded object document and its getters. Retire this patch when Servo exposes the iframe method with the same origin and MIME checks.

The Linux comparison rose from 8 to 9 fully passing URLs out of 15. The cross-origin iframe check now passes both assertions, consistent with Chrome, Firefox and Safari. This was the only change in pass status among 119 matched assertions. The local page rose from 7 to 15 passes out of 15. Across the wider set of direct checks, 40 of 88 became 82 of 88 with no losses. The six remaining checks require object support.

Acid3 stayed at 94/100. Test 74 passed the iframe identity checks and reached the object document check. The separate visual result was unchanged.

### Finish parsing children at their closing tag

[HTML stack removal](https://html.spec.whatwg.org/multipage/parsing.html#remove-an-element-from-the-stack-of-open-elements) finishes parsing an element’s children. The [in body](https://html.spec.whatwg.org/multipage/parsing.html#parsing-main-inbody) rules close an object by popping through its matching start tag. A parser pause can occur between that tag and the end of the document.

Both bulk pop helpers use the same callback as a single pop. This lets an [object](https://html.spec.whatwg.org/multipage/iframe-embed-object.html#the-object-element) queue resource selection after its closing tag, including inside a parsed fragment. The existing end-of-file path still handles unclosed elements once. [XHTML](https://html.spec.whatwg.org/multipage/xhtml.html#parsing-xhtml-documents) already reports both paired and self-closing elements.

The source pin uses the same registry markup5ever as Servo’s XML parser. Six isolated Rust checks exercise script pauses, a split closing tag, implicit descendants, a table context, a fragment and end-of-file completion. Five failed on the original parser. All six pass after this change.

### Object child documents

An [object element](https://html.spec.whatwg.org/multipage/iframe-embed-object.html#the-object-element) can represent a document or show its fallback children. Servo previously reflected the URL without loading that document. Queue representation selection after insertion and parsing, defer it while hidden, and reconsider it on changes to rendering, activity, ancestor fallback or the resource attributes.

Use the existing [child navigable](https://html.spec.whatwg.org/multipage/document-sequences.html#create-a-new-child-navigable) path for the document, including the frame registry, navigation, history replacement, painting and teardown. The same-origin-domain check stays in the shared [content document](https://html.spec.whatwg.org/multipage/document-sequences.html#concept-bcc-content-document) getter. Superseded requests and child navigations cannot finish a later load.

The response type takes precedence over the attribute hint. If neither supplies a type, consult Servo’s [MIME classifier](https://mimesniff.spec.whatwg.org/#reading-the-resource-header). The initial object fetch and child navigation can make separate requests for uncached resources. Raster image loading remains a separate path.

The [seven-child setup](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/acid/acid3/test.html#L2318-L2359) creates six iframes and one object. [The later check](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/acid/acid3/test.html#L2449-L2464) waits for their load events before removing a text node from the SVG iframe. A local reduction checks each event exactly once without assuming an order.

An object can only show fallback if its ancestors allow it. A suppressed nested object must stay inactive until its parent selects fallback. For HTTP failures, submit the [resource timing entry](https://www.w3.org/TR/resource-timing/#processing-model) before dispatching the error event so the handler can inspect the request.

Serve [seven child loads](bench/seven.html) and [parser-created objects](bench/object-parser.html) over HTTP. Both pages use local Blob URLs by default. The parser page went from two of six checks to all six on Linux. Retire the local parser patch once the pinned tree builder reports bulk pops. Retire the document loader once Servo handles selection, lifecycle and fallback natively.

On Linux the 181 matched WPT URLs gained six complete passes and 21 individual assertions with no lost passes. The numbered Acid3 test gained test 69. One SVG resize test that previously timed out reached an error because it calls the separate object document getter. A second change supplies that getter.

### Object document getters

[HTMLObjectElement.contentDocument and contentWindow](https://html.spec.whatwg.org/multipage/#dom-object-contentdocument) use the same child navigation state as iframes. The window getter returns the current WindowProxy. The document getter also checks that the active child document and the object’s owner document are same origin-domain. [getSVGDocument()](https://html.spec.whatwg.org/multipage/#dom-media-getsvgdocument) then checks whether XML navigation created the document for `image/svg+xml`. None of these getters creates or caches a document.

The [15 direct checks](bench/object-getters.html) load a single SVG URL in an iframe and an object. Each element must return the same document from both getters, and the two elements must have distinct documents and windows. Both APIs must clear upon removal. [Acid3 test 74](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/acid/acid3/test.html#L2580-L2596) checks same-document identity. The [cross-origin WPT](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/embedded-content/the-object-element/document-getters-return-null-for-cross-origin.html) requires null from both document getters. Retire this patch once Servo supplies these accessors on its native object loader.

[Acid3 test 79](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/acid/acid3/test.html#L2954-L2963) removes every child of the embedded document and inserts a new SVG root. The [replacement check](bench/object-replace.html) exercises the ordinary DOM [pre-insert algorithm](https://dom.spec.whatwg.org/#concept-node-pre-insert) on that same document. Serve the page and [replacement.svg](bench/replacement.svg) together over HTTP with the SVG MIME type.

Linux gained three complete passes on 21 paired URLs. The SVG resize harness now reaches all three assertions. Its initial width remains wrong, and the two other expected values match the file's intrinsic size. The invalid-image fallback test now reaches the resize step and times out waiting for an image error. The preceding Linux document loader has no raster decoder. Keep this change on hold for integration testing with the separate raster path in private stages 502 and 530.

### XML end tag matching

The [Element Type Match constraint](https://www.w3.org/TR/xml/#GIMatch) requires the end tag to use the exact name of the open element. Unmatched tags are [fatal errors](https://www.w3.org/TR/xml/#dt-fatal). Servo previously let its recovery-oriented XML tree builder continue to create nodes and execute scripts in the rest of the document.

Compare the original qualified names before the tree builder resolves namespaces or recovers. A mismatched end tag terminates normal XML processing while preserving already-processed nodes and script side effects. Document loading can still complete. This check leaves HTML error recovery alone. It does not treat every tokenizer warning as fatal, since the tokenizer also warns on some legal character references and internal DTD subsets.

The [standalone script checks](bench/xml-script.html) include well-formed XML, differing prefixes, invalid closing tags, HTML recovery, and scripts before and after a malformed element. Other XML well-formedness constraints and the presentation of diagnostics in string-parsed documents are separate issues.

An [internal DTD subset](https://www.w3.org/TR/xml/#sec-prolog-dtd) can contain markup inside a quoted entity declaration. The tokenizer currently stops at the first greater-than character in that subset. Isolate the declarations before checking element boundaries, preserving the rest of the doctype and the line breaks. The [entity literal check](bench/xml-entity-literal.html) confirms that the declaration cannot contribute document tags. Only actual tags in the document can trigger the new mismatch check.

The tokenizer still lacks the internal entity expansion required by [XML 1.0 §5.1](https://www.w3.org/TR/xml/#proc-types). This limits the existing entity assertions. Retire the guard when the tokenizer processes internal declarations correctly and retire the matching check when the XML parser stops normal processing at unmatched closing tags.

Both the default and experimental Linux runs improved from 35/66 to 66/66 direct checks. Of 117 matched WPT URLs, 90 passed on both builds. The only changed assertion was Acid3 test 80, which passed. The valid XHTML entity case completed on both builds with the same existing assertion failure. A speculative fetch may still start before the mismatch is reported, but no later script executed or contributed DOM nodes in these checks.

### Zero-size font metrics

[CSS Fonts](https://drafts.csswg.org/css-fonts-4/#font-size-prop) scales the em of a scalable font by its requested size. [CSS Inline](https://drafts.csswg.org/css-inline-3/#inline-height) distributes half the leading on each side of the font’s ascent and descent. With both font size and line height set to zero, the root inline box contributes no descent. An empty 82px inline block raised by 80px therefore needs a 162px line. A 20px line height adds 10px below the baseline, even at zero font size.

On Linux, FreeType supplied 1px metrics for a zero-size request. This reduced the 162px line to 161.6167px. In Acid3 the resulting 23/60px displacement moved the score, the first line of instructions and a link underline up one raster row. Use empty horizontal and vertical metrics for an exact zero request. Positive app-unit sizes keep their existing lazy metric initialization.

The [direct checks](bench/zero-font-metrics.html) cover raised and lowered inline blocks, explicit and normal line heights, font-relative lengths, changing font size and both vertical writing modes when enabled. Chromium 156 passed all 90 checks. The numbered Acid3 results are independent of this visual comparison.

With experimental features, Servo went from 42 to 90 passing direct checks out of 90. Defaults went from 18 to 42 out of 42. All 12 positive-size controls were unchanged. Seven assertions improved across 43 matched WPT URLs, with no lost passes. Under WPT settings, the visual Acid3 difference fell from 12,880 to 10,533 pixels. The score suffix and instructions match the reference pixel for pixel, and the numbered result remains 98/100.

Retire the workaround when the platform font paths consistently return zero metrics at zero font size.

### Existing SVG stages for Linux validation

This branch replays existing private changes from [#58](https://github.com/jonathanKingston/browser-engine-experiments/pull/58) and [#77](https://github.com/jonathanKingston/browser-engine-experiments/pull/77) on the earlier Linux series. The integrated sources already include stages 349, 350, 351, 415 and 416. The earlier tree also needs the image invalidation helper extracted in stage 346. Do not apply this validation sequence a second time.

[SVGRectElement](https://svgwg.org/svg2-draft/shapes.html#InterfaceSVGRectElement) returns a live animated length. A write to its [base value](https://svgwg.org/svg2-draft/types.html#__svg__SVGLength__value) must update that same rectangle. The [small rectangle checks](bench/svg-rect-length.html) test value identity and attribute changes. The comparison retains the original SVG length expectations, including cases where the pinned tests and SVG 2 differ about assigning a value with unknown units.

[SVG 2 focus rules](https://svgwg.org/svg2-draft/interact.html#Focus) exclude elements in non-rendered subtrees. When tested without the existing SVG focus change, 18 focus assertions on one page regressed on three paired runs.

Including the focus change restored all 18 passes on every repeat. Four additional focus pages gained 28 passing assertions and two new whole-page passes. On the original 83 Linux URLs, the five existing changes together gained 14 full passes and 244 passing assertions with no losses. An SVGLength setup error now reaches an ex-unit conversion failure. The numbered Acid3 score increased from 98 to 99 with test 75. The separate visual reftest still differed by 10,305 of 480,000 pixels.

These results describe the earlier Linux branch only. Omit this validation batch from integration where these SVG stages already exist.

### SVG text character counts

[SVG 2](https://svgwg.org/svg2-draft/text.html#__svg__SVGTextContentElement__getNumberOfChars) counts addressable UTF-16 code units before text transformation. Servo reads the current DOM and computed styles, collapses whitespace across text nodes and skips unrendered subtrees. Characters beyond the end of a path still count.

The [182 direct checks](bench/svg-text-characters.html) cover edits, namespace changes, whitespace inheritance, nested spans and path overflow. Serve the file over HTTP so the parent page can read the SVG document in its zero-sized iframe. As in Acid3 test 77, appending `abc` must immediately yield three characters.

Glyph measurements, text selection and SVG conditional processing remain separate work.

On Linux, two independent invocations of the unchanged numbered Acid3 test each passed 100/100 on the same experimental release binary (`517b6e34af4fa007a2de71573d54dca7129a35f653cb7fbad3a9fe00477dfdae`). The 25 focused URLs gained 45 passing assertions, including test 77. Two URLs became full passes. All 58 additional controls kept their previous statuses. All 182 direct checks passed in both profiles.

The separate visual test still differs by 635 pixels at 800 × 600. An anchor remains red under Servo's privacy treatment of visited links, which [Selectors](https://drafts.csswg.org/selectors/#link) permits. Keep the reference and privacy behavior intact. Repeat the checks on macOS before integration.

Drop this patch when the engine provides the same live character counts, including edits in an embedded SVG document.

## Replay a patch

Use dedicated directories, Servo's [build prerequisites](https://book.servo.org/building/building.html) and a full WPT checkout at the revision in [pins.json](pins.json). The historical full runs and focused pairs through stage 265 used macOS arm64. Focused comparisons starting with 265 against 266 use Linux x86-64 and four WPT processes. Both use Rust 1.99.1, Python 3.11, the dummy media backend and Servo's experimental WPT configuration. Each before and after pair uses the same host and WPT revision. Keep scores from different platforms separate. The runner uses the WPT project's Servo product with its temporary profile and test-only certificate settings. Use it only on a local WPT server. It leaves browser defaults alone.

```sh
out=.runs/servo-pair
wpt=.runs/servo-wpt-tests
export RUSTUP_TOOLCHAIN=1.99.1
python3 scripts/replay_servo.py --out "$out" --through base --build
python3 scripts/replay_servo.py --out "$out" --through selectors --build
python3 scripts/servo_results.py --urls selectors > "$out/urls.txt"
for stage in base selectors
do
  "$out/servo/.venv/bin/python" scripts/servo_wpt.py --out "$out" --wpt "$wpt" \
    --stage "$stage" --urls "$out/urls.txt" --report "$out/$stage.json"
done
python3 scripts/servo_results.py --compare selectors "$out/base.json" "$out/selectors.json"
python3 scripts/servo_results.py --changes selectors
python3 scripts/servo_results.py --check
```

Omit `--build` for a clean application check. Use `--sources DIR` to fetch the pinned revisions from local `DIR/servo` and `DIR/stylo` clones. Stages with a Taffy tree also use `DIR/taffy`. The replay verifies each staged tree and rejects unstaged changes. It can resume at a verified stage. The build uses a local Cargo patch and restores the upstream lockfile on exit. The local paths replace the 11 locked Stylo sources. If a stage patches [Taffy 0.17.0](https://github.com/DioxusLabs/taffy/tree/c74da34971bf2dceb597dedb937e7dbbf83a96dc), replay checks its pinned tree and replaces only that crate’s exact registry source and checksum as well. Earlier stages continue using the registry package. Taffy’s [MIT license and copyright notices](https://github.com/DioxusLabs/taffy/blob/c74da34971bf2dceb597dedb937e7dbbf83a96dc/LICENSE) apply to its sources.

Starting at stage 171, a group of patches can share a single pair. For example, stages 171–174 use the union of the four checks and their regression controls. Build `srcsetselect` and `porttarget` and use `--urls porttarget` for both. Pass the last stage of a group to `--urls`, `--changes`, `--compare` and `--save`. Each intermediate stage is still available to replay when isolating a loss. Compare the two builds on identical pages, inspect individual losses and bisect the group if a regression appears.

Stages 185 and 187 add local patches to [content-security-policy 0.9.0](https://github.com/rust-ammonia/rust-content-security-policy/tree/a75b255dcb668982b7586f08edb3f5293b0622ea) and [keyboard-types 0.8.3](https://github.com/rust-windowing/keyboard-types/tree/24446d6fe974bca4303affd07072939f4a7aab6f). Replay checks each registry version and checksum before substituting its pinned source. The patches include the crates' MIT notices.

The `--changes` command prints saved URL and subtest changes as JSON lines. Occurrence zero is the URL. Numbered occurrences distinguish repeated assertion names. Each compressed report stores the first build’s outcomes and complete changed rows for the second, with a digest over the reconstructed result. When recording a new pair, add the stage's files and trees to `pins.json`, run `python3 scripts/servo_results.py --save STAGE BEFORE.json AFTER.json`, record the printed `focused_sha256`, then regenerate the table with `python3 scripts/servo_results.py`.

For a full run, replace `--urls` and its argument with `--shard N` for each N from 1 to 6, using a different report file for each shard. The runner partitions by WPT’s URL hash, uses six processes for focused checks and twelve per full shard, and reuses the generated manifest. Run full shards serially. Focused comparisons can use a separate checkout with non-overlapping WPT server ports.

## Record full runs

[Local runs](results/full/runs.json) start with the unpatched local `base`. Record new builds in patch order, after testing their separate focused pairs. Use all six shards from the same stage on the same platform. For a fresh series use a separate experiment checkout with an empty `servo/results/full` directory.

```sh
python3 scripts/servo_full.py --save "$stage" "$out"/full-"$stage"-?.json
python3 scripts/servo_score.py
python3 scripts/servo_score.py --check
python3 scripts/servo_full.py --summary
```

The import verifies the WPT pin, product, stage, platform, duplicates and exact URL inventory. The compressed baseline retains every normalized URL status and ordered assertion name and status. Later files store complete replacement rows only where the outcomes changed. Each file identifies the Servo and Stylo source commits for base or all active source trees for patched builds and pins its predecessor by hash. The index uses SHA-256 of the uncompressed JSON. This keeps the table reproducible without publishing timestamps, console output or per-test diagnostics.

Use `python3 scripts/servo_full.py --changes "$stage"` for every changed URL and assertion since the preceding local run. Inspect the losses, including missing repeated assertions, before interpreting the net change. The score table, per-area CSV and work queue use the last verified full inventory. A local result can differ from the public nightly because of the build, operating system, media backend and timing.

### First 22 patches

The first full comparison went from 92,640 to 94,003 passing URLs. There were 1,406 gains and 43 losses. The Chrome and Safari priority set gained 1,192 and lost 22. Individual assertions gained 5,433 passes and lost 251.

The [paired rerun](results/batches/base-builtin.json.gz) covers all 79 URLs that lost a pass at either level or changed to an error, timeout or crash. Of the original losses, 27 URL losses and 34 assertion losses reproduced. The rerun also lost 14 other assertions. The two new crashes on formerly passing iframe and DOM tests did not reproduce as pass-to-crash changes. All full results stand, including the inconsistent ones.

Follow up on orthogonal grid and block sizing, vertical text alignment, shapes, ellipsis and negative calculated counter weights. Later patches already address some of these in focused runs. The next full comparison measures their overall effect. The rerun’s uncompressed SHA-256 is `076772189a80ec966df7040472838e54dd050df557d85de272ad1d4c7021a2ef`.

### First 53 patches

The second full comparison, through flow alignment, gained 1,325 URLs and lost 49. Of these, 395 gains and 30 losses are in the Chrome and Safari priority set. The result is 95,279 passes out of 128,648 (74.06%). Individual assertions gained 3,992 passes and lost 178. The largest URL gains came from grid (884), counter styles (217) and conditional rules (124).

The [paired rerun](results/batches/builtin-flowedges.json.gz) covers all 73 URLs with a lost pass or a new error, timeout or crash. It reproduced 29 of 49 URL losses and 58 of 178 assertion losses. Another 16 assertions lost a pass on the rerun. The uncompressed SHA-256 is `726463ceb86225da1713e09f453e35cdf2eafe459f4e68fb2f1a2bfbf6d88d20`.

Of the 29 reproduced URL losses, 26 were in grid lanes, two in gap decorations and one in the form picker test, which reported an unexpected open alert. A separate repeat of the 34 CSS cases with the later layout changes recovered 17 of the 29. The full table keeps the original results. Neither of the two new crashes on previously passing URLs reproduced. The revoked media blob URL test changed from timeout to crash again on the rerun.

### First 106 patches

The third full comparison, through `tryorder`, reached 95,884 of 128,648 pages (74.53%). It gained 645 and lost 40 relative to `flowedges`. The Chrome and Safari intersection rose by 462 to 82,620 of 95,184 (86.80%). CSS Shapes accounted for 288 gains, anchor positioning for 170 and grid for 151. The full run also gained 18,965 assertions and lost 354.

Shard three was interrupted when a WebDriver port was in use. The runner completed the missing 20 URLs separately. The two reports had matching run information and no overlapping URLs. The combined shard matched all 21,513 expected URLs. The six shards matched the complete inventory exactly.

The [paired rerun](results/batches/flowedges-tryorder.json.gz) covers all 79 pages with a lost pass or a new error, crash or timeout. It reproduced 17 URL losses and 31 assertion losses across 15 pages. The 17 pages comprise eight anchor positioning cases, four nested grid lanes cases, two shape zoom cases, two IndexedDB timeouts and a subgrid gap decoration case. Six of the anchor losses involve fixed-position scroll targets and have separate controls in later stages. The full table retains the original results.

### First 159 patches

The [full run through svgroot](results/full/svgroot.json.xz) covers all 128,648 inventory entries exactly once across six shards. It counted 96,836 complete passes (75.27%) and 319 skips. Of the 95,184 URLs passed by both Chrome and Safari, Servo passed 83,369 (87.59%). Ladybird passed 106,005 overall and 89,992 on that shared set. Servo needs 9,170 additional net passes to exceed the pinned Ladybird total.

Compared with stage 106, 1,052 URLs gained a pass and 100 lost one. Assertions gained 11,512 passes and lost 217. Fragmentation, multicolumn layout and editing account for 626 of the new page passes. Crash reports fell from 273 to 40, while timeouts increased from 1,919 to 1,942. The media backend and the harness can change how a failed URL ends. A crash that becomes a timeout still counts as a failed URL.

Stage 106 used `eeea6a9254` and stage 159 used `d7997db411`. The 952-pass difference includes the change of upstream revision. See the [focused upstream comparison](results/progress.md#focused-rebase-comparison) for checks which held the patch series constant. Later patches are measured separately.

The [paired rerun](results/batches/tryorder-svgroot.json.gz) covers all 266 URLs that lost a page or assertion pass or newly reported an error, timeout or crash. It reproduced 76 of the 100 page losses and 62 of the 217 assertion losses. A further 32 assertion losses appeared only on repeat. Of the repeated page losses, 37 were in CSS fragmentation and multicolumn layout, and 11 in SVG text. Check the reference rendering as well as the test before treating a lost match as a regression.

Of the 40 crash reports, 27 also crashed at stage 106. All 27 are in the [recurring set](results/recurring.csv) checked through stage 204. None of the 13 newly reported crashes repeated in the paired rerun. These reruns do not replace the original full results.
