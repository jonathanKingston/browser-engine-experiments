# Servo WPT experiments

[Running support table](results/progress.md) · [Scores by area](results/areas.csv) · [Misses other browsers pass](results/peers/README.md) · [Upstream issues](upstream.md) · [Differences from specifications](notes/specification-differences.md) · [Source pins](pins.json) · [Browser runs](results/browsers.json)

Each full run scores Servo on the shared WPT inventory. The priority score counts the URLs that Chrome Stable and Safari Stable both pass. Start with those URLs. Within this group, try the ones Firefox Stable also passes first. The work queue uses the same ordering and scoring as Blitz.

## What counts

The pin includes all 128,648 URLs selected by the Servo WPT runner for testharness, reftest, crashtest, wdspec and test262. The public Servo, Safari and Ladybird reports contain exactly that set. Chrome and Firefox each have 762 more, which do not enter the comparison. Query variants count separately.

A passing URL requires a standalone `PASS`, or `OK` with at least one subtest and every subtest passing. Timeouts, errors, crashes, missing implementations and skips remain in the denominator. A focused pair never updates the full score.

The public nightly is a comparison point. The [original local revision](https://github.com/servo/servo/tree/eeea6a92549526fd70a8550caf68e0695ec1256f) matches the Servo source used in the Blitz experiments. The [first rebased revision](https://github.com/servo/servo/tree/d7997db4110b8e2e0470c4d8ee2c73c67105bad5) was pinned from Servo main on 21 December 2026 at 12:12 UTC. The [second rebased revision](https://github.com/servo/servo/tree/875075355c13ed501ee9018ed0ba992d526addb6) and the [current replay revision](https://github.com/servo/servo/tree/158dd1a9887feeb86dae5d533e8e57273a1ee848) have separate focused comparisons below. Existing full and focused measurements retain their original source pins. Compare local patches on the same machine and revision.

The full and rebase reports retain the source hashes measured on each machine. After formatting a patch, [the historical pins](previous.json) and [rebase index](rebases.json) pair the recorded and formatted trees for the affected reports. The reader checks the report digest, stage, exact tree pair and all other sources. Each pair is declared, not verified: no test or workflow rebuilds the recorded tree and compares it with the formatted one, so check that with rustfmt when adding a pair. Current replay uses the formatted trees, and a workflow job replays the original pin's trees. Formatting does not add WPT passes.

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
  python3 scripts/replay_servo.py --pin d7997db4110b8e2e0470c4d8ee2c73c67105bad5 \
    --out .runs/servo-new --through "$stage"
done
python3 scripts/servo_score.py --rebase-urls upstreamfocus > .runs/upstream.txt
python3 scripts/servo_score.py --rebase-urls pincontrol > .runs/overlap.txt
python3 scripts/servo_score.py --rebase-changes rtcconfig
```

Pass each URL list to the [focused runner](#replay-a-patch) for each binary. The 123 upstream cases cover WebRTC, WebGL, WebXR, storage, Web Storage and IndexedDB. The 75 overlap cases come from the eight stages that touch the two shared files. For each stage we took the ten URLs with the lowest SHA-256 of the UTF-8 path without its leading slash, then removed duplicates. Our series retains 37 extra pages and 181 extra assertions on both pins in this selection.

Two diagnostics use different settings. `rtcconfig` reruns the WebRTC subset with `--binary-arg=--pref=dom_webrtc_enabled=true`, matching Servo's WebRTC test preference. `glfocus` mounts `tests/wpt/webgl/tests` from Servo under `/_webgl/` as an additional wptrunner manifest with empty metadata. The new storage check passed all 16 cases on both new binaries with `--headless --temporary-storage --exit --check-storage-sql-conformance about:blank`. The old pin lacks this command. None of these diagnostics counts toward the full score.

The [original trees](previous.json) also preserve replay of the first 159 patch pairs. On a separate 590-page control through `svgroot`, the old and new patched builds each passed 376 pages with identical assertion results. Full runs from `base` through `tryorder` use the original pin. Later runs measure the combined change in upstream and local code.

The second rebase holds stage 823, `argumentobjectroot`, fixed while moving from `d7997db411` to `875075355c`. The [four-way focused table](results/progress.md#focused-rebase-comparison-d7997db411--875075355c) keeps upstream-only changes, local changes on each base and changes between the patched builds separate. Its 104 changed-area URLs gain two pages and 33 assertions from upstream on both sides. The 132 parser controls gain one page and 31 assertions on both sides. The selections overlap. Neither comparison changes the full score.

```sh
for pin in d7997db4110b8e2e0470c4d8ee2c73c67105bad5 875075355c13ed501ee9018ed0ba992d526addb6
do
  for stage in base argumentobjectroot
  do
    python3 scripts/replay_servo.py --pin "$pin" --out ".runs/servo-$pin" --through "$stage"
  done
done
python3 scripts/servo_score.py --rebase-urls upstream104 > .runs/upstream104.txt
python3 scripts/servo_score.py --rebase-urls parser132 > .runs/parser132.txt
python3 scripts/servo_score.py --rebase-changes upstream104
```

The third rebase holds all 1,756 stages through `topanchormode`, while moving from `875075355c` to `158dd1a988`. It also moves Stylo, `usvg` and `resvg`, and keeps the WPT revision. The [four-way table](results/progress.md#focused-rebase-comparison-875075355c--158dd1a988) covers the pages whose expectations upstream changed, and a selection from the areas it changed. All four builds ran on Linux x86_64. The [rebase notes](notes/rebase-158dd1a988.md) say what each resolved stage does now, which stages upstream made unnecessary, and which pages lost something.

[The rebase index](rebases.json) separates the archived source cutoff (`through`) from the fixed four-build cutoff (`comparison`). [The d799 snapshot](history/d7997db411/pins.json) preserves the first 823 source records and appends the later Linux collection measurement. Its [digest index](history/d7997db411/index.json) identifies the original patches at experiments commit `de618cd996f12baf8aa01e7b27c69a56c29dcf01` and names a separate commit for stage 824. Replay reuses a current file only when its digest matches, otherwise reads the original bytes from Git history, and verifies every digest before creating historical checkouts. In a shallow checkout, pass `--fetch-history` to explicitly retrieve the required commit, or run the fetch command printed by the replay script. Scoring and dashboard generation never fetch history.

`--previous` still replays the original `eeea6a9254` series using those patch bytes and their [original tree metadata](history/d7997db411/previous.json). The first rebase report and every existing result payload are unchanged; full runs through `scrollsettle` continue to use their measured revisions.

## Patch series

[Focused results](results/focused.md) compare consecutive builds, or name the base when other stages landed in between. Each [stage](pins.json) records the Git trees of all active sources, including unchanged trees. These patches are local experiments against the pinned MPL-2.0 sources. Keep their upstream license and author notices when rebasing.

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
266. **Resolve link relations for MathML anchors.** MathML links use the same opener and referrer checks as HTML links at activation time.
267. **Enable MathML Core in experimental servoshell.** The experimental feature switch activates Servo’s existing MathML preference.
268. **Include MathML hyperlinks in sequential focus.** Focusable MathML links participate in keyboard navigation and default tab order.
269. **Parse MathML displaystyle and scriptlevel hints.** Explicit signs on script levels change the inherited depth, and updates invalidate the corresponding hints.
270. **Load the MathML user agent stylesheet with MathML Core.** The extra stylesheet supplies element defaults only when MathML is enabled.
271. **Use math-auto for MathML identifiers.** Identifiers use mathematical italics by default and respect the normal variant.
272. **Parse length hints on MathML boxes.** MathML width hints accept lengths and leave percentages and intrinsic keywords to CSS.
273. **Preserve the requested ascent of mspace.** The height attribute provides a sizing hint and keeps the original ascent when CSS overrides the height.
274. **Resolve the mspace baseline during layout.** Font and viewport relative ascents use the layout context for the space.
275. **Clamp computed math depth to its signed range.** Large positive and negative values saturate at the representable limits.
276. **Read the font’s MATH script scale factors.** The font provides the two script scales when the OpenType table defines them.
277. **Scale script fonts across math depth changes.** Depth transitions account for the separate first and second script sizes and the fallback scale.
278. **Apply compact math styling to tables.** Math tables use compact style with centered cells and MathML cell padding.
279. **Resolve MathML cell spans through table layout.** The table grid uses the same span limits for HTML and MathML cells.
280. **Center the contents of block math.** A formula that is wider than its block keeps its inline start reachable.
281. **Ignore inter-element space in native math layout.** The layout builder filters whitespace in formula rows while retaining ordinary CSS layout for display overrides.
282. **Handle key generator exhaustion asynchronously.** The request reports a constraint error when the next key is out of range.
283. **Compare string keys by UTF-16 code unit.** Script comparisons agree with the ordering of the stored keys.
284. **Use the database’s sorted store names in version changes.** Upgrade transactions reuse the database list of object stores.
285. **Reject an open closed during its upgrade.** Committed changes survive the close, and the open request receives an error.
286. **Expose the upgraded version after commit.** Connections outside the upgrade transaction observe the last committed version.
287. **Read OpenType subscript and superscript metrics.** Script layout converts the relevant font constants to app units on demand.
288. **Share atomic inline placement with math layout.** Formula children reuse the existing baseline and positioned descendant bookkeeping.
289. **Lay out horizontal formula rows on a common baseline.** Atomic children contribute their intrinsic widths and vertical extents to a single row.
290. **Position MathML subscripts and superscripts.** The row places a base and its script pairs using shared shift and clearance rules.
291. **Lay out an implicit row in each MathML cell.** A cell keeps table sizing while its formula children share a baseline.
292. **Track pending requests until dispatch or abort.** Removing the current request before dispatch lets a cursor reuse it during a success handler.
293. **Preserve the exception that aborted a transaction.** An explicit abort leaves the cause null, and an uncanceled request error retains its exception.
294. **Release transactions when a database global is discarded.** The backend can resume queued work when script can no longer report completion.
295. **Roll back one failed operation within a live transaction.** A canceled constraint error leaves earlier changes available.
296. **Keep one write transaction across asynchronous batches.** SQLite rolls back uncommitted records and index changes together.
297. **Recheck generated keys at write time.** Earlier failed requests and other writers can change the next key after the value was cloned.
298. **Queue deletion behind active connections.** Delete requests wait until the outstanding connections allow deletion.
299. **Wait only for transactions belonging to a closing connection.** The version change path accounts for connections closed during another handler.
300. **Capitalize the Dutch IJ digraph as a unit.** ICU’s Dutch mapping preserves source offsets for both letters.
301. **Use language and surrounding text when mapping case.** Language-sensitive upper and lower case handling includes final sigma and combining marks.
302. **Resolve flex justification in main-axis order.** The physical sides of a reversed main axis stay distinct from flex start and end.
303. **Respect safe alignment on an overflowing flex cross axis.** Auto margins retain precedence over the overflow fallback.
304. **Resolve flex self alignment using the item writing mode.** The existing grid conversion supplies the physical side for self-start and self-end.
305. **Apply hanging and each-line indentation during measurement and layout.** The two text-indent keywords use the same line and continuation conditions in both paths.
306. **Visit math children through their line fragments.** Paint and hit testing follow the existing line traversal for atomic children.
307. **Keep positioned descendants out of the formula argument list.** Out-of-flow children retain their positioning context without occupying a script or base slot.
308. **Read font metrics for math accents and limits.** Font design units are converted at the current size when a stack needs the constants.
309. **Place over and under limits around a math base.** The row uses the base and the existing upper and lower arguments to size the stack.
310. **Read OpenType radical and degree metrics.** Radicals use the font’s spacing and degree raise values when available.
311. **Position the index of a radical.** The index and base share one placement calculation that limits negative kern.
312. **Keep normal inline layout for MathML text and CSS children.** Rows composed entirely of ordinary inline boxes use the text layout path.
313. **Align a failed space distribution at flex start.** Space-between and stretch preserve the reversed main axis, while explicit safe alignment keeps its own fallback.
314. **Skip first-letter generation in math formatting contexts.** The pseudo-element requires a first formatted line.
315. **Keep floated math children in their formula row.** Math arguments stay in flow even when a float has changed their computed display.
316. **Apply the inline padding of a fraction.** The default stylesheet reserves a pixel on each inline edge.
317. **Clean up database handles on worker termination.** The worker termination path releases handles even when the owner requested the shutdown.
318. **Share the upgrade writer with index population.** Index extraction can span asynchronous batches without leaving an occupied worker.
319. **Commit the database version with schema and record changes.** An upgrade publishes its schema, data and version together.
320. **Drain an abandoned upgrade before starting another.** The next open waits until the outstanding worker releases its SQLite connection.
321. **Use SQLite rollback for aborted upgrades.** The transaction restores previous records and index identifiers without duplicating the database.
322. **Retire discarded version change waiters.** A discarded connection no longer leaves the open queue blocked.
323. **Reject operations submitted after a transaction aborts.** Late script messages cannot reopen a failed transaction.
324. **Send the commit once script has finished queuing work.** The backend completes outstanding batches and observes the ordering of earlier transactions.
325. **Resolve math lengths against their originating style.** Percentage bases remain available to the operator layout algorithm.
326. **Invalidate cached math space ascent after attribute changes.** A changed ascent takes effect even under an overriding CSS height.
327. **Rebuild table slots after a MathML cell span changes.** Slot changes invalidate neighboring cell placement through the table grid.
328. **Include math line padding in scrollable overflow.** Overflow follows the line to the container’s inline-end padding.
329. **Apply mpadded dimensions and offsets to its inner row.** Only padded boxes store the additional inner dimensions.
330. **Wake the worker event loop during termination.** An idle worker can observe shutdown and release its database connections.
331. **Abort the upgrade on a schema error.** Changes without a cancelable request roll back with the rest of the upgrade.
332. **Restore index handles on a schema rollback.** The original handles and names remain available after an aborted deletion.
333. **Share the first matching key lookup between get and getKey.** The SQL query reads only the requested column from the lowest matching record.
334. **Reuse a database reader across cursor batches.** The database releases the cached connection once idle.
335. **Schedule one transaction cleanup at the originating task boundary.** Creating a transaction no longer schedules redundant cleanup work.
336. **Use the connection ID to find a pending open.** The open request and connection share an identifier, and failed requests no longer need connection callbacks.
337. **Measure intrinsic columns again when percentage height transfers through a ratio.** Row size can determine a nested grid’s inline contribution even during a width-only measurement.
338. **Clip named area ends to the shared subgrid lines.** An overlapping area ends at the last shared line, while an area wholly outside the subgrid supplies no implicit name there.
339. **Resolve MathML operator form and spacing.** The operator dictionary and explicit lengths supply spacing for the inferred or specified form.
340. **Find the core operator through embellished expressions.** Changes to nested operators update the surrounding row’s spacing and space-like classification.
341. **Move limits to script positions in compact math.** Eligible operators use the same subscript and superscript placement as explicit scripts.
342. **Choose limit metrics for the base operator.** The stretch direction of the base affects how the upper and lower gaps are measured.
343. **Include element IDs from all namespaces in Window named access.** One element matching by both name and ID yields a single object.
344. **Retain resource timing when the media backend rejects a response.** A successful fetch still supplies timing information when playback cannot start.
345. **Escape angle brackets when serializing XML attributes.** SVG images containing markup in attribute values round trip through the XML serializer.
346. **Invalidate decoded inline SVG text after font loading.** Text-bearing images reuse their serialized source and shape their contents with the newly available font.
347. **Dispatch the outer SVG document load event.** The document sends a non-bubbling load event to its SVG root.
348. **Follow the reversed path for text on its right side.** The per-run path changes direction before resolving the offset, leaving the shared path intact.
349. **Keep non-rendering SVG descendants out of CSS box construction.** The outer viewport paints the image while descendant computed display values remain observable.
350. **Exclude non-rendered SVG subtrees from focus.** The SVG focus path checks rendering eligibility before honoring links and tab order.
351. **Invalidate the enclosing SVG image when its subtree changes.** Attribute and child updates use the existing serialization invalidation path.
352. **Use the laid-out viewport of an SVG without a viewBox.** Changes to the outer content size invalidate the serialized percentage basis.
353. **Read OpenType fraction and stack metrics.** Display and compact formulas select the appropriate numerator and denominator clearances.
354. **Resolve relative fraction line thickness.** A percentage of the font’s default rule thickness supplies the requested line weight.
355. **Place numerators and denominators about the math axis.** Stacked fractions share the row machinery and handle a missing bar.
356. **Paint fraction rules with formula contents.** Fraction lines use the formula’s scrolling and clipping context.
357. **Paint in-flow math children in block order.** Child backgrounds paint before text so overlapping items do not hide earlier glyphs.
358. **Preserve natural dimensions when decoding SVG images.** The decoder passes optional lengths and the natural ratio to layout before choosing a concrete viewport.
359. **Resolve DOM image dimensions from the available SVG metadata.** The default object size supplies missing dimensions for the image getters.
360. **Fit an embedded SVG viewBox to the requested viewport.** The renderer reuses the SVG aspect-ratio transform when the requested size changes.
361. **Preserve zero natural dimensions for external SVG images.** Layout can stretch the image while canvas still observes the zero source size.
362. **Use optional SVG dimensions for background tiles.** The existing background tiler receives the natural ratio and keeps raster image-set density correction.
363. **Complete outstanding rasterization waits when an SVG is evicted.** A canceled task releases its listeners outside the cache locks, including registrations that race eviction.
364. **Read precomposed operator variants from OpenType MATH.** Font lookups return available glyph sizes and bounds for an operator.
365. **Preserve source offsets in a math glyph substitution.** A substituted single glyph keeps the text slice and its original character mapping.
366. **Select a display-size variant for a large math operator.** A single-glyph operator uses the MATH table of its shaped font, including fallback.
367. **Use the width of the widest non-stretching limit.** Stretchable limit operators use the same target for measurement and placement.
368. **Saturate raster dimensions at the device integer limits.** Extreme cover tiles and border images convert each axis independently before the cache applies its pixmap limit.
369. **Disable painting of an empty SVG viewBox.** Zero-sized viewports skip content conversion while malformed and negative values keep their original handling.
370. **Resolve object-fit from partial natural dimensions.** The default sizing algorithm accounts for width-only, height-only and ratio-only sources.
371. **Paint the external SVG background across its viewport.** The root color fills the viewport before the viewBox transform positions the content.
372. **Transfer a natural block size through the preferred ratio.** A missing inline size can be computed before falling back to the default object size.
373. **Assemble large math operators from OpenType glyph parts.** The assembly checks the connector geometry and bounds the number of repeated parts.
374. **Resolve math operator size limits.** The original glyph supplies the percentage basis for minimum and maximum stretch.
375. **Stretch vertical math operators to their row.** The target uses sibling ascents and descents and respects the operator’s symmetry and size constraints.
376. **Defer line breaks inside avoiding inline boxes.** The line breaker retains an avoided segment until it fits or must be split.
377. **Use Greek uppercasing rules for accents and vowels.** The uppercase pass uses surrounding characters and ICU data for the Greek locale.
378. **Retain word context for rendered text capitalization.** The rendered text query reuses an inline boundary from layout when deciding which character to capitalize.
379. **Reuse intact glyph slices when trimming line ends.** Lines with no removable whitespace keep their original text slice.
380. **Reset trailing whitespace levels before bidi reordering.** Mixed-direction lines split the trailing whitespace from the last text slice when needed.
381. **Exclude retained line-end spaces from justification.** The advance adjustment follows the same boundaries as the count of justification opportunities.
382. **Choose a font for nonbreaking spaces using unicode-range.** No-break spaces retain their own glyph metrics and existing line-break behavior.
383. **Connect the motion path preference to Stylo.** The existing offset properties use one opt-in switch in Servo.
384. **Position and rotate boxes along paths.** The offset distance, anchor and tangent contribute to the same transform used for painting and CSS geometry.
385. **Resolve ray lengths and starting positions.** The containing block supplies the reference sides and corners.
386. **Share basic shapes with motion paths.** Use the existing CSS shape resolution for paths, polygons and ellipses.
387. **Follow rounded edges and inset paths.** Resolve inset offsets and normalize corner radii before traversing the outline.
388. **Expose motion paths in experimental builds.** The default shell preference remains off.
389. **Reuse one idle database reader for read-only batches.** The cache retains a connection without a live transaction. Concurrent readers still open their own connections.
390. **Resolve grid track flags while computing item indices.** Fold the aspect ratio and baseline checks into the existing item traversal and share index resolution with grid lanes.
391. **Paint Canvas 2D shadows from the source alpha in bitmap space.** Use the source alpha and the bitmap shadow offset before painting the foreground. See the [shadow checks](bench/canvas-shadows.html) and [stress test](bench/canvas-shadow-stress.html).
392. **Composite bounded Canvas patterns after applying source alpha.** Preserve transparent samples beyond a bounded pattern when applying the composite operator. The [pattern](bench/canvas-pattern.html) and [alpha](bench/canvas-pattern-alpha.html) checks cover those edges.
393. **Match and invalidate nth-child and nth-last-child with selector lists.** Use Stylo dependency flags to refresh affected siblings. The [index checks](bench/nth-of.html) include a [mutation workload](bench/nth-of-mutations.html).
394. **Restyle descendant subjects after sibling changes in DOM and shadow trees.** Recheck descendants when a sibling changes in the [document](bench/sibling-subtrees.html) or [shadow tree](bench/sibling-shadow-roots.html).
395. **Round inline SVG viewports to the nearest device pixel.** Match the rasterizer’s viewport rounding so fractional boxes avoid a second scaling step.
396. **Respect definite stretch sizes when sizing grid items.** Let a definite grid size take precedence over an authored aspect ratio. Keep the ratio when it determines a missing dimension.
397. **Resolve replacement ratios in the replaced content sizing path.** Let a natural ratio override the fallback in `aspect-ratio: auto <ratio>`. Remove the duplicate stretch checks in the grid adapter.
398. **Reuse deferred inline segments between wrapping decisions.** Keep the emptied buffers for later spans and track how many entries still contain uncommitted segments.
399. **Add inter-script spacing to inline text.** Use Stylo’s experimental text-autospace property and Unicode character properties to determine eligible character boundaries across inline boxes.
400. **Resolve transform lengths and origins against the selected box.** Account for the content box offset when positioning a transform relative to the border box.
401. **Set the SVG transform origin in the user agent sheet.** Use the SVG origin for graphics and nested viewports. Retain the CSS initial value on outer roots and roots inside foreignObject.
402. **Resolve SVG transforms using the geometry of the selected box.** Compute reference boxes for basic shapes in usvg before applying the origin and transform. Groups, text, images and `use` still resolve against the view box.
403. **Transfer computed transform properties when serializing SVG.** Preserve styles from the containing document when rendering a detached SVG image.
404. **Pass CSS transforms to the SVG renderer as matrices.** Keep the SVG attribute syntax intact when there is no overriding CSS transform.
405. **Resolve replaced item block constraints during grid measurement.** Apply the existing minimum and maximum size resolver before transferring the size through the item’s ratio.
406. **Treat vertically combined text as upright for text spacing.** Use the computed writing mode and text-combine-upright value at spacing boundaries.
407. **Use the specified geometry box for CSS clips.** Resolve fill-box to the content edge and stroke-box and view-box to the border edge for elements with CSS layout boxes.
408. **Share corner calculations for inner clip edges.** Use the same border and padding adjustments for rounded content and padding clips.
409. **Resolve inset shapes inside the clip reference box.** Use the shared inset geometry helper for offsets and corner radii at the selected edge.
410. **Measure the preferred width of a math glyph.** Use the unextended source glyph as a fallback when no MATH table is present.
411. **Measure and place radical signs.** Select a glyph for the radicand height and include its advance in the preferred width.
412. **Reserve a sign for an empty square root.** Construct the radical geometry even when the anonymous radicand has no children.
413. **Paint the radical and its overbar from layout metrics.** Reuse glyph placement and rule geometry for square roots and indexed roots.
414. **Skip unused formula paint geometry.** Collect paint data only for formulas that have graphical items.
415. **Implement SVG length values and unit conversions.** Parse and serialize length units, preserving the distinction between CSS units and legacy numeric SVG unit codes.
416. **Connect animated SVG lengths to their owner elements.** Create reflected objects on demand and resolve percentage lengths against their current viewport.
417. **Expose shape lengths on SVG geometry elements.** Route the shape attributes through the shared live length implementation.
418. **Expose SVG lengths on gradients and patterns.** Use the appropriate axis and default value for each paint server coordinate.
419. **Construct SVG points, matrices and rectangles.** Reuse the existing geometry objects for the SVG root factories.
420. **Clear the selection from SVG roots.** Expose the SVG deselection method through the existing document selection.
421. **Scope SVG root ID lookups to descendants.** Handle duplicate IDs and detached subtrees without returning a match from outside the queried root.
422. **Expose the containing SVG viewport element.** Walk to the nearest ancestor that establishes an SVG viewport.
423. **Reflect SVG class names through a live animated string.** Route base value changes through the regular attribute setter and retain object identity.
424. **Expose animated href strings on SVG elements.** Preserve the namespace when changing an existing legacy XLink reference.
425. **Expose SVG anchor link properties.** Use the shared animated string implementation on SVG links.
426. **Use XLink references when unprefixed href is absent.** Share the same lookup and precedence for links and the reflected `href`. `use` still resolves only the unprefixed attribute.
427. **Provide DOM interfaces for descriptive SVG elements.** Construct the dedicated title, description and metadata element types.
428. **Expose the SVG switch element interface.** Use the SVG graphics element inheritance chain for switch.
429. **Reflect the dimensions of SVG foreignObject.** Expose x, y, width and height through the existing animated length machinery.
430. **Expose live SVG conditional processing lists.** Synchronize the string lists for requiredExtensions and systemLanguage with their attributes and preserve entries supplied by script.
431. **Replace the most recent matching history diff.** Search from the active end of the past and future history lists when replacing an entry.
432. **Share history update steps with fragment navigation.** Reuse URL, state, and popstate handling for same-document changes.
433. **Support null defaults on optional WebIDL enum arguments.** Distinguish an explicit null from an omitted default in generated bindings and their test interface.
434. **Expose same-origin Navigation API history entries.** Keep entry identity and state in sync with the document’s session history and expose the active entry.
435. **Dispatch navigation events before history changes.** Expose the destination and cancellation signal and leave the history intact when the event is canceled.
436. **Handle navigation observers during document changes.** Notify existing observers and abort superseded events without creating Navigation objects for an unobserved load.
437. **Preserve the initiating element on navigation.** Retain the source for eligible element navigations and check the initiator before exposing it.
438. **Distinguish empty input patterns from absent patterns.** Validate the empty string as a pattern when the attribute is present.
439. **Use linear matching for compatible repeated input groups.** Check JavaScript syntax first. Use the existing regex library only for the shared ASCII grammar and leave other patterns to SpiderMonkey.
440. **Measure glyph ink relative to the math baseline.** Collect ink bounds from the glyph selected for layout.
441. **Use ink bounds when positioning fraction children.** Measure the visible numerator and denominator separately from the CSS line box.
442. **Center math limits and fraction contents.** Keep the formula centered within the space reserved by the layout.
443. **Give the prescript marker an empty row.** Prevent the marker from contributing the metrics of an ordinary line of text.
444. **Use visible ink when placing math scripts.** Calculate the clearance between scripts from the ink of their contents.
445. **Clear the radicand ink with the radical rule.** Retain the CSS line metrics for the outer box.
446. **Size stretchy operators against visible math ink.** Use the row’s ink extents when measuring the target.
447. **Position limits relative to glyph ink.** Use visible edges when computing gaps above and below the operator.
448. **Resolve the form of embellished MathML operators.** Let the surrounding row determine how the core operator uses the dictionary for spacing, limits and stretching.
449. **Read the italic correction of a selected math glyph.** Use the selected variant when consulting the font’s MATH table.
450. **Apply the base glyph’s italic correction to scripts.** Adjust script offsets and the space needed around a large operator.
451. **Apply opposite italic offsets to upper and lower limits.** Measure the resulting inline extents before centering the operator.
452. **Measure the preferred width of stretchy operators.** Obtain the source glyph and direction from the shaped operator once.
453. **Resolve the generic math font family.** Reuse the system font family index for the experimental math family.
454. **Recognize the math family in legacy font attributes.** Respect the same preference as the CSS parser.
455. **Use the document encoding for base URLs.** Resolve the base through the document URL parser.
456. **Resolve legacy background attributes using the document encoding.** Share the encoding-aware URL path for HTML background hints.
457. **Expose URL reflection for object data and embed src.** Reuse the URL getter and setter macros with custom element reactions.
458. **Reflect link ping lists without normalizing their text.** Keep whitespace and relative URLs intact on anchors and image map areas.
459. **Round rendered image dimensions to CSS pixels.** Use the existing nearest-pixel conversion for image and image input dimensions.
460. **Use the CSS medium font size for external SVG images.** Configure the image parser’s initial size before resolving font-relative lengths.
461. **Use the selected image-set candidate in generated content.** Share Stylo’s image selection with list markers and apply density correction to raster images.
462. **Rebuild text segments when automatic spacing changes.** Mark the inline boxes for reconstruction when spacing or vertical text combination changes.
463. **Refresh text segments when line breaking changes.** Recompute segment boundaries when the line-break policy changes dynamically.
464. **Propagate flex item baselines from the content box.** Include the final block offset when exposing a child baseline to its container.
465. **Choose flex baselines in visual line order.** Use the lines at the flow edges when wrapping is reversed.
466. **Exclude auto cross margins from baseline alignment.** Let margin distribution take precedence over joining an alignment group. The patch removes upstream's `TODO: check inline-axis is parallel to main axis, check no auto cross margins` and does only the second half, so the axis check is [still to do](#upstream-comments-that-stages-466-520-and-522-remove).
467. **Measure flex baselines from the correct cross edge.** Convert the item’s block-relative distance to the container’s cross direction.
468. **Align first and last flex baseline groups separately.** Calculate the extent of each group and keep its baseline relative to the line.
469. **Expose Navigation API navigate and reload methods.** Keep method promises and the supplied info value alive until the matching navigation commits or fails. The `state` option reaches a new document only with `navigatestate`, and then only without platform objects. [What is still missing](notes/navigation-api.md#what-is-still-missing) lists the limits of stages 469 to 484.
470. **Handle intercepted navigations in the active document.** Use the shared URL and history steps for commits and wait for interception handlers.
471. **Expose the active navigation transition.** Complete the matching transition without clearing a replacement started by a success or error handler.
472. **Scroll intercepted navigations to their fragment.** Use the document’s indicated part for both automatic scrolling and explicit scroll requests.
473. **Reset focus after intercepted navigation.** Use the focus sequence to detect handler changes even if focus returns to the original element.
474. **Resolve Navigation API traversal targets.** Map same-document history entries to joint history steps and settle traversal promises. Entries in other documents need stage 642. A document that the session history dropped for length returns with one entry and a new key ([limits](notes/navigation-api.md#what-is-still-missing)).
475. **Parse history state URLs using the document encoding.** Keep the current URL for an empty argument.
476. **Convert negative history offsets without negation.** Use the unsigned magnitude for backward traversal, including the smallest signed offset.
477. **Restore scroll positions on same-document traversal.** Respect the entry’s scroll restoration mode and saved offset before falling back to fragment scrolling.
478. **Observe classic history traversal through the Navigation API.** Account for joint history offsets when dispatching traversal events for script-driven history changes. Traversals from the browser's buttons or another frame fire no `navigate` event until `observedtraversals`, and that event cannot be cancelled ([limits](notes/navigation-api.md#what-is-still-missing)).
479. **Normalize form data while encoding the submission.** Leave the original entry list intact for consumers of the navigation event.
480. **Pass form submissions to navigation observers.** Carry the originating form controls and submission data through the appropriate navigation steps.
481. **Preserve automatic history handling for links.** Let navigation decide whether an existing target should replace its entry.
482. **Distinguish declarative reloads from redirects.** Keep a timer with no redirect target tied to its original page when the active URL changes. Only `content="0"` counts here. `refreshreload` adds `0;` and `0; url=`, and a refresh to the page's own address stays a `replace` ([limits](notes/navigation-api.md#what-is-still-missing)).
483. **Expose the source and destination of navigation activation.** Keep the activation’s original entry available even if script replaces it before first reading navigation.
484. **Retain the same-origin history prefix on document changes.** Carry eligible earlier entries into the new document and stop at the origin boundary. This stage lists them in `entries()`. Navigating to them needs the joint history lookup added in stage 642. Entries after the current one are lost with a document that was dropped for length ([limits](notes/navigation-api.md#what-is-still-missing)).
485. **Resolve flex cross sizes in the item’s writing mode.** Use the corresponding logical axis for each child when resolving cross constraints.
486. **Synthesize a central baseline for vertical flex lines.** Use the middle of the box when the child has no matching central baseline.
487. **Use the originating box as a pseudo-element’s implicit anchor.** Resolve the default anchor for a pseudo-element against its [originating box](bench/pseudo-anchor.html).
488. **Apply inherited clips to the output of filtered groups.** Keep the [inherited clip](bench/filter-clipping.html) outside the filter so input pixels can contribute to the visible result. The stage is named `filteroutsets`, but it changes only where the clip applies.
489. **Propagate grid-item breaks from outer rows to the column flow.** Pass [outer grid row breaks](bench/grid-outer-breaks.html) to the enclosing fragmentation context.
490. **Continue visible overflow independently of later siblings across column breaks.** Allow [overflow in a parallel flow](bench/parallel-flow.html) to continue when following content advances to another column.
491. **Restrict structural selector invalidation to affected subjects.** Narrow dependency checks and restyle the affected subjects. The [benchmark](bench/sibling-restyle.md) checks output before timing. Its `all-desc` case uses `div:nth-child(n)`, which matches every index and so records no dependency from this stage on: that time is the cost of skipping a selector that cannot change. The `quarter-desc` case measures the narrower restyle.
492. **Use the computed line gap for MathML baselines.** Align the math strut with the same optional gap used by normal line height.
493. **Carry same-origin initial history through document replacement.** Keep exposed entries when the initial blank document is replaced without sharing them across origins.
494. **Dispatch navigation for inline frame documents.** Apply replacement rules to srcdoc loads and recheck the frame after running navigation handlers.
495. **Replace the sole initial blank entry on history updates.** Use the document’s initial state even if an earlier history update changed the displayed URL.
496. **Cancel pending navigation when a child frame is removed.** Notify the constellation before callbacks can reconnect the frame and settle outstanding navigation promises.
497. **Keep the original navigation timing type.** Report the load that created the document independently of subsequent same-document traversals.
498. **Preserve exception details on navigation errors.** Reuse the script error report to populate the navigation error event. The change is in the shared error report, so `reportError()` and everything else that reads the report show the exception name too.
499. **Use replacement semantics for JavaScript URL loads.** Keep the active entry in place when a JavaScript navigation replaces its document.
500. **Retain the document URL for deferred navigation errors.** Fall back to the active URL for asynchronous aborts without a scripted caller.
501. **Partition embedded image lookups by request destination.** Keep pending, successful and failed object loads distinct from ordinary image requests to the same URL.
502. **Load raster image resources for object elements.** Use document fetch with the object destination and validate the response before decoding. Preserve fallback content on failure. Every `data` URL is now fetched, so an object that is not a raster image makes a request and fires `error`.
503. **Load raster image resources for embed elements.** Reuse the embedded image request state and ignore stale callbacks after a source change.
504. **Update rendered embed elements after reflow.** Track connected elements and respond to visibility changes without forcing a style flush during setup.
505. **Honor named views in external SVG images.** Carry the fragment through image decoding and select a matching view in the parsed SVG.
506. **Use the embedding viewport for SVG view selection.** Use the default object size when the document supplies no dimensions.
507. **Compose explicit SVG view transforms.** Resolve the fragment transform in view coordinates before the final viewport fit.
508. **Count visible lines in a clamped inline formatting context.** Stop producing lines at the requested limit while excluding phantom lines.
509. **Make room for the block ellipsis on the last visible line.** Use the existing text shaping and placement logic for the anonymous marker.
510. **Connect line clamping to Servo’s experimental preferences.** Enable Stylo’s line clamp values for the experimental configuration.
511. **Wait for navigation precommit handlers before updating history.** Resume the pending history operation only after the handler promises settle.
512. **Abort interrupted navigation on a JavaScript URL load.** Use the existing cancellation path even though the new URL does not dispatch a navigate event.
513. **Disambiguate automatic durations in the animation shorthand.** Use the same feature gate when parsing and serializing durations and preserve an animation named auto. Servo accepts `animation-duration: auto` in every build, with no preference.
514. **Restrict animation duration declarations to style rules.** Apply Stylo’s rule type check when parsing keyframe declarations.
515. **Relate constructed timelines to the document clock.** Offset the document time sample by each timeline’s origin.
516. **Update animation timeline time with each rendering sample.** Share the frame’s timestamp across time queries during an update.
517. **Expose unresolved duration on document timelines.** Return the nullable duration defined for timelines without a fixed end.
518. **Retain the animation identifier and supplied timeline.** Root the supplied timeline while reading script-controlled keyframe options.
519. **Validate effect timing through the existing timing update path.** Use the same defaults, easing parser and range checks during construction and updates.
520. **Calculate active duration and effect end time.** Handle zero durations and iteration counts before multiplying by an infinite value. The rewritten `GetComputedTiming` [loses upstream's quoted specification text](#upstream-comments-that-stages-466-520-and-522-remove).
521. **Preserve nullable WebIDL union elements in native sequences.** Wrap the element type before constructing the native sequence type.
522. **Read and replace effect keyframes.** Use the existing CSS parsing machinery and distribute missing offsets when exposing the frames. The rewritten keyframe code [loses upstream's numbered specification steps](#upstream-comments-that-stages-466-520-and-522-remove).
523. **Connect keyframe effects to targets and pseudo-elements.** Validate pseudo selectors when constructing or retargeting an effect.
524. **Expose effect and iteration composite operations.** Retain the selected compositing modes across effect updates.
525. **Copy keyframe effect timing and declarations.** Preserve specified CSS values when constructing an effect from an existing one.
526. **Maintain the association between an animation and its effect.** Detach the prior animation before assigning a shared effect to a new owner.
527. **Associate the reflected document with its default timeline.** Use document activity to determine whether a timeline can supply a sample.
528. **Resolve animation time from start and hold times.** Account for inactive timelines and playback direction during seeks.
529. **Calculate effect phase and iteration progress.** Apply fill, direction and endpoint rules when computing the active time.
530. **Track object image visibility alongside embed elements.** Use the post-layout update path for both elements so hidden objects retain their fallback behavior.
531. **Resolve math font size on offscreen canvases.** Use the unchanged inherited size when there is no change in math depth. This avoids treating the math keyword as an absolute font size.
532. **Keep anonymous form control contents independent of outer line limits.** Exclude fieldsets, native controls and single-line inputs from the inline limit.
533. **Ignore trailing phantom lines when deciding whether to truncate.** Treat a forced break with only phantom lines remaining as the final break.
534. **Respect the legacy line clamp declaration in the cascade.** Keep the distinction between the two spellings so a legacy declaration can clear a standard clamp on an ordinary block.
535. **Run play and pause tasks on the animation timeline.** Schedule pending tasks on animation ticks and update start and hold times at the ready sample.
536. **Preserve the current animation sample across rate changes.** Track pending playback rates and apply them at the corresponding ready time.
537. **Keep ready and finished promises in sync with play state.** Retain promise identity until the corresponding state transition and store the new state before invoking callbacks.
538. **Expose playback event timing to script.** Construct playback events with current and timeline times using the existing event bindings.
539. **Queue finish and cancel events for playback updates.** Use the sampled timeline time when collecting events for delivery.
540. **Collect current animations for documents and elements.** Maintain target registrations and sort query results in composite order.
541. **Match CSS animations in reverse name order.** Consume each existing animation at most once when replacing a list containing duplicate names. Cancel animations left unmatched, including those whose `@keyframes` rule is gone, and keep the rest in declaration order. This applies to all content.
542. **Preserve script identity across CSS animation updates.** Keep a lazily assigned identifier and expose the easing used for sampling.
543. **Expose live CSS animations and transitions to script.** Create DOM objects when queried and keep the existing style-driven effects synchronized with them.
544. **Parse string offsets with CSS numeric syntax.** Use the numeric parser for offsets and reject invalid strings before replacing keyframes.
545. **Validate pseudo-element targets independently of rendering.** Use the pseudo-selector grammar to check targets even when they have no generated box.
546. **Send pagehide before replacing the active document.** Dispatch the event against the outgoing document while its realm is still available.
547. **Distinguish a new history navigation from an old pending load.** Carry the request sequence through callbacks so an older response cannot supersede a new navigation.
548. **Refresh destination state when an intercepted navigation redirects.** Use the redirected entry state for the destination exposed to script.
549. **Discard forward history consistently after a new entry.** Use a shared truncation path for same-document pushes and new documents.
550. **Notify affected frames when forward entries are discarded.** Queue disposal events after updating each frame’s exposed entries.
551. **Respect script scrolls made during history traversal.** Check the viewport scroll generation before applying a pending restoration.
552. **Synchronize script playback changes with style effects.** Propagate seeks and pause changes while retaining the original style effect.
553. **Return computed values for CSS-generated keyframes.** This stage stores the parsed easing and serializes it on read. Stages 555 and 556 expose the computed declarations for style effects. Script effects keep their authored keyframes.
554. **Sample script effects into the existing animation cascade.** Apply interpolated properties to the registered target and remove prior samples when the effect stops applying.
555. **Expose the computed endpoints of CSS transitions.** Retain both endpoint values for keyframe queries.
556. **Refresh CSS keyframes after pending style changes.** Synchronize style before reading keyframe rules from script.
557. **Maintain composite order when script replaces a style effect.** Use the effect’s source for its declarations while retaining the original animation class for sorting.
558. **Expose starting style rules in the CSS object model.** Connect nested rule lists, serialization and mutation to the existing grouping rule machinery.
559. **Compute starting styles when a box first renders.** Use the previous rendering state to decide when starting declarations participate in style calculation.
560. **Resolve starting styles for generated pseudo-elements.** Inherit from the originating element’s new primary style when resolving the starting style of a new pseudo-element.
561. **Enable starting styles in the experimental configuration.** Use the existing preference so ordinary builds keep their current default.
562. **Resolve the root line strut after shaping ordinary text.** Look up the root font early only when text autospace needs its advance during segmentation.
563. **Schedule animation work on otherwise idle frames.** Check tracked effects and pending events in the existing frame scheduling path without changing its cadence.
564. **Apply line limits to button content.** Reuse the distinction between compressible controls and buttons when checking the line limit.
565. **Report missing structured clone objects as read failures.** Reject missing object tables, absent entries and invalid indices through the existing clone error path.
566. **Keep serialized platform objects with classic history entries.** Retain the object tables on the document and read a fresh copy on each traversal. Plain JavaScript state continues to use the resource thread.
567. **Keep script timing changes on CSS effects.** Apply timing specified by updateTiming when the CSS animation is restyled.
568. **Resolve pending styles before reading CSS animation state.** Include ancestors of the active document when a child frame still needs a style update.
569. **Preserve playback decisions made through the animation API.** Distinguish the CSS play state from a pause or play requested by script.
570. **Keep the association of a canceled CSS animation.** Remember cancellation while the same animation name continues to apply.
571. **Limit animation restyles to changed and running effects.** Skip clean idle and filling effects while still delivering their final sample.
572. **Preserve the identity of a finished CSS animation.** Keep a filling animation available to script while it still contributes style.
573. **Release unused animation targets.** Keep nodes alive while an animation or its pending events need the target.
574. **Expose paused CSS samples at a consistent precision.** Use the same clock resolution for hold times and sampled positions.
575. **Share pending style updates across playback queries.** Include ancestor layout when a frame can be affected by its parent.
576. **Use animation clock precision for cancellation events.** Convert the sampled elapsed time to seconds when constructing the event.
577. **Sort style animations and events in composite order.** Share the order of effects on elements and pseudo-elements with the event queue.
578. **Remove superseded animations on monotonic timelines.** Check every affected property before removing a finished effect and preserve persisted effects.
579. **Limit replacement checks to affected targets.** Refresh logical property context after a restyle and reuse it between samples.
580. **Commit animated values to inline style.** Resolve the effect stack through the committing animation before writing the properties it affects.
581. **Order disassociated effects with script animations.** Assign a sequence number when an animation leaves its CSS owner.
582. **Queue CSS events when playback crosses interval boundaries.** Compare the previous and current phases, including when seeking across an interval.
583. **Keep script sampling out of the CSS animation scan.** Avoid visiting script effects a second time during the same update.
584. **Accept CSS time values in animation setters.** Convert numeric time units to milliseconds and reject incompatible dimensions.
585. **Use the current frame timestamp for playback requested in its callback.** Carry that time into the pending play task and discard it on a timeline change.
586. **Recognize animation listeners on the event path.** Include supported legacy event names when checking for observers.
587. **Honor preferences on dictionary members.** Skip a disabled member before attempting to read its property.
588. **Expose CSS animation objects to event observers.** Create an observable animation identity when a listener first needs one.
589. **Read and update CSS keyframe selectors.** Use the keyframe parser and serialize the current selector.
590. **Forward assignments to the keyframe style object.** Keep the live declaration object and forward changes to its CSS text.
591. **Provide indexed access to keyframe rules.** Reuse the selector search and the same rule wrapper for indexed lookups.
592. **Retain the grouping rule for each CSS rule.** Track the parent without requiring an earlier script lookup.
593. **Delay navigation response delivery until the body starts.** For a navigation created by another document, hold only the headers until a nonempty chunk or completion.
594. **Avoid recursive frame navigation.** Compare the destination against ancestor document URLs including frames with an initial blank document.
595. **Refresh live CSS rule lists after stylesheet replacement.** Keep the list object while replacing its rules.
596. **Detach a removed grouping rule without losing its children.** Retain each child’s link to the removed group while clearing the link to the previous parent.
597. **Track time for each outer SVG fragment.** Share a clock among nested SVG elements and support pausing, resuming and seeking.
598. **Resolve targets for SVG animation elements.** Prefer a local reference when specified and otherwise target the parent, without starting external requests.
599. **Parse SVG animation intervals.** Read clock values, begin and end lists, repeat limits and fill behavior for declarative animations.
600. **Sample animated SVG lengths.** Keep the underlying length available to script and clear stale samples when effects change.
601. **Compose SVG length animations.** Account for the underlying length when interpolating to a destination or adding an offset.
602. **Interpolate between SVG keyframes.** Apply key times, spacing and spline easing when selecting the current pair of values.
603. **Paint sampled SVG presentation lengths.** Use the sampled values when serializing for paint and retain the original DOM attributes.
604. **Advance SVG animations with rendering updates.** Use the document clock for running fragments and stop requesting frames when there is no active work.
605. **Reject negative SVG dimensions and radii.** Keep signed coordinates and unitless user lengths valid when parsing presentation attributes.
606. **Validate SVG viewport dimensions.** Parse width and height with the existing nonnegative length and percentage parser.
607. **Use inherited font metrics for SVG lengths.** Apply the font size presentation attribute on shapes as well as text.
608. **Interpolate lengths in SVG user units.** Resolve relative lengths against the target viewport when an animation mixes units.
609. **Collect SVG presentation hints in attribute order.** Visit existing attribute storage once during layout without constructing DOM attribute objects.
610. **Restrict SVG hints to applicable elements.** Distinguish geometry from similarly named attributes and keep animation fill behavior separate from paint.
611. **Parse SVG text presentation hints through Stylo.** Use the property parser for enabled text properties, aliases and shorthands.
612. **Pass SVG paint attributes to style resolution.** Include paint, interpolation and rendering properties in the presentation hint pass.
613. **Resolve SVG presentation attributes that contain URLs.** Use the same document URL and property checks as CSS declarations.
614. **Apply SVG transforms to CSS layout boxes.** Convert SVG transform lists, including rotations with a center, to a CSS presentation hint.
615. **Expose conditional attributes on SVG animations.** Keep the SVG string lists synchronized with changes to their attributes.
616. **Record script-created SVG animation intervals.** Combine begin and end requests with declarative timing without rewriting the source attributes.
617. **Handle backward seeks across SVG animation intervals.** Discard instance times when rewinding across an interval boundary and preserve them within an interval.
618. **Pace SVG keyframes by distance.** Compute distances in user units and ignore key times in paced mode.
619. **Honor conditional SVG animation targets.** Reevaluate whether the effect applies after a change to the relevant conditions.
620. **Switch discrete destination values at the sample boundary.** Keep the underlying value during the initial part of a discrete to-animation.
621. **Apply SVG set elements as constant values.** Use only the destination value and bypass interpolation and additive composition.
622. **Register SVG animation event handlers.** Map timing attributes to begin, repeat and end events.
623. **Expose SVG timing events to script.** Provide the associated window and repeat count using the existing event infrastructure.
624. **Dispatch SVG timing events on seeks.** Compare intervals before and after a seek and queue the resulting boundary events.
625. **Queue SVG timing events during playback.** Advance event state on frame ticks even for animations with no sampled geometry.
626. **Process timing changes on a paused SVG fragment.** Update the event queue after script inserts a begin or end time.
627. **Skip allocation for unobserved timing events.** Check the event path before creating a time event.
628. **Share SVG shape queries.** Use the same geometry for rectangles, ellipses and paths across length and position queries.
629. **Compute SVG bounding boxes in the requested space.** Transform shape geometry before taking extents, including the curved edges of ellipses.
630. **Include embedded SVG content in bounding boxes.** Use the viewport rectangle for images and foreign objects.
631. **Collect bounds from SVG container descendants.** Walk contributing children and keep direct queries on non-rendered elements separate.
632. **Accumulate transforms for SVG bounds.** Map descendant user coordinates into the queried container.
633. **Use current length samples for SVG geometry.** Substitute animated coordinates in geometry queries without changing the base values.
634. **Measure local SVG use references.** Resolve local shape targets and apply the instance offset before collecting their bounds.
635. **Preserve the endpoint of a seek.** Reuse the requested offset when checking whether playback has reached its finish time.
636. **Normalize zero in animation timing results.** Avoid exposing negative zero from a reversed playback rate.
637. **Dispatch transitionrun before boundary events.** Preserve the pending run event when a seek or finish precedes the first sample.
638. **Retain fractional SVG viewport sizes through rasterization.** Separate the requested viewport from the integer pixel buffer and key the rasterization request by both.
639. **Reactivate the destination document on traversal.** Restore the selected document and its navigation state when a history step crosses a document boundary.
640. **Refresh the forward history of other documents.** Rebuild visible entries as the joint history changes and discard obsolete forward entries.
641. **Sequence traversals across document boundaries.** Resolve pending steps against the selected entry before dispatching the next traversal.
642. **Resolve navigation targets against joint history.** Map the requested entry to its joint history step, including intervening subframe entries.
643. **Track API traversals into another document.** Associate the traversal request with the destination entry and propagate the result to the initiating document.
644. **Split editable blocks according to their CSS layout.** Treat a paragraph container with block display as a candidate even when its tag is normally inline.
645. **Keep paragraph insertion inside the editing host.** Provide an initial paragraph when there is no enclosing block to split.
646. **Limit paragraph boundary searches to the editing host.** Keep neighboring content outside the host out of the new paragraph.
647. **Check HTML insertion commands without regard to case.** Use the same ASCII comparison for the trusted input check and command dispatch.
648. **Insert contextual HTML fragments in editable content.** Use the existing range and fragment parsing operations for the insertHTML command.
649. **Split inline wrappers around inserted blocks.** Preserve inline formatting on both sides of the insertion point.
650. **Retain the caret after an inserted text run.** Place the selection at the end of text inserted by a fragment.
651. **Convert fragments for plaintext editing hosts.** Use rendered text and line breaks while preserving the host’s whitespace conventions.
652. **Split insertion containers at block boundaries.** Move the insertion point out of existing inline content before inserting a paragraph.
653. **Retain script-canceled transitions in the idle state.** Preserve CSS ownership until the transition is no longer associated with its element.
654. **Restart a canceled transition on playback.** Distinguish the initial run event from the one required by replay.
655. **Write typed SVG values to their original attributes.** Retain the case-sensitive SVG attribute name when a reflected value changes.
656. **Reflect SVG enumerations through live objects.** Share keyword tables and keep base and animated enumeration values separate.
657. **Expose mask and clip path coordinate systems.** Reflect unit selectors and mask geometry through their SVG interfaces.
658. **Expose SVG text path attributes.** Reflect placement and referenced geometry using the existing SVG length and enumeration types.
659. **Implement marker orientation and sizing.** Provide the reflected marker dimensions, coordinate system and orientation operations.
660. **Represent SVG angles with explicit units.** Parse and serialize angle values and convert between supported units.
661. **Reflect SVG filter coordinates.** Expose the filter region and the coordinate systems for filter primitives.
662. **Map legacy WebKit boxes to flex layout.** Enable the existing display keywords in the experimental profile and map them to Servo flex containers.
663. **Keep clamped vertical boxes in block flow.** Use the specified display value when identifying a legacy line clamp.
664. **Honor legacy box orientation and direction.** Map the two legacy axes to the corresponding flex direction.
665. **Resolve legacy box alignment.** Use legacy packing and alignment on the main and cross axes of the flex container.
666. **Distinguish responses that create no document.** End provisional work for responses such as no-content results while preserving the active document.
667. **Keep pending navigation state for non-document responses.** Retain the event and abort signal until a later navigation supersedes them.
668. **Share filter primitive attributes.** Use a common implementation for the filter primitive region and result name.
669. **Expose SVG color matrix attributes.** Reflect the input, operation and values through the color matrix interface.
670. **Represent SVG composite operations.** Provide animated inputs and coefficients for the composite filter primitive.
671. **Expose displacement map channel selection.** Share the SVG enumeration machinery for horizontal and vertical channel selectors.
672. **Reflect morphology parameters.** Represent the operator and the two radii for the morphology filter.
673. **Expose convolution parameters.** Use the SVG numeric types for the kernel, target and edge settings.
674. **Expose noise filter parameters.** Reflect base frequency, octaves, seed and tile settings on turbulence elements.
675. **Share component transfer functions.** Use a common implementation for the four channel elements and their transfer parameters.
676. **Expose the remaining filter subregion interfaces.** Share primitive attributes across the flood, merge and related elements.
677. **Sample a paused animation when assigning its start time.** Recompute the need for animation ticks after sampling the new time.
678. **Enforce the SVG transform attribute grammar.** Reject CSS units that cannot appear in an SVG transform list.
679. **Recognize SVG transform attribute aliases.** Keep gradientTransform and patternTransform case-sensitive.
680. **Require a fresh embedder decision after navigation changes.** Associate outstanding approval replies with the requests that produced them.
681. **Exclude replaced animation properties from native sampling.** Respect keyframes supplied by script when determining which CSS properties still need native updates.
682. **Resolve zero-duration animation boundaries.** Use the current iteration and direction to select the sample at a timing boundary.
683. **Navigate iframe fragments within the current document.** Use the same-document path for applicable changes to an iframe source.
684. **Preserve the initial iframe URL.** Apply the query and fragment before exposing a blank document and dispatching its initial load event.
685. **Discard stale navigation approvals.** Release pending requests when a pipeline exits and ignore replies for frames that have been replaced.
686. **Stabilize frozen animation endpoints.** Avoid losing the final sample when subtraction rounds the elapsed time just short of the endpoint.
687. **Resolve SVG timing references within their fragment.** Use the appropriate SVG fragment when looking up an animation source by ID.
688. **Schedule SVG animations from DOM events.** Associate event conditions with local sources and update the interval when an event fires.
689. **Resolve SVG repeat conditions.** Check the requested repeat number against completed simple durations.
690. **Parse event offsets and escaped SVG IDs.** Keep escaped separators in source names and parse signed offsets separately.
691. **Exercise Web Animations in experimental builds.** Enable the Web Animations API for the experimental profile used by WPT.
692. **Expose text box trimming in experimental builds.** Connect Servo's experimental preference to Stylo's text box properties.
693. **Trim the first and last formatted lines.** Measure the requested line edges using the font metrics and include cap height when the font supplies it.
694. **Use ideographic ink baselines for text box edges.** Read the font's ink baselines and fall back to the corresponding ideographic baselines.
695. **Stop an editing paragraph at a block sibling.** Keep a phrasing element with block display in its own paragraph.
696. **Resolve declarative and dynamic SVG instance times.** Apply interval selection rules to both timing offsets and times inserted by script.
697. **Resolve dependent SVG animation intervals.** Follow begin and end references between animations without recursing indefinitely on cycles.
698. **Invalidate SVG timing dependencies when references change.** Refresh affected intervals on the next sample after timing conditions or their targets change.
699. **Resolve pending timing changes before getStartTime.** Update the root's syncbase intervals at the current animation time before returning a start time.
700. **Validate resolved SVG clock values.** Check the results of offset and repeat calculations before using them as interval bounds.
701. **Keep effects that temporarily hide their own box.** Use the underlying display value to distinguish an animated box from a descendant hidden by an ancestor.
702. **Handle discrete display changes during playback.** Retain the visible value during the active part of an entry or exit effect and update boxes after a seek.
703. **Enable animated display in experimental builds.** Activate the display animation preference for the experimental WPT configuration.
704. **Resolve missing endpoints during a transition reversal.** Include underlying values when the replacement effect omits a property.
705. **Use eased progress when shortening reversed transitions.** Derive the shortening factor and sampled property value from the same easing calculation.
706. **Hold an interrupted pending play at its initial time.** Preserve the start position when a pause replaces a pending play before its first sample.
707. **Translate captured ready times between timelines.** Convert a pending operation's stored ready time when the active timeline changes.
708. **Include temporary opacity effects in style updates.** Account for opacity changes from starting styles and keyframes when comparing the final styles.
709. **Queue classic history traversal requests.** Run pending history steps in order so that traversal events observe the correct active entry.
710. **Preserve the nested document's page showing state.** Check whether the frame was showing before unloading it changes that state.
711. **Apply SVG animation overrides in the cascade.** Keep animation declarations separate from author style attributes and leave their contents intact.
712. **Share key times and easing across SVG animation values.** Select the current interval and apply its spline consistently for each typed value.
713. **Compute paced timing from successive distances.** Use the cumulative distance between values to allocate each segment's share of the duration.
714. **Sample animated SVG opacity properties.** Parse and interpolate opacity values and release the override when the effect stops contributing.
715. **Interpolate SVG solid paint colors.** Leave currentColor resolution to the target's style and avoid accessing paint servers while sampling.
716. **Refresh the sampled style after a scripted SVG seek.** Make computed style reflect the requested time before the next frame.
717. **Paint sampled SVG lengths and colors.** Write the animated values to the detached rendering copy while preserving the source attributes.
718. **Reflect preserveAlpha on convolution filters.** Expose the boolean base and animated values through a stable wrapper.
719. **Share the parser for integer filter attributes.** Validate both components of a number pair and retain the reflected object when an attribute changes.
720. **Expose animated SVG numbers.** Use the same typed attribute machinery for number getters, setters and percentage inputs.
721. **Reflect component transfer coefficients.** Expose slopes, intercepts and other function parameters with the defaults for their transfer functions.
722. **Reflect filter parameters with two components.** Share a single underlying attribute between its horizontal and vertical number wrappers.
723. **Expose drop shadow offsets and blur radii.** Use the filter's defaults for missing offsets and standard deviations.
724. **Update both blur radii in one mutation.** Write the two standard deviation components together when script changes them.
725. **Expose diffuse and specular lighting parameters.** Reflect surface scale, lighting constants and kernel lengths through the shared number getters.
726. **Reflect the parameters of SVG light sources.** Expose source positions and directions without treating a light source as a filter primitive.
727. **Order events for an initially paused animation.** Use the sampling time for a held start so that a new effect follows cancellation of the previous one.
728. **Restore identifiers of joint history entries.** Adopt identifiers already exposed to another document when creating a restored entry's wrapper.
729. **Refresh restored navigation entry state before pageshow.** Update the serialized data of existing entry wrappers without replacing the wrappers.
730. **Distinguish malformed schemes from ignored scheme changes.** Use URL scheme syntax to handle valid protocol assignments that leave the URL unchanged.
731. **Share additive composition across SVG values.** Use the same interpolation and accumulation logic for compatible typed attributes.
732. **Look up SVG numeric defaults by attribute.** Share the element-specific fallback value between reflection and animation.
733. **Sample numeric SVG attributes.** Make the sampled number available through the animated wrapper and the rendering copy.
734. **Interpolate integer SVG attributes before rounding.** Keep fractional progress through interpolation and round the final components.
735. **Sample boolean attributes discretely.** Select the active boolean value without attempting numeric addition.
736. **Choose the SVG animation parser by target attribute.** Look up the target attribute once and invoke the matching grammar.
737. **Read underlying SVG values only when needed.** Skip parsing the base value on frames where the effect replaces it completely.
738. **Share opacity number and percentage parsing.** Use the reflected number parser when reading animation opacity input.
739. **Recompute MathML operator spacing when siblings change.** Invalidate spacing based on the operator's inferred form when its position in a row changes.
740. **Keep legacy box fieldsets in flow layout.** Use a flow root for the anonymous content box and preserve modern flex and grid behavior.
741. **Use a zero automatic minimum in legacy boxes.** Allow legacy box items to shrink below the automatic minimum used by modern flex layout.
742. **Use the legacy box factor for both growth and shrinkage.** Apply the resolved factor consistently when distributing space and freezing items.
743. **Preserve inline absolute positions when clamping lines.** Collect positioned descendants of clamped content and forward their static positions.
744. **Keep the issuing document with a history traversal.** Recheck the source document when a queued history traversal starts, since an earlier traversal may have replaced it.
745. **Validate the document before history reloads.** Apply the active document check to a zero delta before delegating to reload.
746. **Restyle animation rules on ordinary ticks.** Request rule replacement for a clean primary style and preserve full restyles for pending changes and pseudo-elements.
747. **Refresh implicit animation endpoints.** Take missing endpoints from the underlying style again when it changes.
748. **Sample non-additive SVG attributes discretely.** Share discrete value sampling for attributes whose values cannot be added.
749. **Reflect marker orientations.** Keep the marker orientation keyword and angle views in sync with the attribute and convert the supported angle units.
750. **Animate marker orientations.** Interpolate angles and use discrete sampling when a keyword is involved.
751. **Share SVG enumeration keyword lookup.** Use the same mapping to parse attributes and reflect their enumeration values.
752. **Sample animated SVG enumerations.** Apply case-sensitive attribute keywords to the animated enumeration view.
753. **Resolve filter keywords for the target primitive.** Use the appropriate SVG enumeration when the same attribute name appears on several filter elements.
754. **Handle slots nested in moved subtrees.** Include descendant slots when moving a node without disconnecting it.
755. **Reindex slots after a move.** Register the moved slots in their new tree order even when the move bypasses normal binding.
756. **Queue hash changes at the navigation step.** Schedule the event with the old and new URLs for the fragment navigation.
757. **Select the first active SVG interval.** Skip intervals that ended before the fragment began when calculating frozen values.
758. **Route viewport scroll completion through the event queue.** Share scroll completion scheduling for document and visual viewport events.
759. **Animate CSSOM scrolling in the native frame loop.** Track progress and cancellation per scrolling box with the existing animation tick.
760. **Apply the computed scroll behavior.** Resolve automatic CSSOM scrolls from the element style while keeping user scrolling independent.
761. **Cancel pending movement during restoration.** Let traversal restore an offset even before the first frame of a pending scroll.
762. **Constrain script scroll destinations.** Use the scroll tree to calculate reachable offsets before starting an animation.
763. **Create standalone SVG numbers.** Provide the SVG number factory and mutable scalar value.
764. **Reflect SVG number lists.** Keep live base and animated lists tied to their attribute and detach displaced entries on mutation.
765. **Share reflected SVG list storage.** Use common slot management for live items and their owner lists.
766. **Reflect text positioning length lists.** Preserve units and item identity when accessing and updating SVG text coordinates.
767. **Reflect numeric filter attributes as lists.** Connect filter primitive list mutations to the shared SVG number list implementation.
768. **Keep converted dictionary members rooted.** Retain parent and converted values across later property reads that can invoke script.
769. **Validate animation range offsets.** Parse and serialize the supported offsets and reject invalid names, units and lengths.
770. **Choose the animation color space before substitution.** Use the original color types when deciding whether interpolation uses sRGB.
771. **Keep SVG user coordinates independent of raster scale.** Carry CSS viewport dimensions separately from the device dimensions of an image tile.
772. **Resolve intrinsic SVG lengths in the image viewport.** Preserve fixed user units and the percentage basis when the root has no explicit viewBox.
773. **Flush pending style before finishing a transition.** Observe retargeting and changes to the transition before finishing it synchronously.
774. **Handle guaranteed-invalid transition endpoints.** Retain missing custom values when sampling the endpoints of a transition.
775. **Support owned values in SVG animation sampling.** Permit list values in the shared sampler and obtain the underlying value only when needed.
776. **Sample SVG number list frames.** Interpolate matching lists and handle additive list values using the scalar animation rules.
777. **Update live SVG list views from sampled values.** Refresh animated items without changing the underlying attribute or its base list.
778. **Animate SVG text position lists.** Resolve length values in the relevant axis and sample the lists through the common animation code.
779. **Keep the first unit at equal interpolation weights.** Use the same unit choice as SVG angle interpolation for the midpoint of a length animation.
780. **Expose WebSocket extensions.** Report the empty negotiated extension list for the current loader.
781. **Preserve keepalive on derived requests.** Carry the flag into both the request copy and the network builder.
782. **Apply the outer SVG transform once.** Leave the root transform to the CSS box when preparing the rasterized SVG, including transforms supplied by inline style.
783. **Map WebKit handler names to event types.** Connect legacy lowercase handler attributes to the corresponding case-sensitive animation and transition events.
784. **Select the legacy listener list on fallback.** Look up legacy listeners separately when dispatching a trusted event without a matching modern listener.
785. **Check wheel listener options before dispatch.** Consult the existing listener bucket without invoking script.
786. **Route trusted wheel events to legacy handlers.** Use the trusted event fallback for mousewheel listeners.
787. **Check the active document before invoking listeners.** Account for adoption or navigation by an earlier callback during dispatch. [One popover page expects the opposite](notes/inactive-event-targets.md).
788. **Associate click activation with its pointer.** Carry the initiating device information through activation and context menu handling.
789. **Preserve the pointer source for mouse compatibility events.** Keep the pointer identifier and type on clicks produced by the mouse compatibility path.
790. **Dispatch auxiliary clicks for the secondary button.** Include the secondary button among the non-primary click sources.
791. **Respect pointer capture when targeting clicks.** Remember capture at pointer release before implicit capture release runs.
792. **Resolve a common target for a click.** Recheck connected press and release targets after mouseup listeners can move them.
793. **Respect canceled mouse pointerdown.** Suppress compatibility mouse events for the affected sequence and reset suppression on release.
794. **Keep tap activation independent of compatibility events.** Allow a tap to activate the target even when pointerdown suppressed compatibility mouse events.
795. **Connect the animation range properties.** Expose Stylo’s animation attachment offsets through a layout preference.
796. **Enable animation ranges for experimental testing.** Include the attachment range preference in the experimental feature set.
797. **Complete transitions on a synchronous seek.** Notice a seek to the end before the next native tick.
798. **Borrow keyframes while interpolating.** Sample the selected interval with its timing function without copying the two keyframes.
799. **Preserve exact paused animation progress.** Avoid rounding an explicit paused time before computing its sample.
800. **Resolve transitions for queried pseudo-elements.** Keep computed style for eagerly resolved pseudos even when their box is absent.
801. **Keep widows and orphans positive during interpolation.** Use Stylo’s positive integer type for both properties, including typed values.
802. **Interpolate matching background size keywords.** Keep identical contain and cover endpoints valid in layer interpolation.
803. **Resolve transform origins against the reference box.** Use the same box for transform and perspective origins as for transform coordinates.
804. **Serialize a two-dimensional transform as a matrix.** Check the resulting matrix even when the function list contains a 3D function.
805. **Track animated custom properties through substitution.** Propagate animation taint to prevent cycles and compare it alongside the existing value while preserving CSS-wide inheritance handling.
806. **Apply UTF-8 to form parameters in XHR.** Handle URLSearchParams alongside the other UTF-8 request bodies when updating the content type.
807. **Combine repeated request header values in XHR.** Validate field values and append repeated headers with the HTTP comma separator while preserving their bytes.
808. **Preserve empty and nonstandard blob types.** Retain the Blob type independently of MIME parsing.
809. **Resolve ranges for blob URLs.** Check range endpoints against the blob size before streaming the selected data.
810. **Carry Fetch priority through request construction.** Propagate the requested priority hint without changing the network scheduler.
811. **Restrict coalesced pointer samples to secure contexts.** Apply the secure context requirement to the coalesced event interface.
812. **Expose coalesced pointer samples on demand.** Create individual event objects from the recorded sample coordinates, times and modifiers when requested.
813. **Keep motion history when combining pointer input.** Store the earlier samples with the input queue entry that replaces them.
814. **Convert between pointer orientation representations.** Derive missing tilt or altitude and azimuth while preserving author-supplied values.
815. **Expose pointer contact geometry.** Read contact width and height from the pointer event data.
816. **Expose the pointer device identifier fallback.** Return the unavailable value while the embedder has no stable device identity.
817. **Use pending destinations for nested scrolling.** Account for scrolls already scheduled on a child when calculating a parent destination.
818. **Round offsets in scrolling box coordinates.** Apply rounding to the content offset before transforming it to viewport coordinates.
819. **Queue scroll completion after the final change.** Track actual scrolling so a canceled or unchanged request cannot generate a spurious completion.
820. **Ignore superseded JavaScript navigation completions.** Preserve a newer document request when an earlier script returns a string, including before the page first accesses History.
821. **Share the editing color override between backColor and hiliteColor.** Keep the selection’s background color available through either command after inserting HTML at the caret.
822. **Keep keyframes rooted through effect construction.** Hold the input in a SpiderMonkey stack root while allocating the new effect and reading options.
823. **Root object arguments while converting later WebIDL parameters.** Reload the current object pointer once later argument conversions, including dictionary accessors, have finished.
824. **Keep live collection caches across unrelated attribute changes.** Attribute writes update per-document class, id and name, and any-attribute versions instead of the tree version. Each collection filter declares the attributes it reads. See the [collection benchmark](bench/collection-attributes.html).
825. **Enable the `container` shorthand with container queries.** Stylo already parses the shorthand but builds it only for Gecko, so Servo dropped every `container:` declaration. Tailwind's `@container/name` classes use it, which left GitLab's project page in one column. Gate it on the same preference as the `container-name` and `container-type` longhands. This pair ran on Linux x86_64 rather than macOS. Drop this when Stylo enables the shorthand for Servo.
826. **Iterate readable streams asynchronously.** Generate the asynchronous iterator prototype and share the existing default reader, with ongoing promises chained in the order Web IDL gives.
827. **Enable the tree counting functions and restyle siblings when they move.** Use the existing Stylo preference in the experimental configuration and restyle the affected parent’s children after insertion or removal.
828. **Paint nothing for text filled with a zero-size gradient.** Apply the check already used for paths and rectangles to filled and stroked text.
829. **Stop hover, active and focus-within at the top layer.** Share one ancestor walk that ends at a top layer element.
830. **Keep the canvas image smoothing quality.** Store the attribute with the drawing state so save, restore and reset cover it. Rendering does not use the value yet.
831. **Report callback interface members that are not callable.** Leave the TypeError pending so the existing exception reporting path reaches `window.onerror`.
832. **Hit test the areas of an image map.** Resolve the map by the hash-name reference rules and return the area as the event target. The image no longer forwards clicks itself.
833. **Parse area shapes and coordinates by the HTML rules.** Accept the default shape, treat a missing or invalid shape as a rectangle and share the existing number parser.
834. **Show the focus ring once the keyboard is used.** Update the element that already has focus on key down.
835. **Reify more keywords in Typed OM.** Derive the keyword conversion for values that already serialize as one identifier.
836. **Keep opacity percentages in specified Typed OM values.** Reify the authored unit and keep the computed number.
837. **Reify a specified corner radius with equal axes.** Return the single value when both axes match.
838. **Serialize contain in its canonical form.** Follow the specification’s keyword order and return `strict` or `content` for equivalent computed values.
839. **Support scoped style rules.** Enable the existing Stylo `@scope` parser and matcher in the experimental configuration and expose the rules in the CSS object model.
840. **Match scope starts with mixed-case type selectors.** Index both the authored and the lowercase name so the lookup finds HTML and foreign elements.
841. **Root scopes without a start at the parent of their stylesheet.** Record the owner’s parent when a sheet is added, in documents and in shadow trees.
842. **Reflect the alt, coords and shape of image map areas.** Setting these properties now changes the attributes that hit testing reads.
843. **Parse relative selectors against the closest style or scope rule.** Look past conditional group rules in between when inserting a rule or changing a selector.
844. **Update keyframes that use tree counting functions.** Compute them again when a full restyle of the element may follow a change to its siblings.
845. **Include the edges of polygonal image map areas.** Treat a point on an edge as inside, as for rectangles and circles.
846. **Keep image and link actions on image maps.** Use the image under the pointer and the active area’s link, even when several images share the map.
847. **Screen color media queries** report the precision and palette of Servo’s RGB output.
848. **NodeIterator removal** keeps traversal on surviving nodes when a filter removes a subtree.
849. **XML decoding errors** stop the XML input stream at the first invalid byte sequence.
850. **Iframe SVG documents** return the active SVG document from an iframe when the parent can access it.
851. **Notify the tree sink during end tag handling.** Call the pop callback for the elements removed by `pop_until` and `pop_until_current`. The local html5ever checkout uses the same published markup5ever dependency as Servo.
852. **Load supported object documents.** Give HTML, XML, SVG and text resources a child browsing context. Share the embedded image loader’s scheme checks and release superseded requests and provisional navigations.
853. **Expose an object’s current window and document.** Check origin access before returning an HTML or SVG document.
854. **Stop XML parsing at mismatched end tags.** Preserve partial navigation content, report malformed XML through `DOMParser` and return null for failed `responseXML` parses. Keep quoted system identifiers intact.
855. **Count SVG text characters.** Expose `getNumberOfChars()` on text, tspan and textPath elements. Include text in resource containers and collapse carriage returns under pre-line whitespace handling.
856. **Zero-size font metrics** keep native font minimums from displacing CSS line boxes.
857. **Honor forced flex breaks in columns.** Propagate forced breaks from flex lines and split at the chosen item.
858. **Refresh styles across column fragments.** Share updated computed values with each continuation when painting and hit testing.
859. **Slice decorations across columns.** Position backgrounds and shadows in the joined box and clip them to each fragment. Keep cloned decorations local to each piece.
860. **Paint the canvas inside the root effect group.** Apply root filters and opacity to the authored background and foreground together. Paint the background once, even when a table wrapper and grid both represent the root. [check-root-paint.py](bench/check-root-paint.py) checks a screenshot of the [table root page](bench/root-table-background.html) on its own, and one of the [edge](bench/root-filter-edges.html) or [group](bench/root-filter-group.html) tiles against the saved Chromium 159 picture beside each page.
861. **Single-inset area alignment** aligns an anchor-positioned box toward the specified edge when the opposite inset is automatic.
862. **Conditional hiding on overflow** suppresses painting and hit testing when a positioned box still overflows after fallback placement.
863. **Keep HTTP/2 status messages empty.** Preserve HTTP/1 reason phrases when exposing response status text to Fetch and XMLHttpRequest.
864. **Select the clicked option with WebDriver.** Recheck the control after the input event and toggle the option only for multiple selection.
865. **Reflect the object name.** Connect `HTMLObjectElement.name` to the content attribute and preserve custom element reactions.
866. **Hide boxes with invisible default anchors.** Exclude the positioned subtree from painting and hit testing when `anchor-visible` requires it.
867. **Check default anchor references.** Apply `anchor-valid` when a box refers to a missing default anchor, including references with fallback lengths.
868. **Continue nested floats across columns.** Preserve the containing block’s height and the float’s paint order at column boundaries.
869. **Carry clearance across column breaks.** Account for the part of a clearing sibling’s gap occupied by a fragmented float in each column.
870. **Break single flex items between lines.** Use the paragraph’s line boundaries in auto-sized flex containers and preserve wrapper offsets across columns.
871. **Expose SVG filter properties in the cascade.** Support flood color and opacity, lighting color and filter color interpolation in CSS and presentation attributes.
872. **Expose view transition classes experimentally.** Give `view-transition-class` its own preference and keep transition capture separate.
873. **Use natural SVG dimensions for object sizing.** Pass dimensions and aspect ratio from the active SVG document to its embedding object.
874. **Size an embedded SVG to the object viewport.** Fill the assigned viewport while preserving the root element’s original sizing attributes.
875. **Reflect the embed name.** Connect `HTMLEmbedElement.name` to the element’s name attribute.
876. **Include embedded elements in document named access.** Use the same eligibility rules for property lookup and enumeration, with an element’s ID before its name.
877. **Keep a weak reference to the last indexed collection element.** Preserve live collection identity while allowing detached nodes to be collected.
878. **Reuse live collections for document names.** Preserve collection identity across repeated lookups with multiple matches while handling single matches separately.
879. **Keep piped stream chunks internal.** Pass chunks directly from the read request to the pipe and signal completion separately.
880. **Report active WebDriver sessions.** Update `navigator.webdriver` for existing and newly created windows when a session starts or ends.
881. **Place the WebDriver caret in editable content.** Preserve a caret or range that a script already placed inside the editing host before focus. Start at the end only when the host gains focus without such a selection.
882. **Expose encoded audio and video chunks.** Add `EncodedAudioChunk` and `EncodedVideoChunk` behind `dom_webcodecs_enabled`, which is off by default and part of servoshell's experimental set. Chunks can be cloned to other contexts but not stored. IndexedDB records written before the new clone fields still load.
883. **Expose raw audio.** Add `AudioData` with conversion between sample formats, cloning and transfer.
884. **Describe video color spaces.** Add `VideoColorSpace`.
885. **Expose raw video frames.** Add `VideoFrame` from a buffer, with plane copies, RGB conversion, cloning and transfer. Clones share the pixels.
886. **Construct frames from images, videos and canvases.** Follow the image source rules for size, orientation and origin.
887. **Use frames as canvas image sources.** Draw them, use them as patterns, convert them to an `ImageBitmap` and upload them to WebGL.
888. **Check that an interface is exposed before deserializing it.** A message holding an object that the receiving context does not expose now fires `messageerror`, for every platform object.
889. **Decode PCM and G.711 audio.** Add `AudioDecoder` and the codec queue. Other codecs report as unsupported.
890. **Reject conflicting WebDriver input sources.** Check the stored device type and pointer subtype before dispatch. A source ID can change type after Release Actions clears the input state.
891. **Constrain an SVG object with no natural size.** With auto width and height, use the smaller of the available width and the 300 CSS pixel default. This applies to horizontal writing modes when the SVG supplies neither an intrinsic dimension nor an aspect ratio.
892. **Apply a rectangular object view box.** Resolve inset, rect and xywh against the natural dimensions before fitting and positioning the content. Clip the full image or embedded document to the fitted source rectangle and the content box. Ignore empty bounds and crops on content without both natural dimensions. The property uses discrete animation.
893. **Break repeated object error cycles.** An error handler may immediately reinsert a failed object at exactly the same position. Let the next requests finish. If the same insertion repeats after another failure and the resulting request fails too, show fallback and finish the load without firing another identical error. Keep ordinary retries for new attributes, moves, ancestor changes and microtasks.
894. **Refresh hover when the hit target changes at the same point.** Keep the hovered parent when its child is removed, then process boundary events before suppressing duplicate mouse movement. Drop this patch when upstream handles a replacement under the pointer without an extra move event.
895. **Reject an anchor side that is not a percentage.** `calc(anchor(--a 10px))` parsed and then panicked when layout resolved it. Check the type of the calculation while parsing. See [the page](../crashes/servo/anchor-length.html). Drop this when Stylo checks the type itself.
896. **Clone the stylesheet before appending a keyframe rule.** `appendRule()` borrowed the stylesheet while `will_modify` replaced it, which panicked when two `<style>` elements shared their text. See [the page](../crashes/servo/keyframes-append.html). Keep this until `AppendRule` no longer borrows across the replacement.
897. **Skip `@font-feature-values` rules when a stylesheet is copied.** Servo has no way to modify these rules, so the existing rule already matches the copy. Changing another rule in the same sheet reached `unimplemented!()`. See [the page](../crashes/servo/font-feature-values.html). Update the rule here once it can be modified.
898. **Parse the empty value that `toggleAttribute()` sets.** It stored a plain string for attributes that Servo keeps parsed, such as `class`, `id` and `width`, and the next read panicked. Use the same parsing as `setAttribute()`. See [the page](../crashes/servo/toggle-attribute.html) and [servo#49527](https://github.com/servo/servo/issues/49527). Drop this when Servo parses the value.
899. **Update form and fieldset validity from the control that changed.** Forms and fieldsets keep a set of their invalid controls. Each control reports to its form owner and every ancestor fieldset when its validity changes or when it is inserted, moved or removed. This replaces a scan of all controls in the form and the nearest fieldset. See the [form control benchmark](notes/form-control-validity-and-radio-groups.md).
900. **Track the members of each radio button group.** Index radio buttons by name under their form owner, or under the root of their tree. Update the other members only when the group gains or loses its checked or required state. This replaces a walk of the whole tree for each change.
901. **Compare sibling order from the nearest end.** Walk outwards from both siblings at once. Appending a control to a form no longer walks back through all earlier siblings.
902. **Update the default button from the control that changed.** Remember the form’s default button. Refresh only the controls whose `:default` state can change, instead of every control in the form.
903. **Look for the first legend among appended children only.** Appending to a fieldset no longer scans its earlier children.
904. **Keep form controls in tree order outside document trees.** Compare controls that share the form’s root, including within shadow trees and detached fragments. The parser can still register a control before inserting it. The ordering checks are in `servo/bench/form-order.html`.
905. **Break nested boxes, floats and positioned boxes across columns.** Lay out the content of a column row once at full height. Turn it into a tree of block positions, place that tree for a column height, then create the pieces of each box. Balancing repeats only the placement. This replaces the placement of whole children and the later slicing from stages 119 to 180, 489 and 490. Flex, grid and table containers stay whole until the next stages. Drop when upstream fragments block layout. Use each split box’s unbroken rectangle once when positioning its background.
906. **Break flex, grid and grid lanes containers across columns.** Flex lines and grid rows break between their items or inside them. Columns of flex items and grid lanes continue independently. Tracks and flexible sizes are not computed again after a break.
907. **Break tables across columns.** Keep captions, rows and row groups together where possible, and repeat headers and footers when they fit. Cells of a row are parallel flows.
908. **Continue nested multicol containers in the next outer column.** Balance the remaining content again in each outer column. A nested container with a spanner stays whole.
909. **Span columns from inside of other blocks.** A spanner can be a descendant of blocks in the same formatting context. The pieces of its ancestors before and after it are balanced separately.
910. **Position the first float relative to its containing block.** A negative margin can move that block above the formatting context’s origin. Use the position of an earlier float as a constraint only after placing one.
911. **Trim lines at column boundaries.** Use the shaped line’s remaining leading when fitting groups of lines and placing the first line of each column. Honor the nearer block’s trim edges and whether its decorations repeat.
912. **Hide file pickers in the order they were shown.** Send the hide request through the file manager thread, like the show request, so that it cannot arrive first and leave the picker open. [Measurements](notes/pickerhide.md).
913. **Tell Paint about frames on their initial document.** A frame that stays on its initial `about:blank` never navigates, so Paint did not know its parent.
914. **Map WebDriver pointer coordinates out of frames.** Actions and Element Click give coordinates in the current frame, while input events use those of the page. Include the scroll offsets and transforms in between.
915. **Wait for a browsing context to render before sending pointer actions.** Input is hit tested against the last rendered frame. Clicks in a new window were dropped, and clicks in a new frame reached its parent. Give up after five seconds, because an undisplayed frame never renders.
916. **Forget mouse buttons pressed in a closed window.** The next window reported them in `buttons`.
917. **Forget WebDriver input state for a closed window.** Actions cannot be released there, so a button left pressed made the next press in another window a no-op.
918. **Remember the parent of a removed WebDriver frame.** Switch To Parent Frame asked the frame for its parent, which failed once the frame was gone.
919. **Expose service workers in secure contexts.** Turn on the existing `dom_serviceworker_enabled` preference in the experimental configuration, and add the missing `[SecureContext]` to `navigator.serviceWorker` and its container. Workers register and run their scripts, but `waitUntil` ignores its promise, `Cache` has only `keys()` and nothing intercepts fetches yet. Drop this once upstream enables the preference by default.
920. **Stop a worker during a callback without a crash.** A script that is stopped this way fails without an exception, which the bindings asserted could not happen. Accept it only for a worker that is closing.
921. **Run the service worker manager in its own process.** With `--multiprocess` it panicked at startup, because it could not request a pipeline namespace, and its process ended too early.
922. **Track the promises passed to `waitUntil()`.** Reject calls on untrusted or finished events with an `InvalidStateError`.
923. **Expose `navigator.serviceWorker` in workers.** A registration that a worker can see can now be unregistered there.
924. **Send service worker state updates directly to their clients.** A blocked page can no longer hold up activation, and results no longer overtake state updates.
925. **Run the service worker lifecycle.** Queue jobs by scope, load the script from the worker, and wait for the install and activate events.
926. **Set the source and origin of service worker messages.** A message that cannot be deserialized fires `messageerror`.
927. **Implement more of `ServiceWorkerContainer`.** Add `ready`, `getRegistrations()`, `startMessages()`, `controllerchange` and `updatefound`.
928. **Add `skipWaiting()` and `serviceWorker` to the service worker global.** Both use the lifecycle state that the manager keeps.
929. **Implement `ServiceWorkerRegistration.update()`.** Compare the main script byte for byte. Imported scripts are not compared yet.
930. **Reject service worker requests from closed windows.** Their event loop no longer runs the task that would settle the promise.
931. **Answer the service worker requests that the constellation refuses.** They were dropped, which left their promises pending.
932. **Let service workers send messages to each other.** The source of such a message is the sending worker, and a redundant worker gets none.
933. **Reject a redirected service worker script with a `SecurityError`.** This applies to `register()`. An update fails with a `TypeError`.
934. **Support `updateViaCache`.** Keep the mode on the registration and use it to decide whether scripts may come from the HTTP cache.
935. **Reject `register()` with a scope that is not a valid URL.** It throws a `TypeError`, as an invalid script URL does.
936. **Keep the scripts that a service worker imports.** Importing one again uses the stored copy. Importing a new one after installation is a network error. [Measurements and remaining losses](notes/service-worker-lifecycle.md).
937. **Create readable streams from iterables.** Support `ReadableStream.from()` for async and sync iterables. Close the iterator when the stream is cancelled, or when a promise from a sync iterator rejects.
938. **Apply request modifiers to CSS image URLs.** Parse `cross-origin()`, `integrity()` and `referrer-policy()` in the `url()` of an image, use them for the request, and keep separately requested images apart. URLs of fonts, imports and SVG resources still reject modifiers, because their requests would ignore them.
939. **Suspend and resume offline audio rendering.** Support `OfflineAudioContext.suspend()`, reject `resume()` before rendering starts, and report the running and closed states.
940. **Start audio automation events in the past at the current time.** Clamp them on the rendering thread, which can be ahead of the time that script read.
941. **Focus elements with the autofocus attribute.** Queue them as they are inserted and focus the first focusable one before the next rendering, unless the page already has a focused element or a fragment target. Dialogs and popovers end this processing.
942. **Create the regions of WebVTT files.** Parse `REGION` blocks and their settings, and link cues to them by the `region` setting. Regions do not affect rendering yet.
943. **Drop the inputs of audio parameters after each block.** Reset a parameter when its last source disconnects, and add up all of its sources instead of keeping only the last one after the first block.
944. **Report audio connections that do not exist on disconnect.** Track connections in the DOM so `disconnect()` can throw for an invalid index or missing connection. Disconnecting a node keeps its connections to the parameters of the destination.
945. **Focus the links of image maps.** Make an area with an `href` focusable while a rendered image uses its map. Like other browsers, focus the area instead of the image.
946. **Restyle animated elements when their keyframes depend on their style.** Record on the element which font, viewport, container and inherited values its keyframes used, so that a change to those computes the keyframes again.
947. **Keep the function when negating min(), max() and clamp().** `calc(1px - max(…))` was rewritten with `min()` and negated arguments, which CSS Values does not do. A function with a single argument is still replaced by it.
948. **Match pseudo-elements after ::slotted().** Accept `::before`, `::after`, `::marker`, `::backdrop`, `::placeholder`, `::file-selector-button` and `::details-content` there.
949. **Accept only a single query in the MediaList methods.** `appendMedium()` and `deleteMedium()` ignore a list of queries, treat an invalid query as `not all`, and `deleteMedium()` throws `NotFoundError` when nothing was removed.
950. **Accept an infinite end time for text track cues.** The `VTTCue` constructor and `endTime` take positive infinity, and throw a `TypeError` for negative infinity and NaN.
951. **Parse true as an enabled window.open() feature.** `noopener=true` now means the same as `noopener`. Servo does this since the move to `158dd1a988`, so the stage has no patch now.
952. **Update selectedcontent when script changes the selection.** Setting `selectedIndex` or `value` on a select, or `selectedIndex` on its options, copies the new option and runs custom element reactions.
953. **Remove the vibration pattern of notifications.** The Notifications standard dropped `vibrate`.
954. **Restyle shadow parts when their names change.** Changing `part` restyles the element and its pseudo-elements. Changing `exportparts` restyles the shadow tree of the host.
955. **Restyle nested slotted content when a slot is reassigned.** The nodes assigned to a slot are not its descendants, so moving it to another slot left them with stale `::slotted()` styles.
956. **Skip omitted subtrees when cloning an option into selectedcontent.** Skip HTML script, frame, iframe, embed and object elements and SVG scripts before their descendants can trigger custom element reactions. The same rule applies inside clonable shadow roots and templates.
957. **Render finite offline audio in chunks.** Queue requests in order on the same graph. At a chunk boundary, wait for another request before applying a scheduled suspension. Close after the final buffer.
958. **Release attribute values before running change steps.** Clone the value when an attribute is appended, replaced or removed, as changing it already does. A `navigate` handler that writes the same `srcdoc` node no longer stops the script thread.
959. **Attribute window.open navigations to the source document.** Use the entry document’s origin for the load instead of the target’s. A frame no longer sees the URL its cross-origin embedder opens in it.
960. **Measure the document timeline from the performance time origin.** Keep animation frame timestamps in step with `performance.now()` after `document.open()` resets the navigation start.
961. **Renumber counters after removing an element.** Note an outgoing element whose styles reset, set or increment a counter. Text changes and other removals avoid the document-wide counter pass.
962. **Stop at the clamped line after a second break.** Ignore any break after the last permitted line, including one already pending from preserved newlines or an emergency break.
963. **Set the block ellipsis in the direction of its container.** Give the ellipsis the container’s bidi level and vertical orientation. A string with a strong character uses its own direction. Custom strings still lack font fallback.
964. **Return to parallel canvas drawing after a blurred shadow.** Restore the worker threads once the scene holding the blur has been rendered.
965. **Limit canvas shadow work to the shape.** Clip the color of a shadow without blur to the source. Estimate the size of a blurred layer from the source, which avoids flushing large canvases early. Text still uses the whole canvas.
966. **Traverse to history entries unknown to the Navigation API.** Entries from before a reload have no navigation entry. Ask the constellation to traverse to them without a `navigate` event.
967. **Keep redirect targets out of embedded image URLs.** Report the requested URL for an `object` or `embed` image, as `img` does.
968. **Resolve use elements inside referenced content.** Search each copied subtree for further references as well as the original SVG. Copy each element once, which also ends reference cycles, and keep the copies in a `defs` element so that they are not drawn themselves.
969. **Restyle pseudo-elements after sibling changes.** A structural selector on the originating element also affects placeholders, markers and other pseudo-elements with their own styles. Request a subtree restyle for these.
970. **Keep the transform of an SVG shape without a path.** Resolve the transform with the geometry only when `transform-box` needs it. An empty shape can still draw a filter.
971. **Stop waiting for a window that has closed itself.** WebDriver waited up to five minutes for the browsing context of a listed window. Return `no such window` once the embedder has removed it.
972. **Reject a traversal repeated by its own navigate event.** That traversal has already collected its promises. A second call for the same entry now fails with `InvalidStateError`, as in Chromium. A call made before the event still shares its result.
973. **Replace a pending page load with a newer navigation.** Follow the existing iframe behavior. Script may already have abandoned the older response, which left the page with neither. A navigation during a history traversal still fails.
974. **Keep redirect targets out of images from the `object` document loader.** Record the requested URL when that loader hands over an image, as `embedurl` does for direct image requests.
975. **Release the connections of cancelled fetches.** Stop waiting for a silent server when a fetch is aborted, both before the headers and during the body. Finish sending a request such as POST first, as other browsers have normally done by then.
976. **Limit connections to six per origin.** Requests queue for a connection, as in other browsers. Hyper’s setting only limits idle connections. [Results](notes/connectionlimit.md).
977. **Set `redirectEnd` when following a redirect.** It was copied from the end of the response after the redirected fetch. A failed timing check also hides `redirectEnd` and, for resources, `secureConnectionStart`.
978. **Run overlapping IndexedDB readers in request order.** Start the next read-only batch after the previous one that shares an object store. Readers of separate stores still run together.
979. **Let the rooting lint accept the remaining borrowed map iterators.** Servo's lint already trusts most iterators that borrow a traced collection. Add `IterMut` and `Keys` for the standard maps and the matching indexmap iterators. Drop this when Servo's list includes them.
980. **Root the return value of an asynchronous stream iterator.** `return(value)` allocated a promise while the value sat in an untraced heap cell, so a moving collection could leave a stale pointer behind.
981. **Keep an object's load blocker rooted while canceling its request.** Canceling can run a collection. The document's own root already kept the blocker valid.
982. **Root the object store state restored by an aborted upgrade.** Mark the saved indexes as traced and keep them rooted until the store owns them again. Nothing allocates while they are held today.
983. **Keep new navigation history entries rooted until they are stored.** Mark the history as traced and build each item inside the list. An unrooted item was briefly the only holder of its new entry. Nothing allocates in that window today.
984. **Mark the remaining types that hold traced pointers.** These marks let the lint follow style blocks, coalesced events and SVG lists. The embedded image context holds only a `Trusted` element, so it is marked as safe to hold.
985. **Avoid unrooted temporaries reported by the rooting lint.** Nothing could run a collection while these values were held. Three functions keep a local exception with its reason beside it.
986. **CSS zoom.** Add `zoom` to the experimental configuration and scale layout by it. Adapted from [servo/servo#50504](https://github.com/servo/servo/pull/50504) by Shubham Gupta. Script still sees many scaled values, so recheck the lost pages in the [zoom notes](notes/css-zoom.md) when zoom gains CSSOM support upstream. Drop this stage once the pin includes the upstream preference in the experimental set.
987. **Block rendering on expect links.** Hold back rendering for `<link rel=expect blocking=render>` until the parser has finished its target element, the link stops applying or the document finishes parsing. Report `expect` from `relList.supports()`. The tree builder also notifies the sink when it truncates the stack, replaces an entry in it or never pushes an element, so a self-closing SVG `<style/>` now runs its pop step.
988. **Add up min-content contributions in single-line flex rows.** An item that cannot flex towards its contribution and has a definite flex basis keeps its hypothetical main size, as in Blink. Drop this when the specification's single-line algorithm becomes web compatible or Servo's upstream sizing matches the other engines.
989. **Apply the focusVisible option when focus moves.** Set the focus indication with the focused area so focus listeners observe it. Ignore the option when focus stays in place, including on a shadow host’s delegate. Drop when upstream reads the option.
990. **Use fontconfig's substitutes for missing font families.** A family that is not installed takes the first installed family that fontconfig's configuration puts before a sentinel family, as Gecko does, so Arial uses the metric-compatible Liberation Sans. Families that fontconfig only appends as defaults are ignored, so an unknown family still falls through to the page's own fallbacks. `local()` sources share this lookup, which already matches family names rather than full font names. Other platforms report no substitutes. This pair ran on Linux x86_64 rather than macOS. Its `standard-font-family-19` and `-20` gains and its `BlinkMacSystemFont` subtest loss come from that machine's own rule aliasing system UI names to Inter, which Chrome follows too. The three SVG `text-shadow` losses and `word-break-break-all-005` were false passes that drew no text before.
991. **Alias Arial and Helvetica, Courier and Courier New, and Times and Times New Roman.** Blink and WebKit try the other family of each pair when neither the family nor its substitutes are installed, so Helvetica also reaches Liberation Sans on Linux. Fontconfig appends these partners only as defaults, which stage 849 ignores. This pair ran on Linux x86_64 rather than macOS.
992. **Fire `load` at a frame’s container after a history traversal.** Other browsers load the frame again, which pages wait for. Servo keeps the document and its state, and only reports the load. A container now also follows a discarded document that the traversal loads again.
993. **Report the last baseline of a grid container.** Taffy only returned the first one, so a parent aligning by last baselines had nothing to use. A grid takes it from the last item in its last occupied row. Grid lanes with column tracks take the lowest one among the items placed last in each track. Adapted from the open [Taffy pull request](https://github.com/DioxusLabs/taffy/pull/1522), which leaves grid lanes out. The focused list has all CSS grid and alignment URLs, and those elsewhere in CSS that use a last baseline or align a grid by baselines. `grid-baseline-003` stops passing. The grid now matches Chromium, but its reference is a flex container with the same bug. Drop when Taffy returns both baselines.
994. **Align grid items by their last baselines.** Map `last baseline` to a new Taffy keyword. Items that end in the same row share a baseline and move to the end of the row, and the row grows to fit them. The column widths come first because the distance below the last line can depend on them, for example with a minimum height. Change them and the rows are sized again. Grid lanes with row tracks do the same. Baselines are not aligned in the inline axis, so `justify-self: last baseline` falls back to the end edge of the item's own writing mode. Chromium and Servo use that fallback without the `safe` in the specification. Adapted from the open Taffy pull requests [1111](https://github.com/DioxusLabs/taffy/pull/1111) and [1113](https://github.com/DioxusLabs/taffy/pull/1113), without the flexbox part because Servo has its own. Drop when Taffy supports last baselines, and keep the inline fallback.
995. **Charge keepalive requests in submission order.** A later network task must not take the earlier request’s place in the 64 KiB quota. Release the record when the task completes or is dropped. Drop this patch when upstream makes the same ordering guarantee.
996. **Expose SVG marker properties in the cascade.** Support `marker-start`, `marker-mid`, `marker-end` and the `marker` shorthand in CSS and as presentation attributes. The SVG renderer still reads markers from the serialized elements and their style sheets.
997. **Scale the motion path tolerance with the path.** The arc length solver never finishes when the requested error is smaller than the path’s floating point resolution.
998. **Record the box of an anonymous inline table.** Later changes to its cells and captions reach the table’s cached layout and fragments, as they already do for block-level tables.
999. **Pass content size changes through `display: contents`.** An element without a box forwards the invalidation from its children to the closest ancestor with a box.
1000. **Rebuild table cells with the table cell formatting context.** Rebuilding in place chose an ordinary block formatting context, so column and MathML styles took effect on the cell.
1001. **Clear the boxes of contents that stop being rendered.** Replaced elements and table columns can keep descendants whose boxes still refer to an earlier fragment tree.
1002. **Keep canvas rectangles finite when narrowing to f32.** Clamp coordinates that are finite in script but outside the range used for drawing.
1003. **Allow writing after reopening a script-created document.** Replacing a script-created parser does not abort the document’s own load.
1004. **Lay out an iframe again once it has a browsing context.** An earlier sibling can trigger layout while the element still has nothing to display.
1005. **Ignore box damage below an element that was not rendered.** Rebuilding the root box without running layout left the root element at 0 by 0 pixels.
1006. **Rebuild absolute fragments when their padding or margins change.** A cached layout of the contents reused the old box when only its content size matched.
1007. **Only treat editable elements as removeFormat candidates.** An editing host such as `<b contenteditable>` is not editable itself. The command removed it, or never returned.
1008. **Finish loading when a navigation aborts the page.** Report that the old page has stopped loading, so a navigation answered with 204 or 205 no longer leaves the window loading forever.
1009. **Set `downloadRequest` for download links.** Reflect the `download` attribute on `a` and `area` and pass its value to the navigate event. Servo has no downloads yet, so an uncancelled click still navigates.
1010. **Start a refresh after the load event of its iframe.** The event reaches the parent through the constellation, so a zero-second refresh could navigate the frame first.
1011. **Update parent frames before their children on traversal.** An event in a child frame now sees the history entry its ancestors moved to. The order used to depend on a hash map.
1012. **Check sandboxing when a frame traverses other frames.** An iframe can move its parent and siblings through the Navigation API unless its sandbox flags forbid it.
1013. **Shape small caps with font features.** Use the font’s own small capitals when it has them, synthesize them otherwise and honor `font-synthesis-small-caps`. Adapted from [servo/servo#50869](https://github.com/servo/servo/pull/50869) and [servo/stylo#559](https://github.com/servo/stylo/pull/559) by Martin Robinson.
1014. **Order mutation observer callbacks and transient observers.** Notify observers in creation order, and keep observing a removed subtree until its observers have been notified. Adapted from [servo/servo#50365](https://github.com/servo/servo/pull/50365) by Sage Liem.
1015. **Define the unforgeable Location conversion methods.** Give each `Location` its own fixed `toString`, `valueOf` and undefined `Symbol.toPrimitive`. Adapted from [servo/servo#49061](https://github.com/servo/servo/pull/49061) by Josh Matthews.
1016. **Send a stylesheet link's nonce with its request.** A `style-src` nonce source then allows the matching `<link rel=stylesheet>`, as on hex.pm. `@import` requests still carry no nonce. This pair ran on Linux x86_64 rather than macOS. Drop this when Servo's stylesheet loader passes the nonce itself. `link-error-handler-triggers-abort-crash` timed out on this pair's first build but passes on both builds when run alone, three times each.
1017. **Clip to `polygon()` clip paths with an image mask.** WebRender has no path clip. Display list construction rasterizes the polygon as an SVG data URL through the image cache and applies it as an image mask. The mask follows the box when WebRender snaps it to device pixels, and content stays hidden until the mask is ready. Hit testing uses the same polygon and fill rule. Motion paths and clip paths share the polygon resolution, and the seven motion-path `polygon()` tests keep their results. This pair ran on Linux x86_64. Drop this when Servo clips to paths directly.
1018. **Clip to `path()` and `shape()` clip paths.** These reuse the stage 850 image mask and the shared path resolver. The pair loses 12 URLs that Chrome and Safari pass. Each of those references draws the expected clip with `clip-path: url()` and an SVG `<clipPath>`, which Servo ignores. Before this stage, the unclipped test matched the unclipped reference. Seven of the 12 draw the same clip as Chrome 158, apart from text antialiasing in their captions. Retest them when Servo supports `url()` clip paths. This pair ran on Linux x86_64.
1019. **Paint `mask-image` layers.** A new experimental `layout_css_masking_enabled` preference turns on Stylo's `mask-*` properties, and the masked element becomes a stacking context. Display list construction reuses the stage 850 image mask. WebRender's image mask reads a single channel and does not tile, so the stage composes all of an element's layers into one SVG data URL rather than using the CSS image's key. Each layer is tiled as an SVG pattern over its `mask-clip` area. The background tiling code places it by `mask-origin`, `mask-position`, `mask-size` and `mask-repeat`. Raster sources are embedded as PNG. Vector sources are rasterized at the tile size first. Linear and radial gradients become SVG gradients. `mask-mode: luminance` filters luminance into alpha. `mask-composite` uses nested SVG masks; `exclude` is exact only for fully opaque and transparent masks. Content stays hidden while a source loads, and a source that fails to load is transparent. Layers that Servo can't paint stay opaque so that they never hide content. These are references to SVG `<mask>` elements, detected as fragment URLs that don't load as images, and conic gradients. An element with only such layers is clipped to its border box. The focused list has 845 URLs: every inventory URL that mentions masks, plus property enumeration and compat tests that change when the properties parse. It went from 502 to 579 passes, with 82 gains, 78 of them in the Chrome and Safari priority group, and 1,037 assertion gains with no assertion losses. In `css/css-masking/mask-image` it went from 18 to 73 of 122, passing 58 of the 71 priority URLs. Five URLs lose a pass. Four were false passes whose test and reference both relied on masks Servo ignored. `mask-clip-7` and `mask-clip-8` need `no-clip`, `fill-box`, `stroke-box` and `view-box`, which Stylo parses only for Gecko, so they fall back to `border-box`. `image-orientation-mask-image` needs EXIF orientation applied to the mask source. `mask-image-ib-split` masks an inline split around a block, and the block is clipped to the inline fragment's border box. The fifth, `backdrop-filter-good-and-bad-mask-image`, is a priority URL. WebRender renders the masked stacking context to its own surface, so the element's own `backdrop-filter` sees an empty backdrop. The stage 850 `polygon()` clip has the same limitation. Masks still lack SVG `<mask>` references, conic gradients, `:target` fragments in SVG sources, CORS-mode fetches and `mask-border`. Hit testing uses the border box, not the mask image. The mask SVG and its PNG sources are rebuilt on each display list build. This pair ran on Linux x86_64. Drop this when Servo or WebRender composites masks directly.
1020. **Clip a CSS box to one SVG path in the same document.** Resolve a local `<clipPath>` with one `<path>` and reuse the image mask. The [Mac comparisons](notes/svgclip.md) recovered all 12 pages lost at `clippathshape` on an experimental stack.
1021. **Refresh SVG fonts after web font changes.** Drop the fonts resolved for SVG images when a web font arrives or its rule is removed, and decode an image again if that happens while its text is being laid out.
1022. **Hold the load event for web fonts.** Wait for the fonts requested by the current styles. A font with an unusable URL or unreadable data now tries its next source, so it can’t block the event.
1023. **Decode encoded video with GStreamer.** Give the media backend an interface for VP8, VP9 and AV1 decoders. Nothing uses it yet.
1024. **Decode video.** Add `VideoDecoder`. It reports a codec as unsupported if no installed GStreamer element decodes it, which is always so with the dummy media backend.
1025. **Decode H.264.** Accept `avc1` and `avc3`, in the AVC and Annex B formats. `dom_webcodecs_h264_enabled` is on by default, and turning it off makes H.264 unsupported for decoding and encoding.
1026. **Encode video with GStreamer.** Give the media backend an interface for VP8, VP9, AV1 and H.264 encoders, and share the pipeline code with the decoder.
1027. **Encode video.** Add `VideoEncoder`, with temporal layers for VP8 and VP9 and a quantizer for each frame for VP9 and AV1.
1028. **Read the colors of VP9 and AV1 streams.** GStreamer's decoders ignore them, so frames had colors guessed from their height.
1029. **Connect WebRTC data channels without GStreamer.** Drive the [`rtc` crate](https://github.com/webrtc-rs/rtc) behind Servo’s existing backend interface. The dummy and GStreamer media backends both use it. `createDataChannel` throws when the backend fails.
1030. **Exchange WebRTC descriptions and candidates.** Add the operations chain, pending and current descriptions, rollback, negotiation events and the connection state. Compare this stage with the peer connection work in upstream Servo first when rebasing, and keep only what is missing there.
1031. **Complete RTCDataChannel.** Add channel ids, the closing state, `bufferedAmount`, `binaryType` and the option checks. Drop the parts that upstream Servo adds.
1032. **Support `no-clip` and the SVG boxes in `mask-clip` and `mask-origin`.** Stylo parsed these values only for Gecko. A CSS box uses its content box as `fill-box` and its border box as `stroke-box` and `view-box`. A `no-clip` mask covers everything the element and its descendants paint. Display list construction measures that area, because a shadow or outline can grow it without a new layout. Hit testing doesn't clip to a `no-clip` box.
1033. **Support `image-orientation: none`.** Decoding applies the Exif orientation, so keep its value and undo it on demand. The image cache holds the restored copy. It covers `<img>`, `content`, list markers, backgrounds, border images and masks. As in other browsers, `none` has no effect on an image from another origin without CORS, which the specification does not say. Two canvas pages lose a false pass: they expect `drawImage` to follow the canvas element's own `image-orientation`, as only Chrome does. Drop when Servo supports the property.
1034. **Mask a block inside an inline.** The part of an inline that wraps a block has no size, so its mask hid the block. Use the block's own boxes to place the mask.
1035. **Don't clip masked contents with the mask again.** WebRender forgets a stacking context's clips when it has opacity or a blend mode, then panics on an image mask it can only apply to a whole surface. The window hung on markup as plain as an `overflow: hidden` box around an element with `opacity` and a gradient mask or `polygon()` clip path. Only the masked element's own stacking context now applies the mask.
1036. **Treat an opaque mask as a rectangular clip.** A color or gradient that is opaque over the whole mask needs no SVG image or extra surface. Text keeps its subpixel antialiasing and a backdrop filter on the same element still sees the page. A partly transparent mask on an element with a backdrop filter still needs `backdroproot`.
1037. **Take a screenshot when an image stalls.** The readiness check waited for every image that layout had requested, with no limit, so a server that stalls also stalled the screenshot. Stop waiting after three seconds. Rasterization still has no limit.
1038. **Hide local addresses from WebRTC candidates.** Give each candidate a random multicast DNS name and look up those of other peers. Without this, any page can read the address of the machine.
1039. **Enable WebRTC with the other experimental features.** Turn on `dom_webrtc_enabled` in the configuration that the runs use. It stays off by default, and so do transceivers.
1040. **Deny Cache Storage to opaque origins.** They have no storage key, so `has()`, `open()` and `delete()` reject with a `SecurityError`.
1041. **Keep the URL list of a fetched `Response`.** Derive `redirected` from it, so that `clone()` keeps the value.
1042. **Keep the internal response of an opaque `Response`.** Script still cannot read it, but it can be stored or used to answer a fetch.
1043. **Implement `Cache.put()` and `Cache.delete()`.** The storage thread checks a whole batch before it changes anything.
1044. **Implement `Cache.match()` and `Cache.matchAll()`.** Stored bodies are shared with the storage thread rather than copied.
1045. **Implement `CacheStorage.match()`.** Look through the caches in the order they were made, or only through the named one.
1046. **Implement `Cache.add()` and `Cache.addAll()`.** Store the responses together once every body has arrived.
1047. **Leave a stream locked after reading all its bytes.** Releasing the reader let script read a body that `Response.text()` or `Cache.put()` had already used. [Measurements and remaining losses](notes/service-worker-cache-and-fetch.md). Servo does this since the move to `158dd1a988`, so the stage has no patch now.
1048. **Bypass service workers for `importScripts()` in a service worker.** The worker is blocked during the import, so it could never answer its own fetch event.
1049. **Send a service worker the whole request and accept a whole response.** Tell a fallback to the network from a network error.
1050. **Add the `FetchEvent` interface.** Leave out `preloadResponse` and `replacesClientId` until there is something to return.
1051. **Dispatch fetch events and accept a response from `respondWith()`.** Every fetch gets an answer, including when the event is canceled or the worker exits.
1052. **Connect service worker managers to the network through the constellation.** A content process can no longer pose as the manager of another origin.
1053. **Tell the network the service worker registrations of each origin.** It can then match a navigation to the longest scope without asking the manager.
1054. **Let service workers handle navigations.** Check each redirect hop, and wait only for a worker that listens for fetch events.
1055. **Set the controller of a document in the scope of a service worker.** It is set before parsing starts, so the first script can see it.
1056. **Let the controller of a document handle its subresources.** Pages without a controller that listens for fetch events do not wait.
1057. **Answer the fetches of a service worker that has crashed.** Requests in progress fail, and later ones use the network.
1058. **Send requests with a body to the network instead of a service worker.** The worker cannot see the body yet, so `fetch(event.request)` would send a form submission without its data. [Measurements and remaining losses](notes/service-worker-cache-and-fetch.md).
1059. **Wait for the parent to render a new frame before sending input.** WebRender records an epoch for a frame before any parent shows it, so a click in a new or newly shown frame could still reach the parent. Also wait for the parent's first display list that holds the frame.
1060. **Do not report a file picker as a WebDriver user prompt.** The specification lists only alert, beforeunload, confirm and prompt dialogs. Servo could not dismiss the picker either, so every command failed while one was open.
1061. **Add `DynamicsCompressorNode`.** Add the node, its parameters and its lookahead delay, and reject the automation rates its parameters do not allow. It does not reduce gain yet. Adapted from [servo/servo#50921](https://github.com/servo/servo/pull/50921) by Kevin Lu. Servo does this since the move to `158dd1a988`, so the stage has no patch now.
1062. **Stop backdrop filters at the backdrop root.** Filter only the content painted inside the nearest ancestor that forms a backdrop root. Adapted from [servo/servo#49419](https://github.com/servo/servo/pull/49419) by Shubham Gupta.
1063. **Apply the effective touch-action of the hit element.** Carry touch-action through the fragment tree and the hit test tags so a restriction on an ancestor limits panning on its descendants. Adapted from [servo/servo#50937](https://github.com/servo/servo/pull/50937) by Euclid Ye. Drop this when the change reaches the pin. Servo does this since the move to `158dd1a988`, so the stage has no patch now.
1064. **Check messages against the origin of the document.** Follow inherited origins for srcdoc and about:blank documents, and let BroadcastChannel work between globals that share an opaque origin. Adapted from [servo/servo#50681](https://github.com/servo/servo/pull/50681) by Jan Varga. Drop this when the change reaches the pin.
1065. **Stream the response bodies of service workers.** A fetch gets the headers at once, each chunk as the worker makes it, and an error if the worker stops halfway.
1066. **Keep the navigation preload state with the registration.** Every `NavigationPreloadManager` of a registration then sees the same state and header value.
1067. **Fetch navigation preload requests.** Send them while the worker starts, and pass the response to `FetchEvent.preloadResponse`.
1068. **Add static routes for service workers.** `InstallEvent.addRoutes()` can send matching requests straight to the network or to the fetch handler.
1069. **Race the network with the fetch handler.** The static route source `race-network-and-fetch-handler` uses the first response and cancels the other fetch.
1070. **Look in the cache for a static route.** The `cache` source can name one cache, and falls back to the network.
1071. **Set the response start time of network fetches.** Resource timing reported zero.
1072. **Measure body sizes for resource timing.** Count the bytes before and after decoding instead of trusting `Content-Length`.
1073. **Send Upgrade-Insecure-Requests to hosts without HSTS.** The check was the wrong way round.
1074. **Abort a fetch when its signal belongs to another global.** Look for the fetch in the global that started it.
1075. **Cancel a fetch when the page cancels its response body.** The network, or the service worker, can then stop sending it.
1076. **Send the chunks of a streamed request body in order.** Each chunk had its own task, and one could overtake another.
1077. **Let service workers read request bodies.** Split the body between the worker and a fallback to the network, and send requests with a body to workers again. [Measurements and remaining losses](notes/service-worker-streams-and-preload.md).
1078. **Form backdrop roots for view transition names.** Expose `view-transition-name` experimentally. Any name other than `none` forms a stacking context and a backdrop root, and flattens 3D transforms. `will-change: view-transition-name` forms the stacking context too. View transitions still cannot start.
1079. **Form backdrop roots for `will-change: mask-image`.** A mask forms a backdrop root, so naming it in `will-change` does as well.
1080. **Treat animated properties like `will-change`.** While an animation or transition is in effect, form the stacking context, containing block or backdrop root that naming its properties in `will-change` would. This includes finished animations with a forwards fill.
1081. **Ignore touch-action where it does not apply.** Skip non-replaced inline boxes and table rows, row groups, columns and column groups when working out the effective touch-action. Corrects `touchactions`. [servo/servo#50937](https://github.com/servo/servo/pull/50937) has the same gap, so drop this when upstream closes it.
1082. **Tell which side an item’s inline-axis baselines are on.** An item in another writing mode can start on the opposite side to its grid. Its `justify-self: baseline` then belongs with the grid’s `last baseline`, and the other way round. Swap the keywords for Taffy, whose names follow the grid’s sides. The fallback alignments are `safe`, as in the specification and Safari, so an item that overflows its column stays at the start edge. `column-fill-reverse-justify-items-003` stops passing. The grid lanes now match Chromium, but its reference is a flex container that still uses the wrong side. Drop when Servo tells Taffy about both sides.
1083. **Align grid items by their baselines in the inline axis.** `justify-self: baseline` and `last baseline` fell back to an edge. Report where the baselines of each item are across the column, and shim the items that share one, in grids and in grid lanes with column tracks. The columns are sized with the baselines of the narrowest layout, then the items are aligned again in their final areas. Items with an `auto` inline margin, or a percentage width in an intrinsic or flexible column, do not take part. As with rows, grid lanes size a column for a baseline that an item placed automatically might share, so it can be too wide. Subgrids do not share baselines with their parent yet. Drop when Taffy aligns baselines in both axes.
1084. **Leave skipped contents out of `innerText`.** An earlier stage left out the contents of `content-visibility: hidden` descendants, but an element that hides its own contents, or sits inside hidden contents, still returned its text. Check the element and its ancestors in the flat tree, so elements slotted into hidden contents are left out too. A `display: none` element there still returns its text content, as the specification says for an element that isn't rendered. The focused list has every URL that mentions `innerText`, `outerText`, `ResizeObserver` or `content-visibility`. Drop when Servo leaves skipped contents out of `innerText`.
1085. **Do not report skipped contents to `ResizeObserver`.** Elements inside `content-visibility: hidden` never change size for an observer. Hold back their observations until the contents are shown, then report the size if it differs from the last one reported. The ancestor walk only runs for an element whose size has changed. Drop when Servo's observer follows skipped contents.
1086. **Animate path data.** `<animate>` and `<set>` can now change `d`, through `from`, `to`, `by` and `values`, with `additive` and `accumulate`. Blend the absolute commands. Paths whose commands differ switch halfway, as other browsers do, and cannot be added to each other. The result overrides the `d` property and the path data in the drawn image. Additive and to-animations start from the attribute, so changing it samples them again. They do not start from a `d` set in CSS, which the animation still overrides. Drop when Servo animates path data itself.
1087. **Let script in a window stop without an exception.** Servo interrupts script when it quits, or when a content process closes its page. A callback stopped this way failed the same assertion that `workerstopped` relaxed for workers. Use the existing `can_continue_running()` check for both. See [the page](../crashes/servo/quit-during-callback.html) and [the counts](notes/script-stopped-in-a-callback.md). Drop this when upstream Servo handles script stopped without an exception.
1088. **Set zoom from `element.style`.** The property only existed in style sheets, because Stylo left experimental properties out of the script interface. It still depends on the zoom preference.
1089. **Zoom initial and keyword border widths.** Stylo skipped the zoom for `thin`, `medium`, `thick` and the initial border, outline and column rule widths, then removed it when script read them.
1090. **Zoom the lengths in matrix transforms.** Scale the translation in `matrix()` and `matrix3d()` and divide the perspective entries, as for `translate()` and `perspective()`.
1091. **Lay out again when only the zoom changes.** Images, frames and SVG use the zoom directly, even when no other computed value changes.
1092. **Keep the zoom out of registered custom properties.** Properties that use them through `var()` apply their own zoom. Reading one back divided it by a zoom it never had. Lengths inside `<image>` values can still include it.
1093. **Rescale every inherited length.** Explicit `inherit` below another zoom copied the zoomed length for types missing from Stylo's list, such as border radii, transforms and grid tracks.
1094. **Remove the zoom from resolved values.** `getComputedStyle()` returned zoomed used lengths for sizes, insets, line heights, grid tracks and transforms.
1095. **Remove the zoom from the client size.** Layout now returns the exact rectangle, so `clientWidth` and similar values round once, after the zoom is removed.
1096. **Use unzoomed scroll offsets and sizes in script.** This covers `scrollTop`, `scrollWidth` and the element scroll methods.
1097. **Report unzoomed resize observer sizes.** Device pixel sizes keep the zoom.
1098. **End the offset parent search where the zoom changes.** Web platform tests expect this, so that `offsetLeft` only covers one scale.
1099. **Zoom the document in an iframe as a whole.** Its viewport gets the unzoomed size and a larger device pixel ratio, and painting scales it into the box. Input, scrolling and intersection observers follow the same scale.
1100. **Give inline SVG an unzoomed viewport.** The image scales to the zoomed box, so percentages and transforms inside it must not include the zoom again.
1101. **Remove the zoom from SVG geometry in script.** This covers `getBBox()` and the lengths of paths and shapes.
1102. **Zoom the natural size used by `object-view-box`.** Its insets already include the zoom.
1103. **Remove the zoom from typed computed values.** `computedStyleMap()` now matches `getComputedStyle()` for lengths.
1104. **Give every document a service worker client.** It keeps the id that was reserved for its navigation, whether it is controlled or not. The constellation checks its origin.
1105. **Add `Clients.matchAll()`.** The constellation lists the active documents of the manager's own origin, so a worker cannot name another one. Workers are not listed yet.
1106. **Add `Clients.get()`.** For a navigation that is still loading, wait until its document is active or gone.
1107. **Add `Clients.claim()`.** The service worker manager checks that the caller is active, then changes the controller of each matching document.
1108. **Drop pages from the session history when a service worker claims or messages them.** They could not react, so going back loads them again.
1109. **Add `Clients.openWindow()`, `WindowClient.focus()` and `navigate()` as rejections.** The first two need a user activation, which a service worker never gets here, and navigation is not supported yet.
1110. **Reject `ServiceWorker.postMessage()` from a removed frame.** It throws an `InvalidStateError`, as other browsers do.
1111. **Make the prototype chain of a global object immutable.** This covers the prototype objects of windows and workers as well as the global itself.
1112. **Let a service worker outlive the document that registered it.** Remember the origin that was checked, so `BroadcastChannel` and storage keep working.
1113. **Name the owner of a `ServiceWorker` object as the source of its messages.** A call into a frame used the caller's document instead.
1114. **Do not prefetch resources for a controlled document.** The response of a service worker is not in the HTTP cache, so the worker got each request twice. [Measurements and remaining failures](notes/service-worker-clients.md).
1115. **Establish and close WebTransport sessions.** Add the `WebTransport` constructor, `ready`, `closed`, `draining`, `close()`, application protocols and `WebTransportError`. The network process runs each session on its own HTTP/3 connection through `quinn`, and the request goes through fetch for CSP, mixed content and blocked ports. Sessions end with their document or worker. See [the notes](notes/webtransport.md).
1116. **Add WebTransport streams.** Open and accept bidirectional and unidirectional streams using the existing Streams code. A script asks the network for each chunk and each incoming stream, and QUIC flow control limits a server that sends more.
1117. **Add WebTransport datagrams.** Send and receive them through queues with a maximum age and length. The network delivers at most 256 that the script has not handled and drops older ones.
1118. **Accept WebTransport servers by certificate hash.** `serverCertificateHashes` replaces the usual verification, so allow only X.509v3 certificates with a P-256 key that are valid now and for at most 14 days. A policy with `connect-src` must contain `'unsafe-webtransport-hashes'`.
1119. **Add request and response headers to WebTransport.** Filter the `headers` option like the headers of a request, and expose `responseHeaders` without `Set-Cookie`.
1120. **Schedule WebTransport streams by send group and order.** Map the order within each group to `quinn` stream priorities. Groups share the bandwidth only approximately.
1121. **Report WebTransport session statistics.** `getStats()` returns the counters of the connection and of its datagrams, and keeps the last values after the session closes. The statistics of single streams are missing.
1122. **Run module service workers as modules.** `register()` ignored `type: "module"` and ran the script as a classic one. A module with top-level await is rejected, and registering again with another type now installs a new worker.
1123. **Compare imported scripts when a service worker is updated.** `update()` only looked at the main script. It now also finds changes in scripts from `importScripts()` and in static module imports.
1124. **Update service workers after a navigation.** Each redirect counts, and so do failed loads and workers without a fetch handler. The update starts a second later, so that it does not compete with the page. The check for workers older than a day is still missing.
1125. **Treat a response body that breaks off as a network error.** Invalid chunks or a body shorter than its `Content-Length` used to end the load as if it were complete. Secure connections that close without notice still count as complete if the length is unknown. [Measurements and remaining failures](notes/service-worker-modules-and-updates.md).
1126. **Measure transformed children of a `no-clip` mask.** `maskgeometry` applied their transform in the coordinates of the containing block instead of from the corner of their own border box, so the mask cut off children that were rotated, scaled or moved along an `offset-path`.
1127. **Use the archaic letter for 400 in Georgian numbering.** [CSS Counter Styles 3](https://drafts.csswg.org/css-counter-styles-3/#georgian) uses U+10F3 here. The rule had the similar U+10E3.
1128. **Use the matching gap for scripts on a stretched base.** Apply the minimum gap below the base to an underscript and the gap above it to an overscript. This follows WPT, Chrome, Safari and the OpenType definitions. The prose in MathML Core swaps the two, so recheck if either side changes.
1129. **Ignore contents when sizing a contained grid.** Size the explicit tracks without items, then lay out the contents at that fixed size. Containment was previously skipped for these grids.
1130. **Shrink orthogonal boxes to the containing block's size.** Measure content sizes against the same definite block size as the final layout. Fall back to the viewport when it is indefinite.
1131. **Fill the content box with a gradient shape-outside.** Size and position the image like a replaced element’s, and clip the shape to that box before adding its margin.
1132. **Ignore the containing block's own anchor name.** The element that generates the containing block is not an acceptable anchor. A descendant with the same name now applies.
1133. **Prefer the last anchor in tree order.** Index the flat tree in order and compare positions when names repeat. The last box laid out is often a positioned one from earlier in the tree. Pseudo-elements keep their layout order.
1134. **Let positioned boxes use anchors nested in earlier ones.** Lay the boxes out in order whenever one has an anchor query. Repeat the full layout when a positioned box with a nested anchor changes, since its siblings may depend on that anchor.
1135. **Follow the scroll offset of anchors inside calc().** Bind the axis when `anchor()` contributes to a calculation. `anchor-size()` alone does not bind it.
1136. **Resolve percentages on an outer svg element against its viewport.** Use the laid-out content box for an outermost `svg` element and its children without a view box.
1137. **Resolve offset paths against their reference box.** Pass the containing block’s padding, borders and corner radii to path resolution. A box without a shape supplies the path itself. The default is the border box.
1138. **Fire dispose before running intercept handlers.** HTML disposes of replaced entries before it commits the navigate event. Chromium 158 still runs the handlers first and WPT does not cover the order. Recheck which event is still ongoing after the listeners run.
1139. **Inherit pseudo-element starting styles from the after-change style.** Keep the element’s style from before its new transitions start. A pseudo-element no longer starts a second transition for the same inherited property.
1140. **Report SVG script elements parsed as HTML.** Return to the parser’s caller at an SVG script end tag or a self-closing tag. Unclosed scripts still do not run.
1141. **Look up custom elements in the registry of the parser's insertion parent.** Tell the tree sink where the next element goes before creating it. Scoped constructors now run during parsing, before the attributes are added.
1142. **Decide what new objects represent before firing load.** Lay out newly connected objects once when nothing else delays the load event, so that a rendered image can delay it.
1143. **Start transitions from the style before container size queries.** Rounds of style and layout for size queries belong to one style change. Restore the transitions and the earlier style before each repeated round.
1144. **Close both branches of a teed byte stream when one holds part of an element.** Closing such a branch throws after erroring it, which the specification asserts cannot happen. Both kinds of tee read panicked. Leave that branch errored and close the other one. See [the page](../crashes/servo/byte-tee-close.html) and [servo#49223](https://github.com/servo/servo/issues/49223). Drop this when upstream handles the exception.
1145. **Move a stylesheet with its element.** `moveBefore()` left the sheet of a `<style>` or `<link>` in its old list, so it kept its old cascade order and removing the element from a shadow tree panicked. Take the sheet out before the move and add it back afterwards, without loading or parsing it again. See [the page](../crashes/servo/style-move.html) and [servo#50379](https://github.com/servo/servo/issues/50379). Drop this when upstream moves the sheet itself.
1146. **Let script stop during a stream's size callback.** `enqueue` asserted that a failed `size()` callback always leaves an exception to error the stream with. There is none when Servo quits or a worker is terminated. Leave the stream alone in that case, and don't throw `undefined` into script from a transform stream. A missing exception still fails while script may run. Windows also need `windowstopped`, because the binding asserts the same thing after `enqueue` returns. See [the page](../crashes/servo/quit-during-stream-size.html) and [the counts](notes/stream-size-stopped.md). Drop this when upstream Servo handles script stopped without an exception.
1147. **Size text fields to their content with `field-sizing`.** Let `<input>` and `<textarea>` use their text for their intrinsic size instead of `size`, `cols` and `rows`. Adapted from [servo/servo#51042](https://github.com/servo/servo/pull/51042) and [servo/stylo#579](https://github.com/servo/stylo/pull/579) by Oriol Brufau. Drop this when the change reaches the pin. Servo does this since the move to `158dd1a988`, so the stage has no patch now.
1148. **Wait for the latest changes to be rendered before sending pointer input.** Hit tests pick the frame from the last rendered display lists, so input sent just after a frame was shown, hidden, moved or covered could reach the wrong document. Ask every document in the WebView for the epoch of its latest display list, then wait until WebRender has rendered those.
1149. **Return from input commands when an event handler opens a dialog.** Actions, Element Click, Element Clear and Element Send Keys waited for the page, but `alert()`, `confirm()` and `prompt()` block it until a later command closes the dialog, so the session hung forever. Stop waiting and leave the dialog to the next command.
1150. **Report input events dropped when a pipeline exits.** A page can remove an iframe while a click in it is still queued. The embedder was never told, so a WebDriver click waited forever. Inactive documents already reported these events.
1151. **Do not focus the document when WebDriver switches frames.** Switching ran `window.focus()` in the frame, so the page saw focus events that no user caused. A page that removed the frame in response also lost the next script result.
1152. **Parse `RTCIceCandidate` strings.** The attributes repeat what the page can already read in the string, so our own candidates show a `.local` name.
1153. **Report `canTrickleIceCandidates`.** It follows the remote description. Our own descriptions now have the `trickle` option.
1154. **Add the `RTCPeerConnectionIceErrorEvent` constructor.** Nothing fires the event yet, because there are no ICE servers to fail.
1155. **Let `RTCPeerConnectionIceEvent` bubble.** Its constructor ignored `bubbles` and `cancelable`.
1156. **Allow `iceCandidatePoolSize` to change before `setLocalDescription`.** The size has no effect yet.
1157. **Add `certificates` to `RTCConfiguration`.** The list has to be empty until there is an `RTCCertificate` to put in it.
1158. **Refuse remote descriptions with invalid ICE credentials or without `rtcp-mux`.** Rejected media sections are exempt.
1159. **Implement TaskSignal and TaskController.** They extend the abort signal and controller with a priority that can change, and share their code for dependent signals. Both are behind `dom_scheduler_enabled`, which the experimental configuration turns on.
1160. **Implement scheduler.postTask().** Each scheduler keeps its own queues and puts at most one task on the event loop. That task runs the most urgent posted task, then goes to the back of the queue. Priorities therefore only order posted tasks, and input, rendering and other tasks keep their place.
1161. **Fire `contentvisibilityautostatechange`.** Track whether each `content-visibility: auto` element is near the viewport, focused, selected or in the top layer. Layout still does not skip its contents. [Measurements and limits](notes/small-timeout-gaps.md).
1162. **Return false from `sendBeacon()` for mixed content.** The network blocks an `http:` beacon from an `https:` page, but Servo still returned `true`. The Beacon specification says to return `true` here, while Chromium, Firefox and Safari all return `false`. [Measurements and limits](notes/small-timeout-gaps.md).
1163. **Load a script-created `FontFace` when text needs it.** A face added to `document.fonts` stayed `unloaded` until the page called `load()`. Layout and canvas text now start the load for the best matching faces. [Measurements and limits](notes/small-timeout-gaps.md).
1164. **Return undefined for a missing maplike entry.** The generated `get()` returned null. [Notes on custom highlights](notes/custom-highlights.md).
1165. **Add `Highlight` and `CSS.highlights`.** Keep the registered highlights and their ranges in insertion order. `highlightsFromPoint()` is still missing. [Notes on custom highlights](notes/custom-highlights.md).
1166. **Style `::highlight()`.** Parse a name or `*`, inherit every highlight property from the same highlight on the parent and return the result from `getComputedStyle()`. [Notes on custom highlights](notes/custom-highlights.md).
1167. **Paint custom highlights.** Paint the background, shadows, decorations and text color of each highlight on text in priority order. A change to a highlight or range repaints without layout. [Notes on custom highlights](notes/custom-highlights.md).
1168. **SVG transform lists.** Add `SVGTransform`, `SVGTransformList` and `SVGAnimatedTransformList` for `transform`, `gradientTransform`, `patternTransform` and the clip path's `transform`, with the two `createSVGTransform` methods. The lists share the existing reflected list code. One strict parser reads the attribute, and invalid text gives an empty list. Drop when Servo exposes these lists itself.
1169. **Live transform matrices.** Writing to `SVGTransform.matrix` turns the transform into a matrix and updates the attribute. A value that is not a finite float, or any write to a read-only transform, puts the old matrix back without an error. Clones and other `DOMMatrix` objects are unaffected. No WPT page covers this, so check it by hand. Drop with the transform lists.
1170. **Serialize an SVG from an inert copy.** Each redraw cloned the `svg` in its own document, so every copied `image`, `img` and handler loaded or ran again. Copies now belong to an inert document.
1171. **Fire `load` at each outermost `svg` in a document.** Like Chromium and WebKit, do it just before the window’s `load`. Nested `svg` elements and other SVG elements get none.
1172. **Start and end SVG animations with any DOM event.** `begin` and `end` accept every event name, on any element with that ID or on the target itself. Only `beginEvent`, `endEvent` and `repeatEvent` worked, and only with an ID.
1173. **Load the image of an SVG `image` element.** `load` and `error` report the real result, `decode()` works, and removing `href` drops the image. Drawing is unchanged.
1174. **Draw the loaded image of an SVG `image` element.** The decoder of an inline SVG cannot fetch, so its copy gets the image as a `data:` URL. A new, broken or removed image redraws each SVG that shows it.
1175. **Keep CSS animations and transitions on elements inside an SVG.** They have no layout box, so they were canceled as not rendered. An animated transform now redraws the SVG.
1176. **Draw the `translate`, `rotate` and `scale` properties inside an SVG.** Combine them with `transform` in the copy that is drawn. [Measurements and remaining losses](notes/svg-load-and-animation-timeouts.md).
1177. **Let scripts set `dataTransfer.effectAllowed`.** The setter changed `dropEffect` instead.
1178. **Return one URL from `dataTransfer.getData("url")`.** It skips the comments and later URLs of a `text/uri-list`.
1179. **Add `DragEvent`.** Scripts can construct it, or create it with `document.createEvent("DragEvent")`.
1180. **Drag elements, links and images with the mouse within a page.** This sends the drag events, and `pointercancel` when a drag starts. [Design, results and limits](notes/drag-and-drop.md).
1181. **Drag selected text, and drop text in text fields.** A press on selected text keeps the selection until the button is released. Builds on `dragsession`.
1182. **Send `select` after the mouse selects text in a text field.** It was only sent when a script changed the selection.
1183. **Send resource entries that do not fit the buffer to observers.** The buffer limit now applies only to the buffer. The early return came from upstream.
1184. **Record resource timing for event sources.** Their entries were dropped along with the kinds of request that have no initiator.
1185. **Add serverTiming to resource and navigation entries.** Parse `Server-Timing` headers as other browsers do. Only secure contexts see them, and a failed timing check hides them.
1186. **Keep the other entries of a document when its current one is replaced.** A replacement after `pushState()` or a fragment change also replaced the document's older entries, so going back changed the URL and loaded nothing.
1187. **Add responseStatus to resource and navigation entries.** Opaque responses, and navigations to or through another origin, report 0.
1188. **Add contentType to resource and navigation entries.** Minimize the MIME type, and hide it wherever the status is hidden. The list of image types moves next to the classifier so that both users share it.
1189. **Record resource timing for HTTP(S) requests only.** `data:` and `blob:` URLs no longer create entries. [Causes, measurements and remaining failures](notes/resource-timing.md).
1190. **Scroll the top element of a shadow tree.** `scroll()`, `scrollTo()` and `scrollBy()` took it for the document's root element and scrolled the window.
1191. **Leave the far edges out of `elementFromPoint()`.** A point exactly on the right or bottom edge found elements outside the viewport, so WebDriver clicked them without scrolling.
1192. **Follow navigation redirects to URLs with credentials.** The check meant for CORS responses stopped them, and the frame never fired `load`.
1193. **Ignore the case of a preload link's `as` attribute.** `as="IMAGE"` loaded nothing and fired no event.
1194. **Select a source after `moveBefore()` into a `picture`.** Moving an `img` or `source` out of a `picture` already did this.
1195. **Update style for `offsetTop` and `offsetLeft` on the body.** They returned 0 without a style update, so a transition that relied on it never started.
1196. **Name the event `evt` in SVG event handler attributes.** These handlers threw a `ReferenceError`.
1197. **Finish the `XMLHttpRequest` error events after `open()`.** Calling `open()` from an `abort` handler on `upload` dropped the request's own `abort` and `loadend`.
1198. **Open links with dangling markup in `target` in a new window.** The invalid name was dropped before that check, so the link replaced the current page. [Causes and measurements](notes/timeout-triage.md).
1199. **Enable Largest Contentful Paint with the other experimental features.** Turn on `largest_contentful_paint_enabled` in the configuration that the runs use. `supportedEntryTypes` already listed the entry type while it was off. It stays off by default.
1200. **Consider an image element again when it shows another image.** Largest Contentful Paint looked at each image node once, so a second `src` never gave an entry. Remember the URLs each node has shown instead. Showing the same URL again still gives no new entry.
1201. **Enable Container Timing with the other experimental features.** Turn on `container_timing_enabled` in the configuration that the runs use. The API is still a proposal. It stays off by default.
1202. **Enable `visualViewport` with the other experimental features.** Turn on `dom_visual_viewport_enabled` in the configuration that the runs use. It reports pinch zoom and its scroll offset. It stays off by default.
1203. **Enable `-webkit-text-fill-color` with the other experimental features.** Turn on `layout_css_webkit_text_fill_color_enabled` in the configuration that the runs use. Text already painted with this color once the property parsed. It stays off by default.
1204. **Enable `CompositionEvent` with the other experimental features.** Turn on `dom_composition_event_enabled` in the configuration that the runs use. Text fields already fired these events, but the interface was hidden. It stays off by default.
1205. **Keep a new image request's URL when an empty `src` came first.** An empty `src` queues a task that clears the URL. If the page set another `src` before it ran, the new image lost its URL. The task now checks that no later update has started. This one also applies without the experimental features.
1206. **Reject views on shared memory in the bindings.** Only `[AllowShared]` arguments may take one, and mozjs panics when it borrows one. `TextEncoder.encodeInto()` allows them, so it stores the bytes atomically.
1207. **Give SpiderMonkey a way to run delayed tasks.** `Atomics.waitAsync()` with a timeout calls it without a null check.
1208. **Expose `Atomics`.** Pages are never cross-origin isolated, so `SharedArrayBuffer` stays hidden and shared memory cannot leave its agent. See [the notes](notes/atomics.md).
1209. **Add preferences for behavior that differs from specifications.** Turn off `compat_beacon_mixed_content_enabled` or `compat_drag_target_enabled` to follow the specification instead. [The list of differences](notes/specification-differences.md) names the rest.
1210. **Skip an SVG `<image>` whose scaled size can’t be represented.** A width of 1e30 or 1e-45 made `usvg` panic, which ended the whole browser. `data:` images could already do this, and `svgimageload` let an image from any URL do it too.
1211. **Support `scroll-padding` and `scroll-margin`.** Parse all of their longhands and shorthands. `scrollIntoView()`, focus and fragment navigation align to the region that the padding leaves clear and include the margin of the target. Page Up and Page Down move by the height of that region.
1212. **Snap script scrolls to `scroll-snap-align` positions.** Collect the snap areas of each scroll container with its spatial tree and choose the end position there for `scrollTo()`, `scrollBy()`, `scrollIntoView()`, `scrollTop` and keyboard scrolls. The properties stay behind the `layout_css_scroll_snap_enabled` preference.
1213. **Keep scroll containers snapped after layout changes.** Follow the same snap areas, or choose the closest ones if they are gone, and tell the renderer and script about the new offset. Focused and `:target` elements win when several areas are aligned.
1214. **Snap when the user stops scrolling.** Wheel and touch scrolls move freely, then animate to a snap position after 100 ms without input and without a finger down. Keyboard scrolls in a snap container animate to the next position. `scrollend` waits for the snap.
1215. **Reveal the rest of a focused element that is cut off.** Focus only scrolled to an element that was completely out of view on an axis. Scroll a partly visible one to its nearest edge if it fits.
1216. **Scroll a text field into view when typing in it.** Editing an input or textarea that was scrolled away left it out of view.
1217. **Add the ScrollTimeline and ViewTimeline interfaces.** Animations on these timelines use percentages for their times and can attach to a named range. Timelines are sampled once per frame from the last layout. This is behind `layout_css_scroll_driven_animations_enabled`, which is off by default. [Design, measurements and gaps](notes/scroll-driven-animations.md).
1218. **Attach CSS animations to scroll and view progress timelines.** Parse `scroll-timeline`, `view-timeline` and `timeline-scope`, and resolve the names in `animation-timeline` after each layout. Script samples these animations instead of the native clock. [Design, measurements and gaps](notes/scroll-driven-animations.md).
1219. **Position keyframes in named timeline ranges.** Accept offsets such as `entry 25%` in `@keyframes` rules and in script, and generate the missing first and last keyframes from the positions on the timeline. [Design, measurements and gaps](notes/scroll-driven-animations.md).
1220. **Draw SVG shapes that script or a scroll timeline moves.** Take a new copy of the SVG fragment when a sample of `element.animate()` or a scroll-driven animation changes the transform of a shape in it. [Design, measurements and gaps](notes/scroll-driven-animations.md).
1221. **Account for sticky positioning in view progress timelines.** Find the scroll offsets where an edge of the subject meets the scrollport while a sticky box, the subject or an ancestor, moves it. [Design, measurements and gaps](notes/scroll-driven-animations.md).
1222. **Support the until-found state of the hidden attribute.** The element hides its contents with `content-visibility: hidden`, or with `display: none` when containment is off, and `hidden` reads as `"until-found"`.
1223. **Do not focus skipped contents.** Neither script nor the Tab key can focus an element inside `content-visibility: hidden`.
1224. **Open hidden ancestors of a fragment target.** Following a link into closed `details` or `hidden=until-found` content opens it and fires `beforematch`.
1225. **Remember `noopener` when a popup changes script thread.** The popup got its opener back when it went to another site. It now also has its own browsing context group.
1226. **Stop scrolling into view at a cross-origin parent page.** A frame could move the page around it, which let either side learn about the other.
1227. **Hide the fragment directive from script.** The part of a URL after `:~:` stays on the session history entry, and `document.fragmentDirective` shows that text fragments are supported.
1228. **Scroll to the text in a `#:~:text=` link.** The match opens closed `details` and `hidden=until-found` content, and a page of another origin cannot use it to search the text. The [rules and limits](notes/text-fragments.md) are in a separate note.
1229. **Support the `force-load-at-top` document policy.** A page that sends it is not scrolled to a fragment or matching text when it loads.
1230. **Fire `change` on `PermissionStatus` when a permission changes.** Prompts, `revoke()` and WebDriver update every status in the page and its dedicated workers. WebDriver now sets the state for all same-origin documents in the script thread, and new dedicated workers start with their owner's states.
1231. **Add `document.hasStorageAccess()` and `requestStorageAccess()`.** Servo never blocks third-party cookies, so both report access in any secure frame that has an origin and may ask for it. The sandbox now recognizes `allow-storage-access-by-user-activation`. [What this leaves out](notes/storage-access.md).
1232. **Open WebSockets over HTTP/2.** When a page already has an HTTP/2 connection to a `wss:` server that accepts WebSockets, open the socket as a stream of that connection with extended CONNECT (RFC 8441). Other sockets keep using HTTP/1.1. See [the notes](notes/websocket-http2.md).
1233. **Connect WebSockets to a server one at a time.** Over HTTP/1.1, wait until earlier handshakes with the same address finish before connecting, as [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455#section-4.1) requires. Sockets that are already open do not hold up others. See [the notes](notes/websocket-http2.md).
1234. **Hold tasks for a page that has just become inactive.** Check again before running each task, because an earlier message in the same batch can deactivate its page. A WebSocket closed in `pagehide` now fires `close` when the page returns from the back/forward cache. See [the notes](notes/websocket-http2.md).
1235. **Let service workers control workers.** A dedicated or shared worker matches a registration by its own URL. One with a `blob:` URL inherits the service worker of its creator.
1236. **Keep unpaired surrogates in cache names.** `DOMString` in Servo replaces them, so two names could open the same cache.
1237. **Read the embedder policy of a response.** Documents and workers get `require-corp` from `Cross-Origin-Embedder-Policy`. Reports and the checks on frames and dedicated workers are missing.
1238. **Check opaque responses that come from a cache.** `match()` and `matchAll()` reject when `Cross-Origin-Resource-Policy` or the embedder policy of the caller blocks one.
1239. **Keep service workers out of insecure contexts.** An HTTPS frame inside an HTTP page, and the workers it creates, load from the network.
1240. **Remember the credentials in a URL.** Later requests to the origin send them, unless the server refused them. Entries still have no realm.
1241. **Reject registration with a `SecurityError` when a policy blocks the script.** The specification makes this a `TypeError`. Tests, Chrome and Firefox disagree with it.
1242. **Support the `credentialless` embedder policy.** Cross-origin `no-cors` requests go without credentials, and need no `Cross-Origin-Resource-Policy` header then.
1243. **Load blob workers in sandboxed documents.** Their opaque origin made a `blob:` URL count as mixed content on an HTTPS page.
1244. **Report a blocked service worker script.** The violation event fires on the page that called `register()`.
1245. **Apply the sandbox of a parent to navigations.** A frame inside a sandboxed document has an opaque origin, so no service worker handles its navigation.
1246. **Name the directive that governs `eval()` in violations.** They report `script-src`, even if its source list comes from `default-src`.
1247. **Cache responses to requests with credentials.** Reuse them only for the same `Authorization` header, and keep them off the disk, where the header would be saved too.
1248. **Turn off three differences from specifications.** Each preference covers one: the `SecurityError` for a blocked service worker script, `blob:` URLs with an opaque origin, and forgetting refused credentials.
1249. **Copy and cut through `execCommand()`.** The page needs user activation, and its `copy` and `cut` listeners can change the data. Script still cannot paste. [Causes, results and limits](notes/clipboard.md)
1250. **Fill the clipboard before the `beforeinput` event of a cut.** Canceling that event now only keeps the content in the page.
1251. **Store `dataTransfer` and the target ranges in `InputEvent`.** The constructor used to ignore both.
1252. **Cut and paste text in editable content.** Both fire `beforeinput`, which can cancel the change, and `input`.
1253. **Keep “select all” inside the editing host.** Ctrl+A in editable content used to select the whole page.
1254. **Carry HTML on the clipboard.** Copying or cutting part of a page keeps its elements, and `paste` listeners can read them.
1255. **Paste HTML in editable content.** Scripts, event handlers, frames and `javascript:` URLs are removed before the nodes reach the page.
1256. **Paste without formatting.** Ctrl+Shift+V gives the page and the editing host only the text.
1257. **Move the selection into an editing host when it is focused.** It used to stay where it was if anything else was selected.
1258. **Add the `BarProp` objects such as `window.locationbar`.** `visible` is false in a popup, which `window.open()` now detects from its features. The flag follows the window to another script thread. `compat_window_bars_enabled` covers two places where WPT and the specification disagree. [Measurements and remaining failures](notes/window-bars.md).
1259. **Fire the unload events when a frame is removed.** Removing a frame destroyed its documents silently. Ask each active document in the subtree to unload, parents first, before closing its pipelines. The events fire just after the removal, so removal still runs no script. Chrome, Firefox and Safari fire them during the removal. The specification fires none.
1260. **Let blank windows fire `pagehide`.** The initial `about:blank` document never fires `pageshow`, so it was not marked as showing, and closing or removing it fired only `unload`.
1261. **Deliver messages from a frame that has been removed.** `postMessage()` from the unload handlers of a frame in another event loop was dropped because its pipeline had closed. Send it with a null `source`.
1262. **Do not reuse a window that is closing.** `window.open()` with the name of a window that had just been closed returned the old window.
1263. **Add `document.onvisibilitychange`.** The event fired but the event handler attribute was missing.
1264. **Add preferences for three differences from the policy specifications.** `styleerrorevent`, `javascripturltarget` and `prefetchpolicy` use them. [All such preferences](notes/specification-differences.md).
1265. **Report resource timing for failed fetches.** A blocked request had no entry, and other failed requests had no start time. The entry only shows when the fetch started and ended.
1266. **Check prefetches against the policy.** No policy blocked a prefetch. The URL must now match `default-src` or another directive that controls fetches, also after a redirect. [Details](notes/csp-violation-reports.md#prefetches).
1267. **Fire `error` at a `<style>` element that a Content Security Policy blocks.** The violation was already reported, but the element stayed silent.
1268. **Report an `<object>` or `<embed>` that has a type but no URL.** `object-src 'none'` or an empty list blocks it, although there is no request to check.
1269. **Check policies for an `<embed>` whose type Servo cannot show.** The element still makes no request, but a policy that would have blocked it now reports a violation.
1270. **Report a blocked frame to a parent in another script thread.** The new document looked for its parent in its own thread, so violations for `data:`, sandboxed and cross-site frames were lost.
1271. **Carry the policies of the document that starts a navigation.** A page's `frame-src` now covers frames it navigates with `location`, `window.open()`, links and forms, and the new `about:blank` document inherits the policies.
1272. **Inherit policies in `blob:` and `data:` documents.** They have no headers of their own, so a page could escape its policy by navigating a frame to one. `'self'` keeps standing for the origin the policy came from, although the new document's origin can be opaque.
1273. **Choose the target of a violation event when it fires.** An element can move after its violation, for example out of the fragment that `innerHTML` parsed it in. If it is not in the document by then, the document gets the event.
1274. **Check the policies of the document that a `javascript:` URL runs in.** Only the policies of the document that started the navigation applied, so a page could run script in a frame whose policy forbids it. [Pages that still time out](notes/csp-violation-reports.md).
1275. **Add a web locks thread.** It keeps one lock manager per storage key and gives each lock to the connection that asked for it. When a connection closes, for any reason, its locks and requests go with it. See the [notes](notes/weblocks.md) for the authors of the work this adapts.
1276. **Check the origin of a web locks connection in the constellation.** A content process cannot reach the web locks threads. The constellation refuses a connection for an origin that the process does not host, and keeps private browsing apart.
1277. **Implement the Web Locks API.** Add `navigator.locks` to windows and workers behind `dom_web_locks_enabled`, and turn it on in the experimental configuration. A document that holds or waits for a lock is not kept for back/forward navigation.
1278. **Count the locks of dedicated workers for their document.** A document whose worker holds or waits for a lock is not kept for back/forward navigation either.
1279. **Keep unpaired surrogates in lock names.** `DOMString` replaces them, so two different names could share a lock. Take and return names as JavaScript values until it no longer does.
1280. **Let pages stop, disable and clone tracks.** Add `stop()`, `readyState`, `enabled`, `muted`, `label` and the event handlers to `MediaStreamTrack`, and give every clone its own id and state. `enabled` does not silence the media yet, and `muted` is always false. A device closes when its last live track stops or its document unloads. The way the source leaves the pipeline is based on [servo#49989](https://github.com/servo/servo/pull/49989) by Mrinal Joshi. See [the notes](notes/media-capture.md).
1281. **Give media streams an id and active state.** Add `id`, `active`, `onaddtrack` and `onremovetrack` to `MediaStream`, add `MediaStreamTrackEvent`, and clone the tracks along with the stream. Nothing in Servo changes a page’s stream yet, so only pages fire these events.
1282. **Report basic track settings.** Add `getSettings()` and `getCapabilities()` to `MediaStreamTrack`. Canvas tracks report the size of their canvas, and capture tracks report nothing yet.
1283. **Stop media streams from holding the load event.** A stream does not have to deliver a frame for the page to load. Before, `srcObject` set to a stream without frames delayed the event forever. `compat_media_stream_load_event_enabled` turns this off.
1284. **Enable canvas capture with the other experimental features.** Turn on `dom_canvas_capture_enabled` in the configuration that the runs use. The tracks do not carry frames yet.
1285. **Give `navigator.mediaDevices` its own preference.** `dom_media_devices_enabled` takes over from `dom_webrtc_enabled`. It is off by default and on in the experimental configuration. Hide the attribute on insecure pages too.
1286. **Ask before opening the camera and microphone.** `getUserMedia` asks for each kind and rejects when it is denied, dismissed or unanswered, or when a device is missing. `enumerateDevices` shows names and ids only after a capture of that kind. Only frames that share the top-level origin can use either. Based on [servo#49989](https://github.com/servo/servo/pull/49989) by Mrinal Joshi. See [the notes](notes/media-capture.md).
1287. **Let tests grant capture automatically.** `dom_media_devices_testing_grant_permission` answers the prompts that the runner cannot. It is off by default and not part of the experimental configuration. Only `wpt-prefs.json` sets it.
1288. **Name the site in permission prompts.** Pass the requesting origin to the embedder and show it in servoshell’s dialog. This covers every permission.
1289. **Give each site its own device ids.** Replace the names that the media backend uses with random ids for each origin. They last as long as the process.
1290. **Stop tracking when a parent first shows each frame.** This backs out stage 1059. Stage 1148 waits for the latest display list of every document in the WebView, including the parent, so the earlier wait has no effect. The change around `zoomiframe` was merged by hand.
1291. **Keep a file system for each storage key.** The client storage thread stores the tree of files and directories in SQLite and names the contents on disk with generated ids, so no name from script becomes part of a path. Nothing uses it before `opfsdirectories`.
1292. **Add navigator.storage.getDirectory() and directory handles.** The preference is `dom_origin_private_file_system_enabled`, which the experimental configuration turns on. Handles hold a path and every operation runs in the storage thread for the origin of its connection. Opaque origins get a `SecurityError`.
1293. **Iterate over directory handles.** Add `entries()`, `keys()` and `values()`, and let the bindings generator accept asynchronous iterators over pairs. Each step asks for the first name after the last one, so entries can come and go in between.
1294. **Add FileSystemFileHandle.getFile().** The storage thread registers the file with the file manager directly, in the same process. Content processes only receive the id of the resulting `File` and cannot register paths.
1295. **Stop reading a sliced file at the end of the slice.** A slice of a file on disk returned everything after its start. Only files that a user picked could show this before `opfsgetfile`.
1296. **Add FileSystemFileHandle.createWritable().** Writes go to a copy that replaces the contents when the stream closes. Writers share a lock that blocks removal and `createSyncAccessHandle()`, and writes count towards the quota of the origin.
1297. **Set the origin and source of messageerror events on windows.** A page can then tell who sent a message that it could not read, such as a file system handle from another origin. A broadcast channel’s event gets the origin too, taken from the same patch in #405.
1298. **Serialize file system handles.** They can be sent with `postMessage()` and stored in IndexedDB. A handle from another origin fails to deserialize.
1299. **Add FileSystemFileHandle.createSyncAccessHandle().** Dedicated workers can read and write a file in place under an exclusive lock. Each call blocks the worker until the storage thread replies. See [the notes](notes/origin-private-file-system.md).
1300. **Animate transforms.** `<animateTransform>` interpolates the arguments of one function, and an additive animation appends that function to the underlying list. The result feeds `animVal`, the computed `transform`, `getBBox` and the drawn image. It overrides a `transform` set in CSS unless that is important, as other animated properties do. Changing the base attribute samples again, even when the animation is paused or frozen. HTML content clipped by an SVG path ignores animated transforms on that path. Drop when Servo animates transforms itself.
1301. **Add `getCTM` and `getScreenCTM`.** Each walks from the outermost `svg` element inwards through viewports, view boxes and transforms. `getScreenCTM` starts from the content box and its transform to the viewport in layout. Both return a matrix for elements outside the document, as other engines do, although the specification says null. Rounding errors from quarter turns are removed, because content compares the result with exact values. Drop when upstream Servo has both methods.
1302. **Animate elements along a path.** Add `<animateMotion>` and `<mpath>`. The motion is a matrix in front of the element's own transform, so `getCTM`, the `getBBox` of ancestors and the drawn image see it, but `animVal` and the computed `transform` don't. Queries work it out again each time, because the path can depend on the style of another element. A moveto after the first one is not a point for `calcMode`, as in Firefox and Safari. Drop when upstream Servo supports motion animation.
1303. **Pan with `currentTranslate`.** `SVGSVGElement.currentTranslate` returns one live point. Writing to it moves everything the outermost `svg` draws, outside its `viewBox`, without moving its box. A new image is drawn with the pan as its root transform, and `getScreenCTM` includes it. A nested `svg` throws on writes, and the pan returns to 0 when an `svg` stops being outermost. A pan that isn't finite is ignored. Drop when Servo adds `currentTranslate`.
1304. **Scale with `currentScale`.** It scales the drawing about the origin together with the pan, and a scale of 0 draws nothing. A nested `svg` always returns 1 and ignores writes. Gecko, WebKit and web-platform-tests only scale an `svg` that is the root of its document, so an `svg` in HTML stores the value without drawing it differently. The specification does not make that exception, and Chromium does scale there. Drop when Servo adds `currentScale`.
1305. **Include `translate`, `rotate` and `scale` in SVG bounds and matrices.** `svgindividualtransforms` draws them, but `getBBox`, `getCTM`, `getScreenCTM` and `<animateMotion>` only used `transform`. Drawing and these queries now share one function. A `translate` with a percentage counts in the queries but is still not drawn, as for `transform`.
1306. **Draw the computed transform of elements inside an SVG.** Inline SVG is drawn from a copy that keeps the author's CSS. The renderer let that CSS replace the matrix in the attribute, then dropped a value with units such as `rotate(45deg)`. It also ignored `transform: none` from a style sheet outside the SVG. An `!important` transform in a `<style>` inside the SVG still wins, and an element that `use` takes from another SVG keeps its own CSS.
1307. **Interpolate anchor functions.** Animations and transitions between insets, margins and sizes that use `anchor()` or `anchor-size()` no longer jump. The endpoints become a `calc()` mix that layout resolves, so each frame uses the current anchor.
1308. **Include transforms in anchor positions.** An anchor's position is the bounding box of its transformed border box, seen from the positioned box's containing block. A transform that changes or animates without layout now lays out the boxes that use the anchor again. `@supports named-feature(anchor-position-follows-transforms)` is true to match.
1309. **Follow anchors that scroll or stick.** Add the scroll and sticky offsets between a positioned box and its default anchor to the anchor's position, and lay the box out again when they change. Other anchors only scroll along when they share the default anchor's scroll container. Position fallbacks see the scrolled position too.
1310. **Remember the last successful position option.** Keep a fallback until it stops fitting, as recorded at the last rendering update. A change to `position-try-fallbacks` or to a `@position-try` rule in use starts over.
1311. **Hide boxes whose anchor is clipped.** `position-visibility: anchor-visible` now sees anchors that a box between them and the containing block clips or scrolls out of view, and anchors that are hidden themselves.
1312. **Use a popover's invoker as its implicit anchor.** Set the implicit anchor when a popover is shown from a source element and clear it when the popover hides.
1313. **Resolve auto insets to zero with a position area.** `getComputedStyle()` returned the distance to the containing block instead of `0px` for automatic insets with `position-area` or `anchor-center`.
1314. **Let position areas cover the scrollable containing block.** When the containing block is a scroll container, `position-area` divides its whole scrollable area. Without an area, position options have to fit the part that is scrolled into view.
1315. **Wait for modules that use top-level await.** A module script whose evaluation was still pending reported an uncaught exception of `undefined`. Report the reason only if the evaluation promise is rejected.
1316. **Keep overflowing boxes in the original containing block.** With `position-area`, a box that is too large for its area shifts to stay inside the containing block that the area was selected from.
1317. **Measure position options with content-based sizes.** Such an option never counted as fitting. Lay it out to find out, and start from the static position when both insets are automatic. Each box has a limit of 256 measurements per layout, since every nesting level multiplies them.
1318. **Find offset parents outside a shadow tree.** The search for `offsetParent` stopped at the shadow root. It now continues from the host.
1319. **Expose resolved anchors in `computedStyleMap()`.** Read the style that layout chose for a box with anchors or position options, as `getComputedStyle()` does.
1320. **Attach boxes that are rebuilt in place.** Their new children had no parent, so a change to an anchor below them didn't reach the box that has to be laid out again.
1321. **Collect only the nodes in a range.** `Range.getClientRects()` returned the rest of the document for a range inside one node. It now has the elements and text that the range contains or starts and ends in.
1322. **Scroll reversed flex containers from their start.** The overflow of `row-reverse`, `column-reverse` and `wrap-reverse` containers extends the other way, so scroll positions there are negative. Sticky boxes use the start of the scrollable area as their limit.
1323. **Use transformed ancestors as offset parents.** `offsetParent` now returns any element that is a containing block for absolutely positioned descendants. It returns nothing for elements in the top layer, which a preference turns off.
1324. **Position boxes in inlines that span lines.** The containing block runs from the start of the inline's first fragment to the end of its last. Absolutely positioned boxes wait for the last line. If a line clamp discards the end of the inline, they use the next containing block.
1325. **Lay out positioned boxes in tree order.** A fixed box inside another one was laid out after its parent's later siblings, and right-to-left lines reversed the order, so these couldn't use its anchors. Fixed boxes that use an anchor themselves still wait.
1326. **Watch position rules in shadow trees.** A change to a `@position-try` rule in a shadow tree's stylesheet now lays out the boxes that use it.
1327. **Stick boxes that have transforms.** A sticky box with a transform scrolled away because its sticky frame was inside its own reference frame, where there is nothing to scroll.
1328. **Find the rectangles of text nodes.** Text fragments don't know their position, so a range that selected a text node had no rectangles for it. Look them up from the box that contains the text. Partially selected text still returns the whole node.
1329. **Include blocks in the size of inline anchors.** An inline anchor with a block inside only counted its text. The whole width and height of the anonymous block around it are now part of the anchor.
1330. **Resolve anchors again after a restyle.** Layout stores the resolved insets and the chosen position option in the fragment's style. A change that only repaints, such as a new color, replaced them with the unresolved ones, which painting and `getComputedStyle()` then used.
1331. **Give buttons square corners.** Other browsers only round the corners of the native button, so a button with an author background and no border fills its whole box there. Our stylesheet kept a radius of 2px.
1332. **Return the first of several empty rectangles.** `getBoundingClientRect()` on an element or a range used the last one when all of them had no area, such as for an inline box that only contains a block.
1333. **Lay out `::backdrop` with its element.** The backdrop is next to its element in the top layer. When a dialog or popover changed, a layout that started there gave the backdrop its new style but did not lay it out. A change to the backdrop alone still waits for the next layout, because Stylo reports no damage for it.
1334. **Drop the boxes of an element that a counter pass finds hidden.** The pass marks the path to the element it starts from, but it returned early when that element had `display: none`. Hiding the only list item or counter on a page left its boxes behind until another change.
1335. **Put a leading float at the top of its line.** When no break is allowed between a float and the text after it, Servo treated the float as following that text. A float that didn’t fit beside the text then went below the line. Check whether any content of the line comes before the float instead.
1336. **Start a line at its text, not at removed spaces.** Moving the selection by lines counts characters from the start of the line. When spaces were removed there, layout mapped that start to before the spaces, or to whichever side a binary search found. Use the side with the text.
1337. **Remove spaces at the start of a line before shaping.** Servo shaped a collapsible space together with the text after it and removed it later. A font with a legacy `kern` table can move the first letter for that pair, so the text ended up a fraction of a pixel away from the same text without the space. See [the counts](notes/css2-focus.md).
1338. **Keep a space that follows a no-break space.** Only spaces, tabs and line breaks collapse with the next space, so U+00A0 must not count as one of them.
1339. **Add clearance next to a float whose position isn’t settled yet.** Without clearance, the top margin of the element can collapse with that of its parent and also move the float down. The element is then never past the float, so it needs clearance even if its hypothetical position suggests otherwise.
1340. **Ignore floats without any width, unless another float is there.** A float with a width of 0, or with a negative margin that cancels it, doesn’t make content avoid it. Its edge still counts for content that is also next to a float that does take space, which is what other browsers do.
1341. **Fit only the border box next to floats.** A block formatting context moved below a float if its end margin didn’t fit. Let that margin overflow the containing block instead.
1342. **Nest quotes across elements.** Each box started again from the outermost quotation marks. Track the depth in the pass that already resolves counters, in document order and scoped by style containment. Pages that use `open-quote` or `close-quote` now run that pass.
1343. **Fix backgrounds of table rows and columns to the viewport.** `background-attachment: fixed` on a row, column or group used the area of the table part.
1344. **Put the end border of a bidi inline box on its last piece.** Reordering can split an inline box into several pieces on a line. The end margin, border and padding belong after the last one in visual order, even if the end of the content is elsewhere.
1345. **Grow a line upwards for `vertical-align: bottom`.** A box taller than the rest of the line grew the line below the baseline. Other browsers grow it above, which also moves the baseline. `first-line-pseudo-013` stops passing here because its `::first-line` selector was invalid; `firstline` makes it valid.
1346. **Keep text that has no first letter.** With a `::first-letter` style, text made only of spaces or punctuation disappeared.
1347. **Look for `::first-letter` only in the first line.** A preserved line break before the letter puts it in the second line.
1348. **Move outside list markers past floats.** A marker stays beside its list item when a float that comes before the item pushes the line. Floats inside of the item don’t move it.
1349. **Resolve percentage heights in cells against the final row.** Lay out a cell again when its contents depend on its height and the cell or its table has a definite height. An empty input that fills a cell this way now also covers the line height of the cell, so one assertion of `percentage-sizing-of-table-cell-children` changes.
1350. **Keep letter and word spacing out of bullets.** Other browsers draw symbol markers without them, so the spacing between the bullet and its item stays the same.
1351. **Use the `charset` of a stylesheet link.** Without an encoding in the HTTP headers or an `@charset` rule, use the one from the link, and else the one from the document.
1352. **Style the first line with `::first-line`.** The rest of the paragraph keeps its own styles. The pseudo-element can sit on an ancestor block. It is on with experimental features (`layout_css_first_line_enabled`). `text-transform` and `text-wrap` have no effect in it yet, and it does not reach a block inside of an inline box. MathML containers have no first line. `text-decoration-color-selection-pseudo-01` stops passing, but it only passed because no part of it was supported. The same goes for `first-line-first-letter-pseudo-elements-003` in MathML: the red line that it rules out is the paragraph’s own first line, and Chromium paints it too.
1353. **Let `::first-letter` inherit from the inline box around it.** The first letter took inherited styles from the block, even inside of a styled inline.
1354. **Find `::first-letter` inside nested blocks.** The first letter of a block can be in its first child block. Text controls are excluded.
1355. **Put lines below the margin before them when next to floats.** After a block inside an inline box, the next line looked for space at the position from before the block’s margin.
1356. **Align an inline table by the contents of its first row.** When no cell aligns to the baseline, use the lowest content edge of that row, not the bottom of the table.
1357. **Draw collapsed borders to the outer edge.** The outer borders of a table left a gap where the first or last row or column has no size.
1358. **Position absolutes against the inline box around them.** An absolute inside of a float or block ignored a positioned inline box between it and the block container.
1359. **Give an inline box around a block the area of the block.** `getClientRects()`, hit testing and outlines now include that part of the inline box. Its background and borders still don’t show there.
1360. **Paint table captions over the grid.** A caption with a negative margin went below the background and borders of the table. When the root element is a table, its grid no longer has a separate stacking context.
1361. **Place isolated text next to its neighbours in visual order.** Reordering skipped the level of the isolate itself, so an isolate between right-to-left text could end on the wrong side.
1362. **Fit the `viewBox` of an inline SVG to its whole content box.** Contents outside of the view box stay visible, as in other browsers.
1363. **Read a positive font descender as a distance below the baseline.** Some fonts have the wrong sign there. HarfBuzz corrects it as well. Linux and Android only.
1364. **Merge empty columns at the end of a table.** A `<col>` without cells or a width added border spacing to the table. Adding or removing the width from script builds the table again.
1365. **Move boxes with negative margins below floats that fill the line.** Matches Chrome on `floats-wrap-bfc-with-margin-001` and `-001a`, but `-006` and `-007`, which Servo passes and Chrome fails, ask for the opposite.
1366. **Survive a preload without a URL.** `Link: <>; rel=preload; as=style` stopped the page’s script thread on an assertion. [Causes and measurements](notes/headers-modules-and-canvases.md).
1367. **Preload modules from a `Link` header.** Chrome, Firefox and Safari do, though the HTML specification gives the header no steps. Turn it off with `compat_link_header_modulepreload_enabled=false`. [Causes and measurements](notes/headers-modules-and-canvases.md).
1368. **Clone `WebAssembly.Module` objects.** `postMessage()` and `structuredClone()` threw. A receiver outside the agent cluster gets `messageerror`, and storing a module still throws. [Causes and measurements](notes/headers-modules-and-canvases.md).
1369. **Run a worker’s animation frames when the page doesn’t paint.** If the page already had an animation loop that drew nothing, `requestAnimationFrame()` in a worker never fired. [Causes and measurements](notes/headers-modules-and-canvases.md).
1370. **Show each finished frame of an `OffscreenCanvas` on its canvas element.** The element now keeps its own bitmap, updated with the rendering, instead of reading the other canvas while it is drawn. [Causes and measurements](notes/headers-modules-and-canvases.md).
1371. **Transfer an `OffscreenCanvas` made from a canvas element.** A worker can draw to a canvas on the page. [Causes and measurements](notes/headers-modules-and-canvases.md).
1372. **Read `lang` on HTML elements in script.** Servo looked for it on elements with no namespace, so the XPath `lang()` function never matched HTML. [Causes and measurements](notes/headers-modules-and-canvases.md).
1373. **Add `lang` and inherited direction to canvas text.** Text uses the language and direction of the canvas element, also after a transfer to a worker. [Causes and measurements](notes/headers-modules-and-canvases.md).
1374. **Prefetch from a `Link` header.** Only `<link>` elements did. The HTML specification gives the header no steps, but Chrome and Firefox follow it, so `compat_link_header_prefetch_enabled=false` turns it off. [Causes and measurements](notes/headers-modules-and-canvases.md).
1375. **Key agent clusters by origin when a page asks for it.** `Origin-Agent-Cluster: ?1` and `window.originAgentCluster` were missing. `document.domain` then has no effect and modules stay within the origin, but the page keeps its script thread. [Causes and measurements](notes/origin-keyed-agent-clusters.md).
1376. **Break lines around list items in `innerText`.** This covers every block-level element, and an element with `display: contents` adds no breaks.
1377. **Separate paragraphs, blocks and table cells in the text of a selection.** Copying, cutting and dragging used to join them. [The text of a selection](notes/selection-text.md) lists the rules.
1378. **Leave invisible spaces and text out of a selection.** These are collapsible spaces at the start and end of a line, and `visibility: hidden` text.
1379. **Fire the `input` events of a drop before `dragend`.** They used to wait for a later task. Canceling `deleteByDrag` now only keeps the dragged text, so the drop still inserts it, as in Chromium.
1380. **Drop text in editable content.** Text moves inside a document and is copied with Ctrl or from content that is not editable. `beforeinput` can cancel each step. [Plan, results and limits](notes/drag-and-drop.md#dropping-into-editable-content).
1381. **Drop HTML in editable content.** It goes through the sanitizer for pasted HTML. Dragged selections carry their HTML as well as their text.
1382. **Paint layered color fonts on Linux.** A `COLR` version 0 glyph is a stack of single-color outlines, but WebRender's FreeType backend painted only the glyph's own outline, which is often empty. Layout now pushes each layer as text in its color from the font's first palette. `COLR` version 1 glyphs still paint as plain outlines. `webkit-text-stroke-colr-foreground-color-007.html` stops passing. It passed because neither the test nor its reference painted the blue layer. With half-transparent text, each layer now blends on its own instead of the glyph as one image. Drop when WebRender or upstream Servo paints the layers. [How it works, results and limits](notes/color-fonts.md).
1383. **Support font palettes.** Turn on `font-palette` and `@font-palette-values` in Stylo, add `CSSFontPaletteValuesRule` and paint layered glyphs with the selected palette. Changing a rule from script repaints the text without layout. `palette-mix()` is not included. Drop when upstream Servo supports font palettes. [How it works, results and limits](notes/color-fonts.md).
1384. **Paint `COLR` version 1 fonts on Linux.** These glyphs have gradients, transforms and blend modes that WebRender cannot paint, so they were plain outlines, which are often empty. Layout now paints each glyph to an image with the rasterizer that canvas uses, and pushes the image. Limits on pixels and paint operations keep hostile fonts from stalling a page. Drop when WebRender or upstream Servo paints them. [How it works, results and limits](notes/color-fonts.md#version-1-glyphs).
1385. **Accept `tech()` in `@font-face`.** Turn on the function in Stylo and answer it, and `@supports font-tech()`, for what Servo can do with a web font: OpenType features, and layered and version 1 color fonts with palettes on Linux. Sources that need anything else are skipped. Drop when upstream Servo answers for each technology. [What it accepts](notes/color-fonts.md#tech-in-font-face).
1386. **Mix font palettes.** Parse, compute and paint `palette-mix()` in `font-palette`, reusing the grammar and the mixing of `color-mix()`. A value can mix up to 64 palettes in functions nested up to 32 deep. Drop when upstream Servo supports it. [How it works, results and limits](notes/color-fonts.md).
1387. **Animate font palettes.** Interpolate `font-palette` to a `palette-mix()` in animations and transitions, instead of switching halfway. Each frame only repaints. Drop when upstream Servo supports it. [How it works, results and limits](notes/color-fonts.md).
1388. **Look up layered glyph colors in the font’s first palette only.** An index past the end of the palette panicked in `glifo`. That ended the canvas thread for every page, and a page that then read any canvas stopped too. It only happened with an installed font, because the sanitizer rejects such web fonts. A web font whose first palette doesn’t start at color record 0 also painted the wrong colors. See [the notes](notes/canvas-color-glyphs.md). Drop when `glifo` checks the index and adds the palette’s offset.
1389. **Apply `globalAlpha` to layered color glyphs in canvas text.** Their palette colors ignored it in `fillText()`, `strokeText()` and shadows. Each such glyph now fades as one image, so its overlapping layers don’t show through each other. Other text takes the same path as before. See [the notes](notes/canvas-color-glyphs.md). Drop when Vello can fade a glyph run.
1390. **Report a violation of a report-only policy once.** The policy is checked again when the response arrives, which now only reports a response from another URL, such as one from a service worker. That check also uses the redirected request, so an enforced policy with a path no longer blocks a redirect that it allows ([more](notes/report-only-policies.md)).
1391. **Send each report to its `report-to` endpoint once.** A violation was added to the same list twice, so the endpoint and buffered observers got it twice.
1392. **Exempt the insides of controls from the page's style policy.** Servo builds drop-downs, meters, progress bars, sliders, color inputs and `details` from elements with inline styles. A Content Security Policy that forbids those reported violations for each of them and left a `select` without its layout. Inline styles of the page itself are still checked. No focused test changes on its own; `select-csp-style-src-attr.html` needs this once an empty `select` has contents.
1393. **Draw empty `select` elements.** A `select` without children had no contents at all, so it had neither a line of text nor an arrow. One without a selected option showed "0 selected". Give both an empty label that is one line high, and update it when `multiple` is added. `contain-layout-select-001.tentative.html` no longer passes: it hides the arrow with `appearance`, which Servo does not support. An empty disabled `select` now gets the mouse events that other disabled controls with inner elements get, which loses an assertion in `event-propagate-disabled.tentative.html`.
1394. **Apply size containment to `select`.** It was ignored. The box is now as wide as the arrow and its gap, like a `select` without options, and still one line high. An empty `select multiple` no longer says "0 selected", so that both have the same size.
1395. **Replace the entry of a loading page when `Location` navigates it.** The `location` setters, such as `href` and `hash`, always added a history entry, even before the page had completely loaded. They now replace the entry, as `assign()` did. Neither replaces it when the calling window has just had a real click or key press. `scripted_click_location_assign_during_load.html` no longer passes: it expects a scripted click to add an entry, which the specification, Firefox, Safari and Ladybird don’t do. Five pages that change between runs of one build are left out of the pair. servo/servo #51029 adds the click check to `assign()` only; shrink this once it lands.
1396. **Keep the history entry of a loading frame that navigates itself.** The constellation replaced the entry of any frame that hadn’t completely loaded, even when a link, a form or `window.open()` had asked for a new one. It now decides only for navigations that leave the choice open, which is what setting `src` on the frame sends. Five pages that change between runs of one build are left out of the pair.
1397. **Update list markers when only their own style changes.** A `::marker` gets its style while its box is built, so a restyle never noticed a new color, `content` or `text-transform` there. Restyled list items now compare the new marker style with the one its box holds. This includes markers of `::before` and `::after`, and markers that `content: none` had removed.
1398. **Redraw an SVG when the transform of an element inside it changes.** Inline SVG is drawn from a copy that holds each element's computed transform. The elements inside have no boxes, so a rule in a style sheet outside the SVG could start or stop matching one and leave the old copy on screen. The style pass now reports each changed transform, and script makes a new copy.
1399. **Orient markers by the path direction.** At the shared vertex of a closed subpath, use the direction halfway between its last and first segments. Skip zero-length segments and control points that coincide with the vertex. Backported from [resvg 1173](https://github.com/linebender/resvg/pull/1173) by Cees-Kettenis, without its test images. No WPT page changes with this patch alone, so check a closed curve by hand. Drop when Servo uses resvg 0.51. `resvg` does this since the move to `158dd1a988`, so the stage has no patch now.
1400. **Draw one marker for each path command.** Closing a subpath adds a vertex, as does each repeated `Z` and a final `M`. The joints of the curves that make up an arc are not vertices, and neither is the move implied by a command after `Z`. Basic shapes keep a vertex at the end of each segment. Drop when resvg reads vertices from the path data.
1401. **Leave markers out of the object bounding box.** Clip paths, masks and filters with `objectBoundingBox` units use the shape alone. The layer bounds still include the markers so they are painted in full. Drop when resvg makes the same distinction.
1402. **Turn markers to a fixed side when a path goes straight back.** Both perpendicular directions are halfway between opposite segments, and rounding used to pick one. Use the one to the left like Firefox and `markers-orient-002.svg`. Drop when resvg makes the choice independent of the heading.
1403. **Measure a grid's content width without its own width limits.** Taffy returned the grid's `width`, clamped by `min-width` and `max-width`, when Servo asked for its content size. So `min-width: max-content` had no effect beside a smaller `width`, and a flex item with a fixed `width` could not shrink. The height still counts, because it can decide the number of rows. Servo asks with `SizingMode::ContentSize`, which other Taffy layouts keep using as before. Drop when Taffy separates the two.
1404. **Resolve percentage limits when counting repeated grid tracks.** `repeat(auto-fill)` and `repeat(auto-fit)` depend on `min-width` and `max-width`. Floats and inline-level grids already resolved percentages against the containing block when measuring content. In-flow and absolutely positioned grids, and grids that are flex or grid items, now do so too. Orthogonal flex items still ignore them.
1405. **Transfer percentage heights of replaced grid items to columns.** A grid with a definite height sizes its rows and then measures items with an `aspect-ratio` again, so that a percentage height sets their width. Images, canvases and other replaced items use their natural ratio in the same way.
1406. **Resolve the height of a grid when measuring its content width.** The number of rows, and through it the number of columns, depends on the height. Percentages, `stretch` and the height of a stretched flex item were ignored, so a shrink-to-fit grid was as wide as if it had one row. Servo already resolves them for the constraint space, which also keys the cache of content widths. A block size that quirks mode passes through isn't used, because it belongs to an ancestor.
1407. **Tell which side an item’s block-axis baselines are on.** In a vertical grid, an item with the opposite block direction measures its baselines from the other side. Measure them from the grid’s block start, and swap `baseline` and `last baseline` for such an item, as is done in the inline axis. An item without a baseline gets a central one where the grid’s text is upright, and one at the line-under edge in sideways text. Taffy’s own fallback, the block-end edge, stays where it is right, because grid lanes only use it if no item has a baseline. `grid-self-baseline-two-dimensional` loses one assertion, with the same positions as in Firefox and Ladybird: it relies on `-webkit-text-orientation`. In vertical grid lanes with columns, the fallback of an empty item still counts as a real baseline.
1408. **Measure first baselines at the size of the grid item.** They were measured without the item’s own size or its grid area. An item in an orthogonal writing mode was then measured at its minimum size, even with a fixed width and height, and wrapped flex items in a single line. Measure first baselines as last baselines are, and use the definite sizes in grid lanes too. Percentage heights in a row without a definite size are still measured as `auto`. Drop when Taffy measures them this way.
1409. **Select default tracks after the parser finishes a media element.** Honor the user's preferences when a media element leaves the parser's stack of open elements, and wait until then. Turn on default chapters and metadata tracks as hidden. [Measurements and remaining failures](notes/media-elements.md).
1410. **Fire change when a text track's mode changes.** Queue one `change` event on `textTracks` for all the mode changes in a task, and update the active cues.
1411. **Return a text node for an empty cue.** `getCueAsHTML()` returns a fragment with an empty text node when the cue text is empty, like other browsers. The specification does not ask for it.
1412. **Load the poster again when a video changes document.** A video cloned from a template resolved its poster against the template's inert document, so the poster never appeared.
1413. **Throw for indexed writes to read-only lists in strict mode.** Interfaces with an indexed getter and no indexed setter ignored `list[0] = x`. Reject it in the generated bindings, as Web IDL requires.
1414. **Store the class of cue elements as tokens.** Layout panicked on any rendered cue with a class, such as `<c.red>`, and on a fragment from `getCueAsHTML()` with one.
1415. **Reflect the allow attribute of iframes.** Add `HTMLIFrameElement.allow`. The permissions policy already read the content attribute.
1416. **Clear the active flag and boxes of cues that no longer apply.** Unset the flag when a cue or its track is removed, the track is disabled, its source changes or the media is reset. Remove the cue's boxes too, and show active cues again when a hidden track starts showing.
1417. **Wait for text tracks before reporting future data.** Hold `readyState` at `HAVE_CURRENT_DATA` until the enabled tracks have loaded or failed and the parser has finished the element.
1418. **Do not report cues that have not started as missed.** A cue that ends before it starts was reported as missed on every update until playback reached its start.
1419. **Move to the duration when playback ends.** GStreamer's last position update can be short of the end, so `played` and `currentTime` stopped before `duration`.
1420. **Update the playback position every 20 ms.** GStreamer reported it every 500 ms, so short text track cues came late or were missed.
1421. **Defer lazy audio and video until they are near the viewport.** Add `HTMLMediaElement.loading`. Pause resource selection for `loading=lazy` without delaying the load event, using the observer that images and iframes share. Posters still load at once.
1422. **Ask for a missing media duration again.** GStreamer sometimes has no duration in its first media information. Servo then announced an endless resource and dropped the seek from a media fragment or a `loadedmetadata` handler. [Measurements and remaining failures](notes/media-elements.md).
1423. **Draw bitmap emoji in canvas text.** Vello skipped every glyph that is a PNG image, because Servo left out its `png` feature. The usual Linux emoji font has only such glyphs, so `fillText()` painted nothing for an emoji. `globalAlpha` fades each image as it does a layered glyph. A web font can’t supply these images, because the sanitizer removes them. See [the notes](notes/canvas-emoji.md).
1424. **Share the decoded images of emoji in canvas text.** `glifo` decoded the PNG image again for each emoji it drew, and kept every copy until the canvas was painted. Each thread now keeps up to 16 MB of decoded images. Drop when `glifo` reuses decoded images without its glyph atlas. See [the notes](notes/canvas-emoji.md).
1425. **Smooth emoji that canvas text draws small.** The image of an emoji is 136 pixels wide, and drawing it at a usual text size skipped most of its pixels. Its size is now halved as often as possible first, averaging the pixels. Drop when Vello samples shrunken images smoothly. See [the notes](notes/canvas-emoji.md).
1426. **Scale the ink bounds of bitmap glyphs to the font size.** `measureText()` reported an ink width of 136 pixels for an emoji at every font size on Linux. See [the notes](notes/canvas-emoji.md).
1427. **Keep emoji sequences together in canvas text.** A family, a flag with a joiner, or a keycap was split into its parts. The joiner, keycap and tag characters now stay in the text run of the emoji before them, as in page text. See [the notes](notes/canvas-emoji.md).
1428. **Accept `:-webkit-autofill`.** Parse it as an alias of `:autofill`.
1429. **Send hyperlink pings.** Following an `a` or `area` with a `ping` attribute sends the `Ping-From` and `Ping-To` POST requests. The `dom_hyperlink_auditing_enabled` preference controls this. It is off by default and on with experimental features.
1430. **Reflect the missing HTML content attributes.** Add the IDL attributes that only reflect a content attribute, such as `output.htmlFor` and `img.fetchPriority`.
1431. **Skip nested rows in `table.rows`.** Collect only the rows of the table and of its own sections, and insert and delete against that list.
1432. **Refuse to delete indexed properties.** Deleting a supported index of an object with an indexed getter fails, and throws in strict mode.
1433. **Keep `stepUp()`, `stepDown()` and range values decimal.** Round a stepped value to the number of decimals of the step, so 1 minus 0.1 is 0.9.
1434. **Reset a form that its button does not contain.** A reset button uses its form owner, and a cancelled `reset` event leaves the controls alone.
1435. **Reject a leading plus sign in meter and progress values.** Follow the HTML rules for parsing floating point numbers.
1436. **Reset the textarea selection when its children are replaced.** Setting `textContent` updates the value once, after the removal.
1437. **Keep checked radio buttons when disconnected trees are joined.** Inserting a checked button only unchecks the others in a connected tree. A fragment being parsed does not count as one.
1438. **Fire no `input` or `change` event for a radio button that was already checked.** A click on it only fires `click`.
1439. **Share the `FileList` of a `DataTransfer` with a file input.** The `files` getters return the object that was set.
1440. **Validate a file input after `files` is set.** Update `:valid` and `required` from script too.
1441. **Submit an empty file for a file input without a selection.** The entry list has a file without a name, of type `application/octet-stream`.
1442. **Return the exposed autofill value from `autocomplete`.** Parse the detail tokens for inputs, selects and text areas, and limit the form attribute to `on` and `off`.
1443. **Drop the pending `load` event of an image that changes its source.** A queued event for the old request no longer fires.
1444. **Fire `error` for an image that ends up without a source.** Removing `src` while `srcset` stays, or selecting nothing, reports the failure.
1445. **Match `:read-write` on the inputs the user can edit.** Include password inputs and exclude hidden ones.
1446. **Match `:optional` on every input that is not required.** This includes the types to which `required` does not apply, as in other browsers.
1447. **Let a popover button toggle itself.** A button can be its own popover target, also from inside a shadow tree.
1448. **Show a modal dialog inside a hidden ancestor.** Add `visibility: visible` to `dialog:modal` in the user agent style sheet.
1449. **Return focus from a dialog only if the dialog had it.** Look for the dialog among the ancestors of the focused element, across shadow trees.
1450. **Keep command and toggle events inside the tree of their source.** Honour `composed` in the constructors, and stop the event path where the retargeted source is the parent.
1451. **Stop mouse events at disabled form controls.** `mousedown`, `mouseup`, `click` and `dblclick` do not reach a disabled control or its ancestors. Pointer events still do. Eight assertions of `event-propagate-disabled.tentative.html` stop passing. The page does not wait for events, so they passed when none arrived.
1452. **Put the children of an XHTML template in its content.** The XML parser appends to the template contents.
1453. **Report a module error after the microtasks before it.** Use a rejection handler on the evaluation promise.
1454. **Clear `currentSrc` when an image loses its sources.** The update happens at once and does not wait for a microtask.
1455. **Update a style element when a comment inside it changes.** Any character data child triggers the update.
1456. **Follow a link around a control that has nothing to do itself.** A click runs the nearest activation behavior that acts, so a button without a form still activates the link or label around it.
1457. **Show documents in `embed` elements.** Load HTML, SVG and text in a child navigable, share the sizing and recursion checks with `object`, and add `getSVGDocument()`.
1458. **Navigate a window in another event loop through its `Location`.** Setting `href` and calling `replace()` work across origins. The constellation checks the sandbox of the source first, and like other browsers it doesn't let a sandboxed frame navigate its parent frame.
1459. **Load documents in `frame` elements.** Give each one a child navigable, `contentDocument`, `contentWindow` and its reflected attributes. Framesets still have no layout.
1460. **Keep a form's submissions to different targets.** Calls to `submit()` for other targets no longer cancel each other. A submission by a button still replaces them.
1461. **Update form owners when an ID changes in a shadow tree.** Controls with a `form` attribute follow insertions and removals there too.
1462. **Keep the form owner the parser set when both elements move together.** The parser inserted flag lasts until the owner is reset.
1463. **Ignore typing in read-only and disabled text controls.** Editing keys and input methods no longer change the value. Moving the caret, selecting and Enter still work.
1464. **Select the last selected option of an inserted subtree.** The earlier ones no longer clear it.
1465. **Match `:active` on a pressed label as well as on its control.** Clear both on release.
1466. **Focus the labeled control when script focuses a label.** Labels that are focusable themselves keep the focus.
1467. **Move between radio buttons with the arrow keys.** The next button of the group gets the focus, scrolls into view and is checked.
1468. **Match `:active` while Space holds a button down.** It ends on key release or when the button loses focus.
1469. **Fire `change` when an edited textarea loses focus.** Only edits by the user count, and `:user-valid` starts applying at the same time.
1470. **Convert typed numbers that are nearly valid.** `+1` and `1.` become `1` in the value of a number input, and a second sign after the exponent is refused.
1471. **Choose lazy image sources with `sizes=auto`.** The width of the image box replaces the source size once the image is about to load. `sizes-auto-2d.tentative.html` gains twelve assertions and loses four. Those want a [proposed rule](https://github.com/whatwg/html/pull/13053) for `object-fit: cover`, and passed because the image used the default source size.
1472. **Keep a lazy iframe's new `src` after another navigation.** Navigating cancels the lazy load when it starts, not when the constellation answers. Reloading leaves it alone.
1473. **Update the siblings of an element that gets a shadow tree.** `attachShadow()` keeps the style data of the host, so a class or state change in the same frame still reaches selectors such as `.on + b`.
1474. **Decide on fullscreen when a frame's document is created.** The `allow` and `allowfullscreen` attributes of an iframe apply, and frames of the same origin need neither. `Permissions-Policy` headers and other features are still ignored. `document-fullscreen-enabled-removing-allowfullscreen.sub.html` and one assertion of `navigate-iframe.sub.html` stop passing. They expect a frame with the origin of its container to be denied, which the [specification](https://w3c.github.io/webappsec-permissions-policy/#algo-define-inherited-policy-in-container) allows.
1475. **Do not count list items after a list as part of it.** They belong to their parent, so a `reversed` list no longer starts too high.
1476. **Show the default option after a form reset.** Resetting a `select` updates its text and its validity.
1477. **Run the microtasks of an external module before its `load` event.** The script now starts from a task. It used to start in the microtask that finished loading its graph, where no checkpoint could happen.
1478. **Wrap the submitted value of `<textarea wrap=hard>`.** Lines break after `cols` characters, at a space if there is one. The value that scripts read is unchanged.
1479. **Let embedded content inside a label keep its own clicks.** Clicking `iframe`, `embed`, `details` and media controls no longer activates the label or summary around them.
1480. **Ignore a `tabindex` that is not a number.** It no longer makes the element focusable or counts as -1.
1481. **Check the sandbox when `location` navigates another window of the same origin.** A sandboxed frame could navigate a popup that another document opened.
1482. **Close a dialog's own popover when it is shown as a dialog.** `show()` treated the dialog as its own popover ancestor and left it open. Servo does this since the move to `158dd1a988`, so the stage has no patch now.
1483. **Keep the base URL when a `javascript:` URL replaces an iframe's document.** The new document got `about:blank` as its base URL instead of the one from the document it replaced.
1484. **Copy an inline style before changing it if another element shares it.** Two elements with equal inline styles can share one computed style, and with it the rules of the first. Script then changed the first element’s inline style in place, so the second lost its own the next time it was restyled. In upstream Servo too. See the [inline style note](notes/inline-style-sharing.md).
1485. **Use `font-palette` in canvas text.** Layered color fonts always used their first palette there. `fillText()` and `strokeText()` now use the one that the `<canvas>` element had when `ctx.font` was set, as Chromium does. An `OffscreenCanvas` keeps the default. `compat_canvas_font_palette_enabled` turns this off. Needs `fonttech` and `canvasglyphalpha`. Drop when upstream Servo has it. [Results and limits](notes/color-fonts.md#canvas-text).
1486. **Let the baselines of a table row be outside its cells.** A cell’s contents can overflow it, for example from a box with size containment, and put its baseline below or above the cell. The row took the largest ascent and descent starting from zero, so it grew to reach that baseline. Use the largest of the actual values, as Chromium does. The unpatched pin has the same bug. [Causes and results](notes/pending-assertion-losses.md).
1487. **Leave hidden properties out of the enumerable keys of a proxy.** `for…in` and `Object.keys()` listed properties that are not enumerable on `Location`, `HTMLCollection` and other objects that share this code, such as the `valueOf` that `locationvalueof` adds. The unpatched pin has the same bug. [Causes and results](notes/pending-assertion-losses.md).
1488. **Check the resource policy of frame navigations.** A document whose embedder policy is `require-corp` or `credentialless` blocks a frame response that needs a `Cross-Origin-Resource-Policy` header and has none, on every redirect as well. Net does the check, with the origin and policy of the frame’s container. [Causes and results](notes/pending-assertion-losses.md).
1489. **Open windows while a worker is starting.** A new worker held a lock while it asked the constellation for an id namespace. The constellation takes the same lock to start a script thread, so the browser could stop responding. Release the lock before waiting. [Cause and measurements](notes/webdriver-hangs-reported-as-crashes.md#a-window-opens-while-a-worker-starts). Drop when upstream Servo no longer waits with the lock held.
1490. **Add `requestIdleCallback()`.** One callback runs at a time while the event loop has nothing else to do. The deadline follows the next timer and the next frame. See [the notes](notes/idle-find-event-timing.md).
1491. **Add `window.find()`.** It selects the next match and scrolls to it. Hidden and inert text does not match. No specification defines it, so [the notes](notes/idle-find-event-timing.md#windowfind) compare browsers.
1492. **Trust a click that the user's own action causes.** Pressing Enter on a link or clicking a label fired a `click` that was not trusted. The click now takes its trust and pointer from the event that caused it.
1493. **Add Event Timing.** Observers can get `event` and `first-input` entries, with durations rounded to 8 ms. `performance` also counts events and interactions. See [the notes](notes/idle-find-event-timing.md).
1494. **Add a preference for how `Server-Timing` headers are parsed.** Turn off `compat_server_timing_enabled` to take any text up to the next separator as a name or value, as the specification says.
1495. **Add preferences for three service worker differences.** They cover the validation of a navigation preload header value, `postMessage()` from a removed frame and the source of a message.
1496. **Add a preference for relative `WebTransport` URLs.** Turn off `compat_webtransport_absolute_url_enabled` to resolve them against the base URL, as the specification says.
1497. **Add a preference for the min-content size of single-line flex containers.** Turn off `compat_flex_min_content_enabled` to use the ideal algorithm of the specification. Drop this together with `flexmincontent`.
1498. **Import what variadic interface arguments need in every build.** The bindings for `Highlight` use `native_from_handlevalue` and `DomSlice`, which were only imported with the `testbinding` feature. Without it, `servo-script` did not compile. No page should change. The one page that its saved comparison loses, `custom-highlight-dynamic-container-metrics-003.html`, passed in nine more runs. The similar `-004` failed once in six runs on each build.
1499. **Use the baselines of either sharing group for a grid.** A grid’s first baseline came only from `baseline` items in its first row, and its last baseline only from `last baseline` items in its last row. If the row has none, use the baseline its items share in the other group before falling back to its first or last item. A spanning item only counts in the row where it shares that baseline. Grid lanes with rows use the same code. Drop when Taffy does this.
1500. **Clamp the baselines of scrolling flex items to their border edges.** The baseline of a scroll container stops at its border edges, as in block and inline layout and in grids. Flex layout sets the baselines of its items itself and missed this, both when aligning them and when passing them on to the container. The pair leaves out six pages that change between runs of the same build.
1501. **Don't check the style of an SVG copy against the page's CSP.** Inline SVG is drawn from a copy, and script writes the used transform and animated values to its `style`. A policy without `unsafe-inline` reported that style as a violation of the page. The copy now gets an already parsed style, which skips the check.
1502. **Keep the `transform-box` of CSS inside an SVG when the preference is off.** Without `layout.css.transform-box.enabled`, the computed value is always `view-box`. Since `svgcomputedtransform`, that replaced a `fill-box` in the SVG's own CSS, which the renderer does support, so the shape was drawn in the wrong place. The computed value is now only used with the preference on.
1503. **Draw percentages in the transform of an element inside an SVG.** A percentage needs the reference box, so `translate(50%)` or `translate: 20% 30%` was not drawn. The matrix now uses the same box as `getBBox`. A `clipPath`, gradient or pattern still drops a percentage of its own.
1504. **Let the computed transform win over all CSS in an SVG.** An `!important` transform in a `<style>` inside the SVG replaced the computed matrix. A matrix in that CSS was also drawn when the page's style sheet said `transform: none`, and a rule that matched the root applied twice. `usvg` now lets an important `style` attribute win over the document's sheets. A `use` target in another SVG or inside `display: none` still keeps its own CSS. Drop when upstream Servo draws these transforms.
1505. **Refuse to queue too much on a data channel.** `send()` throws an `OperationError` when more than 16 MiB would wait to be sent, as the specification asks. Chromium has the same limit. libwebrtc closes the channel instead. Drop this when upstream has a limit.
1506. **Add libwebrtc as an optional WebRTC backend.** The Cargo feature `libwebrtc` replaces `rtc` with a prebuilt library, which tracks and media need. It is off by default. See [the results and how to build it](notes/webrtc-libwebrtc.md).
1507. **Update `rtc` to 0.21.5.** Offers whose media sections have different ICE credentials work, and SCTP sends a whole window at once. Give up a failed DTLS handshake after about 8 seconds. Drop the pin once Servo depends on a newer release.
1508. **Use peer-reflexive addresses at once.** `rtc` waits a second before it uses an address that it learned from an incoming check. That is how most peers first appear here, because the check usually arrives before their candidate.
1509. **Release sent data from `bufferedAmount`.** `rtc` counted data until the peer acknowledged it. Patch `rtc-sctp` to release it when it is first sent, and report the amount before sending. Drop the patch when `rtc` does this.
1510. **Use the current document of a shadow root.** A shadow root kept the document it was created in. After its host moved to another document, style changes inside it were never shown, and `adoptedStyleSheets` refused sheets made there. Ask the node for its document instead. The [adoption checks](bench/shadow-style-adoption.html) move a host and then change its styles. Drop when upstream Servo does the same.
1511. **Restyle a shadow tree when its style elements change.** Adding, removing or refilling a `<style>` in a connected shadow root had no effect until something else invalidated its styles. Tell the shadow root, as already happens for linked sheets. See the [style changes](bench/shadow-style-changes.html). Drop when upstream Servo does this.
1512. **Leave adopted stylesheets out of `styleSheets`.** `document.styleSheets` and `shadowRoot.styleSheets` list only the sheets of elements and headers. Developer tools and the check that delays the load event for fonts still count adopted ones. Drop when upstream Servo leaves them out.
1513. **Add and remove adopted stylesheets one at a time.** Assigning a list calls back for each sheet, and every call rebuilt the whole set. Append a new sheet at the end, or remove one that appears once, without touching the others. Duplicates still rebuild the set, because the last copy decides the order. Drop when upstream Servo stops rebuilding.
1514. **Clear adopted stylesheets when a shadow root changes document.** The adopting steps empty both the list used for style and the array that script sees. Drop when upstream Servo runs these steps.
1515. **Resolve the base URL of a constructed stylesheet.** `new CSSStyleSheet({baseURL})` ignored a relative or invalid URL. Resolve it against the base URL of the document, and throw a `NotAllowedError` if that fails. The [URL checks](bench/constructed-base-url.html) cover both. Without the option, use the base URL of the document rather than its address. Chromium has not implemented the option. Drop when upstream Servo resolves it.
1516. **Turn on adopted stylesheets.** Add `dom_adoptedstylesheet_enabled` to the experimental features of servoshell. It covers `adoptedStyleSheets` on documents and shadow roots. The [checks](bench/adopted-stylesheets.html) cover cascade order, sharing and errors. Drop when upstream Servo turns it on.
1517. **Hide internal shadow trees from WebDriver.** Get Element Shadow Root returned the tree that Servo builds for a `select` with options, `input`, `textarea`, `details`, `meter`, `progress` and media controls, and find-from-shadow-root then searched it. Report "no such shadow root" instead. The saved pages don't change, because WPT only checks this on an empty `select` and a `video` without controls, which have no such tree here. `emptyselect` gives the first one a tree and fails `get_element_shadow_root/get.py`. With both patches the page passes.
1518. **Share media device ids between content processes.** Keep the ids that pages see in the constellation. Each process had its own, so with `--multiprocess` two tabs of an origin saw different ids for one camera. No WPT page tests this. The gain in the comparison, `enumerateDevices-with-navigation.https.html`, times out now and then on both builds. See the [multiprocess notes](notes/multiprocess.md).
1519. **Return the font box and the ink box of canvas text in the right fields.** `measureText()` passed the two pairs to `TextMetrics::new` in the wrong order, so `fontBoundingBoxAscent` and `fontBoundingBoxDescent` held the ink box and `actualBoundingBoxAscent` and `actualBoundingBoxDescent` the font’s height. See [the notes](notes/canvas-measure-text.md).
1520. **Combine the bounds of every run in canvas text.** `fillText()` and `strokeText()` dropped the result of the union and kept the first run’s bounds. A pattern that repeats on one axis is clipped with them, so it cut off the later runs. `measureText()` has its own code, which was right. See [the notes](notes/canvas-measure-text.md).
1521. **Always make a fieldset establish a formatting context.** A `<fieldset>` with `display: inline`, `list-item` or a table value now uses a flow root, as HTML asks. Before, an inline one was a plain inline box, and table values made table boxes. Modern flex and grid still apply, and `-webkit-box` still doesn't (stage 740). Drop when upstream lays out the anonymous fieldset content box. The pair leaves out three crash tests that time out in some runs of the same build.
1522. **Add a `MediaRecorder` that refuses to record.** Nothing records yet. `start()` always throws `NotSupportedError`, `isTypeSupported()` is true only for the empty string, and no event ever fires. Sites that find the interface could offer recording and then fail, so `dom_media_recorder_enabled` is off by default and on only in the WPT preferences, not with the experimental features. `BlobEvent` comes with it. The [notes](notes/webrtc-gap-recorder.md) have the plan for real recording.
1523. **Show SVG images as video posters.** Pass the poster to layout as a cached image instead of a raster key, and size it like any other vector image. Drop when upstream Servo paints vector posters.
1524. **Support `background-attachment: local`.** Position the layer in the scrollable overflow area and scroll it with the contents, while still clipping it to the padding box. Drop when upstream Servo parses the keyword.
1525. **Clip SVG content to `clip-path` shapes.** Basic shapes, `path()` and reference boxes on elements inside an inline SVG were lost when it became an image. Keep them in its style and turn them into paths in usvg. Drop when usvg reads basic shapes.
1526. **Space out border image tiles.** WebRender has no `space` repeat, so place whole tiles one by one with equal gaps when a border image asks for it. Drop when WebRender supports the mode.
1527. **Size border images from their slices when the width is `auto`.** Use the natural size of the slice, and fall back to the border width without one. Drop when upstream Servo reads the natural size.
1528. **Support `font-size-adjust`.** Scale each font so the chosen metric matches the requested ratio, including fallback fonts. The property is behind `layout_css_font_size_adjust_enabled`. Drop when upstream Servo has the property.
1529. **Leave the background of inline SVG to its box.** The background was painted by the box and again by the image inside it. Drop when upstream Servo stops serializing it.
1530. **Paint border images on borders without width.** `border-image-width` or `border-image-outset` can give the image an area even when every border is zero. Drop when upstream Servo checks the image area.
1531. **Keep the aspect ratio of rounded background tiles.** When `background-repeat: round` changes one side of a tile and the other is `auto`, scale both. Drop when upstream Servo follows the rounding rules.
1532. **Hold the load event until layout images are decoded.** Images that only styles use, such as those of `shape-outside` or a border, could arrive after `load`. Lay out once before firing the event so they are requested, unless the document has no author styles, `background` attributes or inline SVG. Drop when upstream Servo delays the event for style images.
1533. **Clip boxes to any shapes of a `clipPath` element.** Take the union of its rectangles, circles, ellipses, lines, polygons and paths, each with its own `clip-rule`. Drop when upstream Servo clips to more than one shape.
1534. **Resolve fragment-only `clip-path` URLs in the document.** `url(#clip)` always means the current document, but a `<base>` element or an external stylesheet changed what it matched. Stylo now reports such URLs instead of logging an error. Drop when upstream Servo resolves local URLs.
1535. **Lay out table cells that are orthogonal to their table.** Give a cell in the other writing mode an available size in its own inline axis, and measure its block size for the column. Drop when upstream Servo supports orthogonal cells.
1536. **Align the middle of inline boxes in vertical text.** Half the x-height counts from the alphabetic baseline, which is not the one that upright lines align to. Drop when upstream Servo uses the dominant baseline.
1537. **Support `text-overflow`.** Replace the text that passes the end of a line with an ellipsis or a string when painting. Selection, hit testing and the scrollable area keep the whole text. The start of the line and atomic inlines are still clipped. The property is behind `layout_css_text_overflow_enabled`. An editor with the caret in the line shows all of its text. Boxes with scroll bars are left alone, because the text would stay hidden after scrolling. Drop when upstream Servo has the property.
1538. **Size columns of flex items from their flex base sizes.** An automatic height is the sum of the hypothetical sizes, as in other engines, and a wrapping container takes the longest line. Drop when upstream Servo matches.
1539. **Paint column rules above the border.** A rule wider than its gap covers the border of its container. Drop when upstream Servo paints column rules.
1540. **Clip replaced contents to the curve of the content box.** With padding and a `border-radius`, images were rounded at the padding edge. HTML asks for `overflow-clip-margin: content-box`. Drop when upstream Servo has the same rule.
1541. **Support `x` and `y` on images.** Both give the border edge in the document without transforms, or zero without a box. Drop when upstream Servo has the attributes.
1542. **Break content across columns without height.** A row with a height of zero kept everything in the first column. Use at least a pixel for each column, as other engines do. Drop when upstream Servo has a minimum.
1543. **Flatten transforms inside boxes that end a 3D rendering context.** WebRender flattens at reference frames, so a transform inside a plain table in a `preserve-3d` box still reached the outer scene. Drop when upstream Servo gives such boxes a frame.
1544. **Scroll fixed backgrounds with transformed boxes.** `background-attachment: fixed` means `scroll` for a box with a transform on itself or an ancestor. The root is the exception. Drop when upstream Servo follows CSS Transforms.
1545. **Ignore the `display` of `<br>`.** Other engines always break the line, whether it is a block or an inline block. An author value for `content` still makes it an ordinary element. Drop when upstream Servo does the same.
1546. **Fit vector border images without a size to their area.** An SVG with only a `viewBox` was cut at its default size, which put the slices in the wrong place. Drop when upstream Servo uses the default sizing algorithm.
1547. **Size gradient border images from their slices.** With `border-image-width: auto`, other engines use the slices even for a gradient or color. CSS Backgrounds asks for the border width, so `compat_border_image_auto_width_enabled` turns this off. Drop when upstream Servo does the same, or the specification is followed elsewhere.
1548. **Support the `grid`, `overflow-block`, `overflow-inline` and `update` media features.** Taken from the Gecko side of Stylo, with the same answers. Drop when Stylo shares them.
1549. **Reject a dangling comma in an SVG transform.** The list is invalid with a comma before the first function or after the last one. Drop when svgtypes rejects it.
1550. **Read the color from the `background` shorthand in SVG images.** usvg only knew `background-color`. Drop when usvg reads the shorthand.
1551. **Copy pattern tiles that land on whole pixels.** Filtering blurred the edges inside a tile that needed no scaling. Drop when resvg does this.
1552. **Join nested clipped children of a `clipPath`.** Two children with clips of their own cancelled out where they overlapped. Drop when resvg joins them.
1553. **Lay out SVG images without a size in their viewport.** An image without a `viewBox` was drawn at 300 by 150 pixels and stretched, which turned circles into ellipses. Parse it again for the size it is drawn at, so its percentages use that size. Drop when upstream Servo passes the viewport to usvg.
1554. **Keep the size of capitals next to synthetic small caps.** Only the letters that small capitals replace become smaller, and not digits or capitals. Drop when upstream Servo does the same.
1555. **Support every value of `font-variant-caps`.** Turn on the features that each value names, with the fallbacks to small capitals and synthesis from CSS Fonts. The new values are behind `layout_css_font_variant_caps_all_values_enabled`. Drop when upstream Servo has them.
1556. **Fix the tag of contextual swashes.** `swash()` turned on `cwsh`, which is not a feature. The tag is `cswh`. Drop when upstream Servo has the right one.
1557. **Give capitalized digraphs their titlecase form.** `text-transform: capitalize` turns `Ǆ` into `ǅ`, as in other browsers. CSS Text only changes lowercase letters, so `compat_titlecase_digraphs_enabled` turns this off. Drop when upstream Servo does the same, or the page changes.
1558. **Shape a leading joiner with the letter after it.** A zero width joiner at the start of a text took the first font of the list, so the letter lost its joined form when it came from another one. Drop when upstream Servo picks one font for both.
1559. **Cache fonts per `@font-face` rule.** Rules that share a URL also shared a font, so each could get the `font-feature-settings`, family name or metrics of the other, depending on which loaded first. Drop when upstream Servo keeps them apart.
1560. **Place static positions from the start side of their parent.** An absolutely positioned box in `vertical-rl` text started at the right edge and grew out of its parent, because only the inline direction was compared with the containing block. Compare the physical sides of both axes. Drop when upstream Servo does.
1561. **Let a scrollable `<body>` report its own scrolling area in quirks mode.** `scrollWidth` and `scrollHeight` gave the viewport even when the body was potentially scrollable. Drop when upstream Servo checks it.
1562. **Add a preference that turns off `columnflexsize`.** With `compat_flex_column_size_enabled` off, the automatic height of a column flex container follows the CSS Flexbox algorithm again. It is on by default. Drop together with `columnflexsize`.
1563. **Break a line before an isolated or embedded inline box.** The bidi control characters of the box are not in any text segment, so a break found in front of them was lost. `aaaa <bdi>bbbb</bdi>` never wrapped. The break now belongs to the segment that follows. Upstream Servo has the same bug at the pin. Drop when upstream keeps these breaks.
1564. **Use the left-to-right direction in the bidi isolates of upright vertical text.** `text-orientation: upright` makes the used direction left-to-right in vertical text, but isolated, embedded and overridden boxes still used the computed `direction`. Ruby boxes are isolates, so `direction-upright-002` needs this too. Drop when upstream uses the used direction there.
1565. **Keep the token for the URL of a sliced blob on the slice.** The token that lets a fetch read a blob URL was stored on the parent, which has no valid URL of its own, and then looked up on the slice. Every fetch of such a URL failed. The slice now holds it, and releases its parent when the last token goes.
1566. **Serve the URL of a sliced blob with the type of the slice.** The response had the type of the parent, so a `text/css` slice of an HTML blob would load as HTML.
1567. **Read a slice of a slice within the outer slice.** The file manager added the offsets of nested slices together. This applies once the outer slice has been read, because it then has an entry there. Reads now resolve the slices as fetches have done since `blobrange`.
1568. **Keep the size of a sliced blob after reading it.** Reading a slice, or making a URL for it, applied its offsets to its own length again, so `size` changed.
1569. **Resolve the offsets of a slice of a slice against the outer slice.** `slice()` added both pairs of offsets. The result could reach past the end of the first slice, and negative offsets counted from the wrong end.
1570. **Stream only the slice of a sliced file.** `stream()`, `arrayBuffer()`, `bytes()` and `FileReader` returned the whole file when its bytes were not in memory. The [slice checks](bench/blob-slices.html) cover all six of these patches.
1571. **Allow for binary rounding in `stepMismatch`.** With `step=".1"`, the value `.6` was a mismatch, because the remainder can land just below a whole step as well as just above zero. A large value could also hide a real one, such as `1000000000000.5` with a step of 1. The check now uses the tolerance of `decimalsteps`. No pinned WPT page covers this, so the pair does not change. The patch adds seven cases to `form-validation-validity-stepMismatch.html`, and five of them failed before. It still can't tell that 17 is not a multiple of `3e-15`, which needs exact decimals. Drop when upstream Servo parses these values as decimals.
1572. **Move the `drawImage()` destination when the source is clipped.** If the source rectangle started outside the image, the result had the right size but was drawn at the wrong position. The unpatched pin has the same bug. Drop when upstream Servo fixes it.
1573. **Restyle the siblings of a `:has()` anchor at the top of a shadow tree.** With `.a:has(.x) + .b` in a shadow root, a change to `.x` left `.b` alone when `.a` was a direct child of the root, because such a child has no parent element to restyle from. The restyle now starts from the host, as the test for `of S` already did.
1574. **Leave `:has()` and `of S` alone when only an animation rule is replaced.** Once `:nth-child(… of S)` had been tested in a parent, any child with a pending restyle restyled all of the parent’s descendants, and an animation tick counts as one, so one animated item restyled its whole list on every frame. The same tick on an element inside a `:has()` search restyled the anchor. A restyle that only swaps the animation or transition rule, with no snapshot and no damage, now starts neither.
1575. **Find changes under a `:has()` anchor that the filter rejected.** With `.card:has(img)` and `.card:has(.selected)`, adding `.selected` inside the card changed nothing. From the second `:has()` on an element Stylo tests a Bloom filter of the subtree first, and a rejection skipped the search that flags each element it visits, so a later change there never reached the anchor. A rejection now leaves the same flags on the anchor and, once per filter, on the elements the filter covers.
1576. **Keep custom property names as written in `getKeyframes()`.** A keyframe for `--é` or `--a b` came back under a mangled name. The name was serialized as a CSS identifier, which escapes it, and then defined through a C string, which SpiderMonkey reads as Latin-1. Take the name from the declaration and define it as UTF-16.
1577. **Flush styles before `getAnimations()` on a removed element.** Removing an element cancels its CSS animations and transitions, but their objects only hear of it at the next style flush. `el.remove(); el.getAnimations()` skipped that flush and returned them as still running.
1578. **Ignore a link's style sheet if the link left while it was parsed.** Servo checks that a `<link>` is still in the document when its download ends, then parses the sheet on another thread. A link removed during that time still added its sheet, which kept styling the page. Check again after parsing. Drop when upstream Servo does this.
1579. **Find a new stylesheet's place without scanning the list.** `svgstyle` compared a new sheet's position with every sheet before it, although a new sheet usually goes last. The document and shadow roots now share one search, which checks the end first and then halves the list. It needs the list to be in order, so it goes on top of `linkparse`. Drop when upstream Servo stops scanning.
1580. **Skip form and fieldset updates for controls that were never invalid.** Forms and fieldsets keep a set of their invalid controls. Every control walked its ancestors to update those sets whenever it was added, removed or changed, even if it was in none of them. Remember which controls have ever been in a set and skip the rest. The mark is never cleared, because a radio button can become valid before it leaves its former fieldsets. Drop when upstream Servo has a cheaper way to track invalid controls.
1581. **Use the opener as the referrer of `window.open()`.** The new window has no URL of its own yet, so its first request had no referrer.
1582. **Don't treat the opener of a popup as its ancestor.** An `http:` popup opened from an `https:` page had its own scripts blocked as mixed content.
1583. **Report closed windows in other script threads.** `closed` was always false for a window of another site.
1584. **Keep the name of a popup when it goes to another site.** A window with an opener keeps its name, but the new script thread did not know it.
1585. **Match every `pattern` the linear engine can express in linear time.** Stage 439 sent only patterns shaped like `(\d+)*$` to the `regex` crate, so `([0-9]+)*$`, `(\s+)*$`, `(.+)*$` and `(\d|\d\d)*$` still went to SpiderMonkey, whose match can't be interrupted, and hung the page. The pattern is now rewritten for that crate whenever it uses only groups, alternation, quantifiers, classes, `.` and escapes, with JavaScript's meaning for `\d`, `\w`, `\s` and `.`. HTML asks only whether the whole value matches, so both engines must agree. Lookarounds, backreferences, named groups, `\b`, `\p{…}`, class set operations and surrogate pairs written as two escapes still go to SpiderMonkey, and a pattern that backtracks through one of those can still hang. Drop when SpiderMonkey's matcher can be interrupted or given a step budget.
1586. **Fire `popstate` for every traversal within a document.** Going back to the first entry of a reloaded document fired nothing, so routers kept showing the old page. The new document does not know the state id of its own entry, and the check for a changed id took both for the same entry. [Causes and measurements](notes/library-trial.md#first-patches).
1587. **Apply a `media` attribute that changes while a style sheet loads.** The sheet kept the media list from the start of its request. Angular’s production build loads its main sheet as `media="print"` and changes it from script. [Causes and measurements](notes/library-trial.md#first-patches).
1588. **Give ranges the rectangles of what they select.** `Range.getClientRects()` had no rectangles for text, and often returned those of every element after the range. Return one for each piece of selected text, without a width for a collapsed range, and those of each outermost selected element. [Causes and measurements](notes/library-trial.md#first-patches).
1589. **Separate repeated headers in `getAllResponseHeaders()`.** Two `x-list` headers with `1` and `2` gave `12` in place of `1, 2`.
1590. **Bubble the events of a WebDriver click on an option.** `input` and `change` stopped at the `select`, so libraries that listen on an ancestor missed them. This affects tests, not sites.
1591. **Show the error page when a navigation redirects too often.** Net stopped following at the limit but told no one, so a redirect loop kept the page loading for ever, and nothing else could navigate it. The navigation now gets the network error. [Cause and checks](notes/navigation-redirect-limit.md).
1592. **Count the first redirect of a navigation once.** The navigation listed its first URL twice. `redirectCount` was one too high, and the limit came after 19 redirects where Fetch allows 20. [The count](notes/navigation-redirect-limit.md#the-first-redirect-counted-twice).
1593. **Update a cell with a clamped row span in place.** A cell's row span is cut to the rows left in its row group, and `rowspan=0` becomes that count. The check for a changed span compared the attribute with the cut value, so a text change in such a cell rebuilt the whole table. Keep the attribute's value beside the used one. A cell that is reused when rows are added now starts from the attribute's value again, so `rowspan=0` reaches the new last row. See [the notes](notes/table-rowspan-attribute.md).
1594. **Restyle only the descendants that a sibling change can affect.** `siblingsubtree` restyled every descendant of an affected sibling. Stylo now records the compounds outside the subject that test position, and follows them down from that sibling as it does for a class change. `:has()`, `@scope` conditions, `of S` and `:nth-last-child()` keep the subtree restyle. Styles match a fresh document as often as before on 10,000 [random pages](bench/sibling-invalidation.html), with `of S` and `:has()` on.
1595. **Keep sticky boxes in inline boxes within their containing block.** Servo let line and inline boxes limit a sticky box, so boxes in them never moved. Use the nearest [containing block](https://drafts.csswg.org/css-position/#stickypos-insets) instead. The fragments of one inline box now stick together, and a sticky box inside of another one with the same containing block stays in it too. [Notes](notes/sticky-positioning.md) describe how. Upstream tracks sticky positioning in [servo/servo#18379](https://github.com/servo/servo/issues/18379). Drop when it lands there.
1596. **Keep sticky table parts within their table.** Rows, row groups and the grid limited the sticky cells, rows and headers in them, so a sticky header cell never moved. Their containing block is the table wrapper box. Drop when upstream does the same.
1597. **Keep the start inset of sticky boxes that are larger than their view.** If a box and both of its insets don't fit in the scrollport, the specification [reduces the inset at the end edge](https://drafts.csswg.org/css-position/#stickypos-insets), which depends on the writing mode of the containing block. Drop when upstream does the same.
1598. **Let boxes stick inside of transformed boxes.** Servo ignored `position: sticky` below any box with a transform or another reference frame, unless there was a scroll container in between. Drop when upstream does the same.
1599. **Let boxes stick to the viewport inside of fixed boxes.** Nothing scrolls these boxes, but their insets still apply. WebRender doesn't know the viewport there, so layout works out the offset. Drop when upstream does the same.
1600. **Keep sticky boxes out of the padding at the end of a scroll container.** A box that sticks could move over the padding after the last content. Its containing block is the content box, extended to the scrollable area. Drop when upstream does the same.
1601. **Measure the insets of sticky boxes from the padding of the scroll container.** A box with `top: 0` sticks below the top padding, as in Chromium, Firefox and Safari. The specification measures from the scrollport. `compat_sticky_scroll_padding_enabled` turns this off, as listed in [specification differences](notes/specification-differences.md). Drop when upstream does the same or the specification changes.
1602. **Release the shared tracks of a grid that stops being a subgrid.** The parent grid stores the tracks it shares on the child's box and replaced them only while the child was a subgrid. After `grid-template-columns` changed from `subgrid` to a track list, or the child gained `contain: layout`, the child kept the parent's gap, `start` alignment and line limits from the earlier layout. A style change alone doesn't replace the box, so the parent now clears the tracks of every child that no longer shares an axis before it sizes them. See [the notes](notes/subgrid-changes.md).
1603. **Keep a subgrid's fragment when its parent is only measured.** Measuring a grid passes provisional tracks to its subgrids, and a change of tracks emptied the subgrid's list of fragments. When the parent's own layout then came from the cache, nothing filled the list again, and `getBoundingClientRect()` on the subgrid returned an empty box at the origin. A change of tracks now only marks the subgrid's cached layout as stale. The next layout replaces the fragment. See [the notes](notes/subgrid-changes.md).
1604. **Compute `flex-start` and `flex-end` to `flow-start` and `flow-end`.** Stage 53 added this conversion for `AlignFlags`, but the alignment properties hold it inside three wrapper types whose derived conversion copies the value, so it never ran and `getComputedStyle(el).alignContent` still said `flex-start`. The wrappers now forward to it. `layout_css_display_grid_lanes_enabled` still turns the new keywords off. The static position of an absolutely positioned box in fragmented content accepts `flow-end` as it did `flex-end`. See [the notes](notes/subgrid-changes.md).
1605. **Drop queued and due timers when a document's timers are cleared.** Unloading a document emptied its timers but left the queued timer event valid, which panicked when it ran, and let the other timers of the current batch run. The unpatched pin has the same bug. [Causes and results](notes/cleared-timers.md).
1606. **Add the transport objects.** `RTCSctpTransport`, `RTCDtlsTransport` and `RTCIceTransport` follow the state that the `rtc` backend reports. The answering side is “connecting” until its SCTP association is up. `rtc` calls that state closed.
1607. **Add the candidates of `RTCIceTransport`.** Local and remote candidates, parameters and the selected pair. A candidate that only connectivity checks revealed has no address.
1608. **Give data channels their `id` in time.** The id is known when the transport connects, not when the channel opens, and channels created later have one at once. An id that is in use throws.
1609. **Follow the remote `maxMessageSize`.** Accept messages up to 256 KiB, and throw for longer ones.
1610. **Add `generateCertificate()`.** ECDSA P-256 and RSA keys, with expiry, and use of the certificates in the configuration.
1611. **Add `getRemoteCertificates()`.** It returns the certificate chain of the peer.
1612. **Make `RTCCertificate` serializable.** `postMessage()` and IndexedDB keep the key.
1613. **Add ICE restart.** `restartIce()` and the `iceRestart` option. A connected peer stays connected meanwhile. Patch `rtc-ice` to keep the selected pair in use until the restart has a new one. Drop that patch when `rtc` does this.
1614. **Add `getStats()` for the connection, data channels and transports.** Statistics of candidates hide what script must not know yet. Media has no statistics.
1615. **Make `RTCDataChannel` transferable.** The page that created the channel keeps the connection and relays for the worker.
1616. **Enforce the `webrtc` directive of the Content Security Policy.** `webrtc 'block'` prohibits all candidates, so nothing uses the network and the connection fails. Patch `content-security-policy` with the check.
1617. **Fail the connection when a certificate is refused.** `rtc` only noticed when the handshake timed out, and never on the side that refused. Patch it to report both, and drop the workaround in Servo. Drop the patch when `rtc` does this.
1618. **Close peer connections when their document unloads.** Do not restore such a page from the back/forward cache either, because it would find its connections closed.
1619. **Give data channels their `id` with the answer.** The answer decides which peer has the even ids. Patch `rtc`, which waited for the connection.
1620. **Follow `iceTransportPolicy`.** `relay` was ignored, so the peers connected directly. There are no TURN servers yet, so such a connection has no candidates and fails. A changed policy replaces the ICE credentials with the next offer.
1621. **Allow another provisional answer.** `rtc` refused a second `setLocalDescription()` with a `pranswer`. Patch its state table.
1622. **Queue the messages that waited for a port to start.** Setting `onmessage` or calling `start()` dispatched them at once, before script could add its next listener.
1623. **Restart ICE with the answer, not with the offer.** Rolling back an offer that restarts ICE left a connection that said “connected” but was dead, and a peer that waited five seconds for the answer became disconnected. Patch `rtc` and `rtc-ice` to keep the session until then. Drop the patches when `rtc` does this.
1624. **Refuse descriptions with fewer media sections than before.** An empty offer replaced an open connection without closing its channels.
1625. **Report transports, certificates and statistics from libwebrtc.** The optional backend gains what the entries before this one added to `rtc`. The default build does not change. See [the results](notes/webrtc-libwebrtc.md).
1626. **Let a new channel take the id of one that closed before connecting.** The old channel reset the stream once the peers connected, which closed the new one. Patch `rtc`.
1627. **Send and show the `priority` of data channels.** It was ignored, and the other peer always got the default. Patch `rtc` to pass it on, but not to send in its order. libwebrtc does both.
1628. **Report the DTLS role as soon as an answer settles it.** `getStats()` said `unknown` until the handshake was over. Patch `rtc` to keep the role for its statistics from the start.
1629. **Define `durationThreshold` next to its dictionary.** The bindings generator reads WebIDL files in directory order, which depends on the filesystem, and its parser crashes when a `partial dictionary` comes before the dictionary. `eventtiming` put the two in separate files, so some machines could not build the series. The generated bindings are the same as from an order that worked. Drop when `eventtiming` goes.
1630. **Root optional object arguments while converting later WebIDL parameters.** `argumentobjectroot` skipped optional `object` arguments, which are the first argument of the `ReadableStream`, `WritableStream` and `TransformStream` constructors. A strategy whose `highWaterMark` getter allocates could collect and move that object before the constructor read it, which crashes a build with a debug SpiderMonkey. See [the page](../crashes/servo/stream-strategy-collect.html). The generated code changes in those three bindings only. Drop this when upstream roots `object` arguments, which the generator marks as [servo#6382](https://github.com/servo/servo/issues/6382).
1631. **Release the deferred commit before resuming it.** `navprecommit` kept the cell that holds a deferred commit borrowed while the commit ran, and a commit can run script. The cell is not traced and nothing else borrows it, so no page changes. [The borrow check](#borrows-held-across-a-collection) no longer lists a guard that the series adds.
1632. **Keep the view transition name of a table on its wrapper.** `viewtransitionname` makes a named element a stacking context. The internal grid box inherited the name too, so it was painted over the caption. View transitions name the root element, so this affected every page whose root is a table. Drop when upstream Servo resets the property.
1633. **Check the size and type of texImage3D data.** The byte length was worked out in 32 bits, so a page could pass a 1 KB array for a 4.3 GB texture. The driver read past its end and [crashed the WebGL thread](notes/webgl-3d-textures.md). Use checked arithmetic that includes the unpack layout. Require the array type that matches `type`, refuse flipping and premultiplying, and refuse textures made by `texStorage3D`. A null upload larger than `i32::MAX` bytes reports `OUT_OF_MEMORY`. Drop when upstream Servo checks these sizes.
1634. **Record the size of every generated mipmap level.** `generateMipmap` left out the last level and the depth of 3D textures. The layers of a 2D array don't add levels. Drop when upstream Servo records them.
1635. **Add texSubImage3D from an array.** Check the region against the existing image, and the array, its offset and the unpack layout before reading. Results are in [the WebGL 3D texture note](notes/webgl-3d-textures.md). Drop when upstream Servo implements it.
1636. **Upload images and canvases to 3D textures.** Accept `TexImageSource` in `texImage3D` and `texSubImage3D`, and take each slice from one tall image as the unpack layout describes. A source that is not origin-clean throws before any other check. SVG images still don't upload, as in 2D. Results are in [the WebGL 3D texture note](notes/webgl-3d-textures.md). Drop when upstream Servo implements it.
1637. **Add the source offset of texImage3D.** It counts elements of the array, not bytes. Drop when upstream Servo implements it.
1638. **Add copyTexSubImage3D.** It reads the read framebuffer and refuses to copy a layer onto itself. It does not refuse a multisampled read framebuffer, because Servo doesn't record the sample count. Results are in [the WebGL 3D texture note](notes/webgl-3d-textures.md). Drop when upstream Servo implements it.
1639. **Upload pixel buffers to 3D textures.** Check the range that the layout covers against the size of the buffer. The driver applies the row length and image height, which are reset afterwards. Results are in [the WebGL 3D texture note](notes/webgl-3d-textures.md). Drop when upstream Servo implements it.
1640. **Upload compressed data to 2D array textures.** Add `compressedTexImage3D` and `compressedTexSubImage3D` from arrays, for S3TC only. The forms that read a pixel buffer are still missing. Results are in [the WebGL 3D texture note](notes/webgl-3d-textures.md). Drop when upstream Servo implements it.
1641. **Add WebRTC transceivers and their session descriptions, on libwebrtc.** `addTransceiver()`, receivers, `track` events, stopping and rollback, without media. They stay behind `dom_webrtc_transceiver_enabled`, which is off, and need the `libwebrtc` feature. See [the results](notes/webrtc-gap-tracks.md#step-1-transceivers).
1642. **Add `addTrack()`, `removeTrack()`, `replaceTrack()` and `setStreams()` to WebRTC, on libwebrtc.** Also the `offerToReceiveAudio` and `offerToReceiveVideo` options of `createOffer()`. Tracks are negotiated, but their content is not sent. All of it needs `dom_webrtc_transceiver_enabled`, which is off, and the `libwebrtc` feature. See [the results](notes/webrtc-gap-tracks.md#step-2-local-tracks).
1643. **Link libwebrtc on macOS and Linux arm64.** Add checksums and link settings for three more targets of the optional backend. The default build does not change. See [the platforms](notes/webrtc-libwebrtc-platforms.md).
1644. **Keep the compatibility switches in one table.** Each `compat_*` preference had a field, a default and a checkbox entry in the same places, so any two patches that added one conflicted. Give each switch its own description file and generate the table from the file names. Names, defaults and results stay the same. Drop when no `compat_*` preference is left.
1645. **Share the text search of `window.find()` and text fragments.** Each had its own walk through the page, its own collapsed text and its own search. One module now has all three, and the few differences between the uses are named there. Text fragments find what they did, in time proportional to the page also for text that repeats itself. `find()` now splits words as text fragments do, so `wholeWord` does not find `can` in `can't`. [Sharing the search](notes/idle-find-event-timing.md#sharing-the-search).
1646. **Scroll `window.find()` to the match.** It scrolled to the element around the match, so a match in a tall paragraph could stay off screen. Use the scrolling of text fragments, which asks layout for the rectangles of the text. A match that is already fully visible does not scroll. [Sharing the search](notes/idle-find-event-timing.md#sharing-the-search).
1647. **Inherit the service worker of the creator in documents that are not fetched.** An `about:blank`, `about:srcdoc`, `blob:` or `javascript:` document with the origin of its creator is controlled by the same worker. [Window clients](notes/service-worker-clients.md#window-clients).
1648. **List `about:blank` and `about:srcdoc` documents as service worker clients.** The constellation takes their origin from the pipeline that made them, since that of the URL is opaque. [Window clients](notes/service-worker-clients.md#window-clients).
1649. **Keep the client when a page replaces an initial `about:blank` document.** Its id, message queue and message channel move to the new document along with the window. Messages that arrive early wait for the new document. [Window clients](notes/service-worker-clients.md#window-clients).
1650. **Implement `WindowClient.navigate()`.** The manager checks that the worker controls the client, and the client navigates itself. The promise settles once the new document is active. [Window clients](notes/service-worker-clients.md#windowclientnavigate).
1651. **Throw a `SecurityError` for `navigator.serviceWorker` in a document with an opaque origin.** The specification has no such check, so `compat_sandboxed_service_worker_error_enabled` turns it off.
1652. **Count the ancestors of a focused frame as focused in `clients.matchAll()`.** They have focus too, so they now come before their frames in the result.
1653. **List dedicated and shared workers as service worker clients.** `matchAll()`, `get()` and `claim()` only saw documents. The constellation now lists a worker once it has checked the origin, and tells the service worker manager when the worker ends.
1654. **Let shared workers use their registration.** They did not report it, because the manager never heard when one ended. A registration can no longer replace or drop the service worker that a shared worker still depends on.
1655. **Name the creator in worker script requests.** The requests for the scripts of dedicated and shared workers left it out, so `FetchEvent.clientId` was empty.
1656. **Claim `blob:` URL workers with their creator.** No scope matches a `blob:` URL, so `claim()` left them out although they inherit a service worker from their creator. This differs from the specification, so `compat_blob_worker_claim_enabled` turns it off.
1657. **Control a redirected worker by its last URL.** The fetch of the first URL ends last, and replaced the service worker that matched the final URL.
1658. **Resolve a redirect from a service worker against its own URL.** A worker can answer a navigation with a redirect that it got from another URL. `Location` was resolved against the URL of the navigation.
1659. **Accept a preload response after a redirect.** The preload request kept the URLs that led to it, so its response looked redirected and the page failed to load. Other browsers leave those URLs out, although the specification does not.
1660. **Start the fetch after the service worker in resource timing.** `workerStart` came after `fetchStart`, and was 0 if the worker left the request to the network. The connection and response times were missing.
1661. **Keep the result of the timing allow check in a service worker.** A page could read the `Server-Timing` header of a cross-origin response that does not allow it, once a worker had passed the response on.
1662. **Measure response bodies from service workers.** The encoded and decoded sizes were 0. They stay 0 if the page cannot read the body, and if the timing allow check fails.
1663. **Measure between the rounded times.** The duration of `performance.measure()` came from the exact times, so it could differ by 0.01 ms from the marks that script sees. The precision stays the same.
1664. **Send `Sec-Fetch-Dest: iframe` for a navigation inside a frame.** Only a load that the parent page started had it. A link or form in the frame sent `document`. That also makes mixed content rules apply to it. They go by the pages around the frame, which `compat_frame_navigation_mixed_content_enabled` turns off.
1665. **Keep the origin of a navigation that a service worker passes on.** `Origin` and `Sec-Fetch-Site` described the worker, so a cross-site form post looked same-origin to the server. Net keeps the origin and the redirects, and the worker only gets an id.
1666. **Report resource timing for `importScripts()`.** The times came from a field that nothing sets, so no worker had an entry for its imported scripts.
1667. **Report the times of responses from the HTTP cache.** The request, response and connection times were all 0. The request now starts with the fetch, and the response comes when the cache has it. [Measurements and remaining failures](notes/service-worker-navigations-and-timing.md).
1668. **Send credentials with the images of a style sheet.** An image without CORS was fetched with `same-origin` credentials, so other origins never got their cookies. CSS asks for `include`.
1669. **Wrap text around the alpha channel of a `shape-outside` image.** The image was never fetched, and the float kept its box. The fetch always uses CORS, because the shape lets the page read the image.
1670. **Ignore paths in policies after a redirect.** The check of the response used the redirect count from before the fetch, so a redirect to another path was blocked.
1671. **Ignore paths in policies for the response of a service worker.** A worker can answer with a response from another URL. Blocking it by its path would tell the page where a redirect ended. Origins still count. `compat_csp_worker_response_path_enabled` turns this off.
1672. **Hide the errors of a function from a muted script.** Only errors during the first run of a cross-origin script were replaced with `Script error.`. One thrown later, such as in a listener, gave its message, file and position to the page. Look for the URL of the script, as SpiderMonkey does not mark `new Error()`.
1673. **Show the first image of a multipart response.** `multipart/x-mixed-replace` images always failed. Give the first part to the decoder, with the CORS status of the response, and cancel the rest.
1674. **Label form data files of unknown type as `application/octet-stream`.** They were sent as `text/plain`. RFC 7578 and other browsers use `application/octet-stream`.
1675. **Run microtasks after each listener of a message port.** The event was fired inside a script entry, so the settings stack was never empty and promises only settled after the last listener.
1676. **Match `:target` and `:not()` in SVG images.** `simplecss` skipped both selectors, so an image that uses its URL fragment to choose what to show drew everything. `:not()` takes one compound selector.
1677. **Hide XHR and blob URLs from service workers.** `XMLHttpRequest`, `URL.createObjectURL()` and `URL.revokeObjectURL()` are exposed to windows, dedicated workers and shared workers only.
1678. **Remember imports that fail during an update check.** The new worker’s `importScripts()` then throws a `NetworkError` instead of fetching the script again.
1679. **Apply `ignoreCase` around wildcards.** The `urlpattern` crate compared the fixed text before and after a wildcard or group exactly, and dropped the flag from its regular expressions.
1680. **Let `Clear-Site-Data` clear service workers.** The `storage` and `*` types remove the registrations of the response’s origin at once. `compat_clear_service_workers_at_once_enabled` turns off what differs from the specification.
1681. **Fire no upload events when a service worker responds.** `XMLHttpRequest.upload` reports a body only once a server has received it.
1682. **Move storage keys to net.** Net needs them to find a service worker. The type is unchanged, and `storage_traits` still exports it.
1683. **Add the top-level site to storage keys.** A key also has the top-level site if the document or any of its ancestors is cross-site, as in Chrome. The Storage specification has only the origin, so `compat_storage_partitioning_enabled` turns this off. Nothing uses it yet.
1684. **Partition shared workers by storage key.** The constellation records the sites of the ancestors of each document. Frames under different top-level sites no longer connect to the same shared worker.
1685. **Partition service workers by storage key.** Registrations, workers and clients belong to the origin and, for a cross-site frame, the top-level site. The constellation decides the key, except for the fetch of a navigation or worker script. See the [notes](notes/storage-partitioning.md).
1686. **Check the origin of Cache Storage requests.** Requests go through the constellation, which checks that the client belongs to the process that sent them. Script used to name any origin it liked.
1687. **Partition Cache Storage by storage key.** A cross-site frame and its workers get caches of their own for each top-level site. This needs `partitionedworkers`, or the workers of such a frame would still share the caches of the first party.
1688. **Keep the sandbox when history reloads a document.** Reuse the snapshot of the container's sandboxing flags from the navigation that created the document. A sandboxed frame got its real origin back before.
1689. **Traverse to entries with a hidden URL.** Keep the real URL of a `NavigationHistoryEntry` next to the flag that hides it, so `navigation.back()` to a `no-referrer` document no longer rejects.
1690. **Restore history entries with a document that is loaded again.** Give a discarded document a stable identity, and restore its history state, its `Navigation` entries and their keys.
1691. **Restore the scroll position of a document that is loaded again.** Keep the position and the `scrollRestoration` mode of each entry when the document is discarded, and restore them before its `load` event.
1692. **Restore form controls in a document that is loaded again.** Keep changed text, checkboxes, radio buttons and selections for the same URL and origin, and give them back after its `load` event. A control that cannot be told apart from another keeps its default. Passwords, files and controls with `autocomplete=off` are not kept.
1693. **Call `formStateRestoreCallback` when a document is loaded again.** Keep the state that a form-associated custom element passed to `setFormValue()`, unless it has files.
1694. **Load frames and popups again on traversal.** Discard the document of a frame, or of a page with an opener, when it is navigated away from, unless frames inside it have history entries. A traversal that has to load is now the ongoing navigation in a frame too.
1695. **Keep fetches when `document.open()` has no navigation to stop.** Abort them only while the document is loading or navigating. A refresh that is still waiting does not count.
1696. **Navigate windows in other event loops from `open()`, links and forms.** They did nothing when another event loop had the target's document. They now use the message that `remotelocation` added for `Location`, which checks the sandbox. The [history notes](notes/history-timeouts.md) list the pages and causes for this group of nine.
1697. **Step number inputs with the arrow keys.** Up and Down moved the text cursor or did nothing. They now step the value and fire `beforeinput`, `input` and `change`, as in other browsers. With `step=any` they step by one. [Behavior and measurements](notes/library-trial.md#keyboard-patches).
1698. **Move range inputs with the keyboard.** The arrow keys scrolled the page. They now move the thumb by a step, in the direction of the slider. Page Up and Page Down move it by a tenth of the range, Home and End to its ends.
1699. **Choose an option of a closed `<select>` with the keyboard.** The arrow, page, Home and End keys and typing part of a label now change the selection. Space, Enter, F4 and Alt with an arrow key open the menu. Choosing an option, here or in the menu, now also updates `:valid` and `<selectedcontent>`.
1700. **Fetch links only in documents with a browsing context.** Markup parsed by `DOMParser`, `innerHTML` or `<template>` started its `prefetch`, `preload`, `modulepreload` and icon links, outside the page's Content Security Policy. [Causes and measurements](notes/connection-allowlist.md).
1701. **Do not look for the icon of an error page.** A navigation that a policy blocked still asked the blocked server for `/favicon.ico`. [Causes and measurements](notes/connection-allowlist.md).
1702. **Check requests against `Connection-Allowlist`.** A page can list the only URLs that it and its workers may connect to. The proposal is experimental, so `network_connection_allowlist_enabled` is off by default. Reports are missing, and WebRTC is not blocked. [Causes and measurements](notes/connection-allowlist.md).
1703. **Check navigations against `Connection-Allowlist`.** Links, forms, scripts and middle clicks use the list of the page that starts them, for top-level windows too. A new window starts with the policies of its opener. [Causes and measurements](notes/connection-allowlist.md).
1704. **Check `WindowClient.navigate()` against the `Connection-Allowlist` of the service worker.** The navigation only used the list of the page that navigates, so a service worker could get past its own. [Causes and measurements](notes/connection-allowlist.md).
1705. **Send the messages of a service worker before it is terminated.** A worker reported the end of an event at once, while `MessagePort.postMessage()` sends from a task. If a newer worker was waiting, the old one could be terminated in between, and its last messages were lost. Report the end of an event from the same task queue.
1706. **Upload SVG images to WebGL textures.** Draw the image at the current `width` and `height` of the `<img>`, during the call. A cross-origin image still throws. Results are in [the SVG texture note](notes/svg-textures.md). Drop when upstream Servo implements it.
1707. **Reflect spellcheck, writingSuggestions, autocapitalize and autocorrect.** Scripts can read and set the four attributes. Form controls inherit autocapitalize and autocorrect from their form. Servo has no spelling checker or suggestions yet, so only the attributes change.
1708. **Reflect the old list attributes and the clear attribute of line breaks.** This covers `type` on `li`, `compact` on `dl` and `dir`, and `clear` on `br`.
1709. **Reflect the attributes of frameset elements.** This adds `cols` and `rows`. Framesets still have no layout.
1710. **Reflect the attributes of marquee elements.** Marquees still do not scroll, and `loop`, `start()` and `stop()` are still missing.
1711. **Reflect the link colors of the body element.** `link`, `vLink` and `aLink` work on `body`, and `linkColor`, `vlinkColor` and `alinkColor` on `document`. They do not color links yet.
1712. **Reflect the enterkeyhint attribute.** Unknown values read as the empty string. The hint does not reach the embedder yet.
1713. **Reflect the align attribute of input and legend elements.** The attribute only reflects.
1714. **Follow the HTML rules for parsing and writing floating-point numbers.** Parsing skips ASCII whitespace, accepts a plus sign and ignores what follows the number. Very large and very small numbers are written with an exponent, as in JavaScript.
1715. **Clamp table spans that are too big for the integer parser.** A span above 2³² counts as the largest allowed span, not as 1. Setting a span from script keeps the number in the attribute and clamps only what layout sees.
1716. **Fall back to the default size for a textarea with zero rows or columns.** Setting zero no longer throws.
1717. **Allow a negative width on pre elements.** The attribute reflects as a signed integer.
1718. **Reflect the draggable attribute.** Images and links with an address are draggable by default. Drags started by the user read the same attribute, but keep their own rules for links and images that lack it.
1719. **Keep form owners when an element is given the ID it already has.** The element no longer leaves the document's ID map in between, so radio buttons elsewhere keep their state.
1720. **Extract an origin from worker globals.** `Origin.from(globalThis)` works in workers.
1721. **Implement Element.checkVisibility().** `content-visibility: auto` never skips contents in Servo, so that option has no effect yet.
1722. **Support the remaining keywords of image-rendering.** `optimizeSpeed` acts as `crisp-edges`. `smooth`, `high-quality` and `optimizeQuality` act as `auto`.
1723. **Serialize attributes in other namespaces with their qualified names.** They no longer get an `unknown_namespace` prefix. The parser's own namespaces keep their fixed prefixes.
1724. **Ignore framesets in the document color attributes.** `document.fgColor` and the others read and write them only on a real `body`.
1725. **Serialize the outline shorthand in canonical order.** The width comes first, then the style and the color.
1726. **Treat an empty HTML 4.01 system identifier as missing.** Such a document uses quirks mode.
1727. **Measure canvas text from where it is drawn.** `measureText()` ignored `direction`, so with `rtl` the default alignment gave `actualBoundingBoxLeft` and `actualBoundingBoxRight` for left-aligned text. Use the function that places drawn text. See [the notes](notes/canvas-measure-text.md).
1728. **Accept every range in the capture constraints of a page.** With GStreamer, `getUserMedia` crashed the page when a range had a minimum above its maximum, such as `frameRate: {min: 100, max: 10}`, and ignored one with a single value. The first now finds no device. The dummy build does not change.
1729. **Play a video stream with GStreamer.** A page crashed when a media element got a `MediaStream` with a video track from a camera. Two settings of the VP8 encoder were given as strings where GStreamer needs its own types. The dummy build does not change.
1730. **Move fixed boxes inside nested absolute boxes when content above them changes.** An absolute box that only moves can reuse its last fragment and skip its absolute children. If one of those had passed a fixed box further up, the fixed box was skipped too and kept its old place. Such a box now lays out its absolute children again. In upstream Servo too. [The test page](bench/nested-fixed.html) has 29 cases, and [the note](notes/nested-fixed-boxes.md) has the cause and results.
1731. **Say which constraint failed.** Add the `OverconstrainedError` interface. Nothing throws it yet.
1732. **Give tests a fake microphone and camera.** `dom_media_devices_testing_fake_devices` makes both media backends offer synthetic devices and hides the real ones. It is off by default and not part of the experimental configuration. Only `wpt-prefs.json` sets it. The dummy backend has no devices without it, so `getUserMedia` then rejects. See [the notes](notes/media-capture.md).
1733. **Follow constraints when choosing a device.** Add every constraint name of the specification, `getSupportedConstraints()`, `OverconstrainedError` rejections, and the settings and capabilities of capture tracks. Constraints are only checked once permission is granted, so a page can’t use them to look for devices. A real device does not say what it supports yet. The backend checks its size and rate, and other required constraints fail. See [the notes](notes/media-capture.md).
1734. **Give input devices their own interface.** `enumerateDevices` returns `InputDeviceInfo` for microphones and cameras. Its `getCapabilities()` is empty until the page has captured from that kind of device.
1735. **Change constraints on a running track.** Add `applyConstraints()` and `getConstraints()` to `MediaStreamTrack`. Only fake devices report settings to choose from, so a real one keeps its settings.
1736. **Add the device change event.** Add `DeviceChangeEvent` and `ondevicechange`. No media backend reports changes yet, so only pages fire it.
1737. **Follow the stream in media elements.** An element ends when its stream has nothing left to play, and `play()` starts it again once there is. Streams can’t be preloaded, sought, looped or played at another rate, and their tracks keep their ids and labels. Resetting `playbackRate` on load now fires `ratechange`, for other media too. See [the notes](notes/media-capture.md).
1738. **Play fake devices in the dummy media backend.** The player sends a test picture at the size and rate of the track, and moves on in real time. It plays nothing else, so a page can’t pass with media that never arrived. Clones get a source of their own. See [the notes](notes/media-capture.md).
1739. **Silence disabled capture tracks.** `enabled = false` replaces a microphone’s sound with silence and a camera’s picture with black. With GStreamer, clones share a source, which stays on while any of them is enabled. See [the notes](notes/media-capture.md).
1740. **Don’t report progress before playback starts.** `play()` ran the steps for a new position without one, so it could fire `timeupdate` too early. Forget the last position when an element loads something else.
1741. **Sample an unscaled image without interpolation.** When each pixel of an image lands on exactly one device pixel, WebRender takes that pixel as it is. Smooth sampling there only added the rounding error of the sample position, which left the eyes of Acid2 one or two colour levels off. This is the first patch to [WebRender 0.70.1](https://github.com/servo/webrender/tree/d399b904fdce7bab553fb6514204790155a7fb07), and it carries the crate's MPL 2.0 notice. `gfx_unscaled_images_nearest_enabled` turns it off. See [the notes](notes/acid-reference-pictures.md#acid2-smooth-sampling-of-the-eyes).
1742. **Keep `@font-face` rules with the same file apart.** The font cache key gains the settings of the rule that change a font, so rules share one only if these agree. [Shared font faces](notes/shared-font-faces.md).
1743. **Draw emphasis marks with `text-emphasis`.** Set a half-size mark beside each character, and make the line taller if `line-height` is less than the text and its marks need. It uses the experimental preference `layout_css_text_emphasis_enabled`. [Placement, results and what still fails](notes/text-emphasis.md).
1744. **Trim margins at the edges of block containers with `margin-trim`.** This includes blocks inside inline boxes, column spanners, and nested blocks whose margins collapse with the trimmed ones. `getComputedStyle()` still reports the untrimmed margins, as Chrome does. An empty box at the end can still be placed after a trimmed margin, if it has `clear` or an ancestor inside the container has a minimum or maximum height.
1745. **Take screenshots while a page animates.** A screenshot waited until no frame was pending. A running animation always has one pending, so tests that capture the middle of an animation timed out. Wait for the first frame that has the current content instead.
1746. **Implement `document.startViewTransition()`.** Add `ViewTransition`, its promises, its types, `:active-view-transition` and `:active-view-transition-type()`. Rendering stops while the update callback runs, for four seconds at most. Nothing is captured yet, so a transition finishes at once. The API is behind `dom_view_transitions_enabled`. [What is covered and what still fails](notes/view-transitions.md).
1747. **Parse the view transition pseudo-elements.** Accept `::view-transition` and its four named pseudo-elements in style sheets, with a name, `*` or classes. `getComputedStyle()` returns their styles even when no transition runs. The parser is adapted from Stylo's Gecko code.
1748. **Animate the view transition pseudo-elements.** Find the named elements before and after the update, build the pseudo-element tree and move each group from its old to its new place. The tree is a set of elements outside the document that style and layout visit after the children of the root element. [What is covered and what still fails](notes/view-transitions.md).
1749. **Paint the images of a view transition.** Paint each named element into a WebRender snapshot instead of into the page, and show it in its `::view-transition-old()` or `::view-transition-new()` pseudo-element. WebRender does not notice that an image in the same frame has changed, so the new images are painted in an offscreen frame first. [What is covered and what still fails](notes/view-transitions.md).
1750. **Expose `@view-transition` rules.** Turn on Stylo's parser for the rule along with the other view transition features and add `CSSViewTransitionRule`.
1751. **Fire `pageswap` and `pagereveal`.** Add both events and their constructors. `pagereveal` fires once each time a document becomes active, before its first animation frame. `pageswap` fires just before `pagehide` and describes a navigation of the same origin with a `NavigationActivation`. Both are behind `dom_view_transitions_enabled`.
1752. **Run view transitions between documents.** When the old and new pages both have `@view-transition { navigation: auto }`, capture the old page after `pageswap` and start the transition in the new page at `pagereveal`. Both documents must be in the same script thread. [What is covered and what still fails](notes/view-transitions.md).
1753. **Honor `blocking=render` on scripts in markup.** Servo read the attribute only after a script had used the element's `blocking` property. Also release the block when the document's load is aborted, or the page would stay blank.
1754. **Run view transitions when history restores a page.** Tell the old page which existing document replaces it, so that `pageswap` has an activation and the restored page can start a transition.
1755. **Send input to the root element while a transition waits.** Rendering stops while the update callback of a view transition runs, and Servo held back input with it. A callback that waited for a click or a pointer event timed out. Handle input without rendering and target the root element.
1756. **Use one writing mode to anchor a box in the top layer.** `staticstart` gives such a box the writing mode of its containing block, because its parent does not affect its static position. The anchor positioning checks still used the mode of the parent. In a right-to-left parent, they could find no room for a popover that fits, and move it to its fallback position.
1757. **Use STUN and TURN servers with libwebrtc.** `iceServers` had no effect, so only peers that can reach each other directly connected. Gather server-reflexive and relayed candidates, and hide the local address in all of them. The default build still ignores the servers, but a change to them now also restarts ICE. See [the details](notes/webrtc-gap-stun-turn.md).
1758. **Fire `icecandidateerror`.** libwebrtc reports servers that fail. The event has no address and port, because no candidate has exposed them. See [the details](notes/webrtc-gap-stun-turn.md).
1759. **Make room for more than 64 `compat_*` switches.** The table that `compattable` added keeps one bit for each switch in a single 64-bit word. 56 are in use, and entries that are waiting add twelve. It now uses as many words as the switches need. Nothing else changes: the unit tests pass with the 56 switches and with 80 more added for the test. Drop with `compattable`.
1760. **Add codecs and parameters to WebRTC, on libwebrtc:** `getCapabilities()`, `setCodecPreferences()`, `getParameters()` and `setParameters()`, and the `sendEncodings` of `addTransceiver()`. The encoder follows them once tracks are sent. All of it needs `dom_webrtc_transceiver_enabled`, which is off, and the `libwebrtc` feature. See [the results](notes/webrtc-gap-tracks.md#step-3-codecs-and-parameters).
1761. **Give each WebRTC media section its transport, on libwebrtc:** `RTCRtpSender.transport` and `RTCRtpReceiver.transport` return the `RTCDtlsTransport` of the section, and its `iceTransport`. Sections share one after they are bundled, and the unused ones close. This needs `dom_webrtc_transceiver_enabled`, which is off, and the `libwebrtc` feature. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1762. **Follow `bundlePolicy`, on libwebrtc:** the backend gets the policy of the `RTCPeerConnection`, so `max-bundle` offers one transport and `max-compat` one for each media section. Only the `libwebrtc` feature uses it. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1763. **Add DTMF to WebRTC, on libwebrtc:** `RTCRtpSender.dtmf`, with `insertDTMF()`, `toneBuffer` and `tonechange` events. The tones are heard once tracks are sent. All of it needs `dom_webrtc_transceiver_enabled`, which is off, and the `libwebrtc` feature. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1764. **Keep the ICE role unknown until there is an answer:** `RTCIceTransport.role` is `unknown` before an answer or a provisional answer is set, as in the specification. This changes the default build too. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1765. **Tell WebRTC pages when a transport has no more candidates:** an `icecandidate` event with an empty candidate comes once for each transport and generation of candidates, before the gathering state is `complete`. This changes the default build too. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1766. **Put every WebRTC transport in the statistics, on libwebrtc:** `getStats()` has the transport, candidates, pairs and certificates of each media section that is not bundled, instead of only the first. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1767. **Add `getStats()` to WebRTC senders and receivers:** also `RTCPeerConnection.getStats(track)`. The reports are empty until media is sent, because there are no RTP streams. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1768. **Add `RTCRtpReceiver.jitterBufferTarget`, on libwebrtc:** a target of up to 4,000 ms for the buffer of received media. libwebrtc uses it once tracks are received. It needs `dom_webrtc_transceiver_enabled`, which is off, and the `libwebrtc` feature. See [the results](notes/webrtc-gap-tracks.md#step-4-transports-dtmf-and-statistics).
1769. **Turn on WebRTC tracks in the experimental features when built with libwebrtc.** Only that backend negotiates transceivers, so `dom_webrtc_transceiver_enabled` joins the preferences of `--enable-experimental-web-platform-features` in builds with the `libwebrtc` feature. The default build does not change. See [the default](notes/webrtc-libwebrtc-platforms.md#default).
1770. **Show the licenses of the prebuilt libwebrtc on `servo:license`.** `cargo about` only knows about crates, so builds with the `libwebrtc` feature add the `LICENSE.md` of the archive to the page. The default build does not change. See [the licenses](notes/webrtc-libwebrtc-platforms.md#licenses).
1771. **Move the caret on a press in a text field without focus.** `dragselection` treated a press on a field that had kept an earlier selection as a press on selected text, and collapsed the selection when the button was released. That undid a `select()` call from a `focus` listener. A field shows its selection only while it has focus, so the press now moves the caret before the field gets focus, as it did before `dragselection`.
1772. **Clear the page when its root element is removed, also if script asks for layout first.** The first layout without a root element sent the empty display list, even if it was for a query such as `elementFromPoint()`. A query doesn't produce a frame, and the next rendering update found nothing left to send, so the old page stayed on screen. Now the empty display list waits for that update. The unpatched pin has the same code, and [`removed-root.html`](bench/removed-root.html) stays red without this. `skippedauto` lays out for a query before each frame, which would otherwise lose `html/rendering/non-replaced-elements/the-page/Document-documentElement-remove-clears-content.html`. Drop when upstream does the same.
1773. **Use font fallback for a block ellipsis string.** A `line-clamp` ellipsis string was shaped whole with the first font of the block, so `line-clamp: 1 '漢字'` drew missing-glyph boxes where the same text in the block did not. Split the string where fallback changes font and place one run for each part.
1774. **Drop inter-script spacing left at the end of a line by an emergency break.** With `word-break: keep-all` and `overflow-wrap: anywhere`, a break between an ideograph and a letter kept the `text-autospace` gap on the first line, which could push it past the box. The gap does not apply at a line edge, so remove it before the break.
1775. **Draw a cached border from the middle of each pixel.** WebRender draws each piece of a border once into its cache. The position it worked from for a pixel there was off by a rounding error that depended on where in the cache the piece was drawn. A pixel that a corner's diagonal covers exactly half then came out one colour level lighter or darker, depending on what the process had painted before. The two border shaders now work from the exact middle of the pixel. See [the notes](notes/acid-reference-pictures.md#border-corners).
1776. **End capture when its permission is revoked.** The camera or microphone stops, and its tracks and their clones get `ended`. A permission revoked during a request also fails that request. See [the notes](notes/media-capture.md).
1777. **Show when a camera or microphone is on.** Servo tells the embedder which kinds of devices its pages use. servoshell shows it in the toolbar, on the tab and over pages in fullscreen. See [the notes](notes/media-capture.md).
1778. **Let the user stop capture.** A click on servoshell’s indicator takes the permission away, so the page has to ask again. See [the notes](notes/media-capture.md).
1779. **Pass exact capture settings to GStreamer.** An exact frame rate went to a field called `name`, and exact sizes had a type that no device matches. WPT runs use the dummy backend. See [the notes](notes/media-capture.md).
1780. **Close a capture prompt when its page goes away.** It used to stay on screen, though its answer had no effect. See [the notes](notes/media-capture.md).
1781. **Keep static positions in columns after a relayout.** An absolutely positioned box without insets lost its move to a later column when something outside a cached inner layout changed. The placeholder still held the fragment from the previous layout, and `columnbreaks` took that to mean the box was already placed. Ask the positioning context whether the box still waits for its layout. [The test page](bench/column-static-position.html) has 32 cases, and [the note](notes/column-static-positions.md) has the cause and results. Drop when upstream Servo has column layout that keeps these positions.
1782. **Tell the cookie store who asks.** Requests, `document.cookie`, `CookieStore` and WebSocket handshakes now say which ancestors their document has, using the sites that `storagekeysites` records. Nothing uses it yet. See the [note](notes/third-party-cookies.md).
1783. **Keep single-precision rounding out of Typed OM numbers.** Unit factors were Stylo's `f32` constants widened to `f64`, so `CSS.pt(72).to('in').value` was `1.0000000298023224`. Conversions now use exact fractions, such as 4/3 px for a point and 4800/127 px for a centimetre. A value that Stylo parsed or read from a style is single precision too, and is now widened through its shortest decimal form, so `1.1em` reads as `1.1` and not `1.100000023841858`. Negations, products with one unit, `min()` and `max()` over compatible units reduce in double precision as sums already did, so `to()` no longer depends on how the expression was built. Expressions with several units still go through Stylo's sum value in single precision. Drop when Stylo's Typed OM values are doubles.
1784. **Skip a background or mask layer whose tile cannot be drawn.** Stage 362 gives the tiler an SVG image's own ratio. A ratio such as 1e-19 to 1e19 with `background-size: cover` made the tile infinitely tall, its bounds became NaN when it repeated, and WebRender panicked in `prim_store/image.rs`. With `contain` the tile was 1e-37 px wide and repeating it never finished. A tile with a side that is not finite, or that rounds to zero layout units as an explicit size would, is now dropped like an empty one. Drop when the ratio is limited where the image is loaded.
1785. **Restyle by the children of both parents after `moveBefore()`.** Inserting or removing a child restyles what depends on the child list: `:empty`, `:nth-child()`, `:last-child`, sibling combinators and `:has()`. A move skipped that step, so a parent that gained a `<button>` kept its style from before under `:has(button)`, and the siblings left behind kept their old index. Both parents now go through the same step as for a removal and an insertion. See [the notes](notes/move-invalidation.md).
1786. **Start `:has()` and `of S` invalidation only from changes those selectors mention.** Editing text, setting an attribute or toggling a class that no `:has()` argument names still walked up from the changed element and restyled every sibling, or the whole document below a `body:has(…)` anchor. Layout now answers from Stylo’s dependency maps whether a `:has()` argument or an `of S` filter mentions the classes, id, attributes and states in the element’s snapshot. A text change counts only in an element that `:empty` was tested against. A restyle asked for without a recorded reason starts the walk as before.
1787. **Lay out `text-combine-upright: all`.** Vertical text can put a short piece of horizontal text, such as a date, in the space of one character. All of it was laid out as normal text. Wider text is now scaled down to fit. Ladybird has this too. An emphasis mark belongs to the composition as a whole. Drop when upstream lays it out.
1788. **Compress combined text with the narrow glyphs of its font.** Some fonts have half-width, third-width and quarter-width glyphs. Use them when two to four characters don't fit, so that their strokes stay as thick as the rest of the text. Drop when upstream uses them.
1789. **Send `over` events to an ancestor when the hovered element is removed.** The pointer is already in that ancestor, so it gets no `enter` event. Previously the next event sent `leave` or nothing at all. Mouse buttons also check for a new target now, and removing the only element of a shadow tree keeps its host hovered. `uievents/mouse/mouse_boundary_events_after_removing_last_over_element.html` now passes. `mouse_boundary_events_after_reappending_last_over_target.tentative.html` there changes from 4 to 3 or 4 of 11: it wants no new events for an element that is taken out and put back, while the Pointer Events page of the same name, which is not tentative, wants `over` and `enter` again. Drop when upstream tracks removed targets.
1790. **Keep an object store cursor's primary key when it runs out of records.** Stage 163 cleared the cursor's position as well as its key at the end of the range, so `cursor.primaryKey` became `undefined`. The [iteration steps](https://w3c.github.io/IndexedDB/#iterate-a-cursor) clear the key, the value and an index cursor's object store position, and nothing else, so an object store cursor still reports its last record's key. Drop when upstream iterates cursors this way.
1791. **Match a `versionchange` acknowledgement to the request that asked for it.** A connection's reply named only the database version it had. If the open request it answered had gone, for example with its worker, and a later request waited on the same connection and version, the late reply ended that request's wait and it got `blocked` before its own `versionchange` had fired. The event and its reply now carry the request's id. Drop when upstream tracks these replies by request.
1792. **Start a key generator estimate from the connection's unfinished transactions.** For a store with a key path and a key generator, script guesses each key and the database rewrites the record through script when the guess is wrong (stage 297). A new transaction read the committed number, which is behind while an earlier transaction of the same connection still has records to store, so every `add()` in it took the slow path. Each connection now remembers the number its unfinished transactions expect and a new store handle starts from the larger of the two. An aborted transaction discards the numbers for its stores. A guess can still go stale inside one long transaction, after a failed request or a write from another connection, and those records are still rewritten. Drop when the key is added to the record as it is read.
1793. **Send the mouse event to an ancestor when a pointer listener removes the target.** `mousemove`, `mousedown` and `mouseup` went to the removed element, where nothing else could see them. Slots are not handled yet. Drop when upstream picks the target again.
1794. **Send boundary events when the page changes under a still mouse.** `:hover` and the `over`, `out`, `enter` and `leave` events waited for the mouse to move. Now they follow layout and scrolling, as in other browsers. Touch and pen still wait. Drop when upstream does this.
1795. **Lay out the rendered legend of a fieldset on its border.** The first in-flow `<legend>` is no longer one of the contents. It shrinks to fit, sits on the block-start border and is placed with `justify-self` or its `align` attribute. The contents follow in the space it leaves, whether they use block, flex, grid or column layout. The overflow of the fieldset neither clips nor scrolls the legend. This replaces the column rule of stage 144. A legend stays in one column when it fits, and a flex or grid fieldset with a legend isn't split. A fieldset that is an item of a column flex container or a grid is not made taller for a legend that needs more than its definite height. A transformed legend in a scrolling fieldset with `perspective` may still scroll. Scrolling is not yet limited to the area below the legend. One assertion of `baseline-source-last-002` is lost. It passed because the legend was the last flex item, and a page without a fieldset shows the same wrong baseline for an empty last item in vertical text. Drop when upstream lays out the anonymous fieldset content box. The pair leaves out three crash tests that time out in some runs of the same build.
1796. **Do not paint the border of a fieldset behind its legend.** The background and border now start at the middle of a legend that is taller than the border, and the border leaves a gap for the legend's box and block margins. Relative positioning moves the legend but not the gap. Outlines and hit testing keep using the whole border box. Drop when upstream paints rendered legends. The pair leaves out three crash tests that time out in some runs of the same build.
1797. **Offer downloads to the embedder.** A navigation to a response with `Content-Disposition: attachment` was dropped after its headers, and nothing told the embedder. Pass the URL, a name that is safe to use, the type and the size to `WebViewDelegate::request_download`, and then the data as fast as the embedder reads it. A download that the embedder does not answer is canceled and reported as an error. The approach follows [servo/servo#40210](https://github.com/servo/servo/issues/40210) by freyacodes and takes ideas from [servo/servo#50286](https://github.com/servo/servo/pull/50286) by Goddv. [API and limits](notes/downloads.md).
1798. **Save downloads in servoshell.** Write each file to the user’s folder for downloads, or to `--download-dir`, without replacing a file that exists. An incomplete file has the extension `part`, and is removed after a failure. The window lists downloads with their progress and a button to cancel. `servo/bench/downloads.py` checks the names and bytes on disk. [Behavior](notes/downloads.md).
1799. **Download links with a `download` attribute.** They navigated to the file. Fetch it as a download instead, with the attribute as its suggested name if the origin allows that. A sandboxed frame without `allow-downloads` cannot download. [Measurements](notes/downloads.md).
1800. **Paint a box whose `float` a math container ignores.** A child of a math box stays in flow when it has `float`, but the float has already made its computed display block-level. The box was built from its own display while painting and sizing went by the computed one, so a floated `<span>` in `<mtext>` painted its background and no text, and a floated `inline-block` lost its width and height. A flag on the box now says the float didn't apply, and the checks for an inline box and an atomic inline read the display the element had before the float. See [the notes](notes/mathml-paint-fixes.md).
1801. **Paint a math rule thinner than a device pixel.** A fraction bar or a radical's overbar is painted as a rectangle, and WebRender rounds each of its edges to a device pixel. With `linethickness="0.3px"` both edges often rounded to the same pixel, and the bar was missing at seven of ten vertical offsets a tenth of a pixel apart. A rule thinner than one device pixel is now painted one device pixel thick about its middle, as border widths are snapped. Layout still uses the thickness asked for, and a thickness of zero still paints nothing. See [the notes](notes/mathml-paint-fixes.md).
1802. **Move a radical with its aligned content.** `align-content` on a `<msqrt>` or `<mroot>` taller than its content moved the base and left the surd and overbar at the top. The offset was applied to a fraction's bar only. It now moves the radical's two paint rectangles as well. See [the notes](notes/mathml-paint-fixes.md).
1803. **End a math line where its wide centered content ends.** A fraction or a limit keeps its content centered when the content is wider than the box, so the content starts before the box. The line that holds it was made as wide as the content but started at the box, and reached past the content by the same distance. A 50 px `<mfrac>` with `overflow: auto` around a 150 px numerator reported a `scrollWidth` of 152 px and scrolled 50 px of blank space into view. The line now ends with the content, and `scrollWidth` is 102 px. See [the notes](notes/mathml-paint-fixes.md).
1804. **Resolve the `height` of `<mspace>` against its query container.** The attribute sets the box's CSS height through a presentational hint and, separately, its ascent. The ascent was computed without a container, so `height="50cqh"` in a 200 px container gave a 100 px box with the baseline 300 px down in a 600 px viewport. The length is now computed with the element's container, as its style is, and a restyle that keeps the box computes it again, so a container that changes size moves the baseline. See [the notes](notes/mathml-paint-fixes.md).
1805. **Leave out the line gap by MathML element, not by font name.** Stage 492 left the font's optional line gap out of `line-height: normal` when the family list was exactly `math`. So `<math style="font-family: 'DejaVu Math TeX Gyre', math">` was taller than `<math>`, and an HTML `<div style="font-family: math">` got a tighter line than its neighbours. The rule now applies to the lines of a MathML element, with any fonts and any `display`, and to no HTML element's own lines. See [the notes](notes/mathml-paint-fixes.md).
1806. **Recognize more audio and video files.** MP3 without ID3 tags, AAC in ADTS, MPEG transport streams, FLAC, HLS playlists and the MP4 brands of iPhones and older phones now sniff as media. This follows [a pull request for the MIME Sniffing Standard](https://github.com/whatwg/mimesniff/pull/219). An MP4 whose first box is smaller than 16 bytes no longer panics.
1807. **Tell the network code which requests come from media elements, `fetch()`, beacons and pings.** Nothing uses it before `opaqueblocking`.
1808. **Apply `nosniff` to scripts from other sites.** The check looked at the headers that an opaque response shows to the page, and there are none. The check for scripts with an image, audio, video or CSV type had the same problem.
1809. **Ask the network again when a shared response stops loading.** A request for a URL that is already loading waits for that response. If the first load was cancelled, the second one got an empty body.
1810. **Block responses from other sites that a page can’t use.** HTML in an `<img>`, for example, no longer reaches the page’s process. Turn off `compat_opaque_response_blocking_enabled` to follow the current Fetch Standard, which has no such check. See [the notes](notes/opaque-response-blocking.md).
1811. **Block JSON and other text that can’t be a script.** Completes `opaqueblocking` without a JavaScript parser. It only looks for JSON and for a start that is certainly a syntax error.
1812. **Try the gap above a lower float when placing a line beside a shape.** The search for the first line that fits beside a sloping `shape-outside` edge only looked between the last position that rejected the line and the first that took it. With a second float that starts lower down, a line that fits above that float went below it instead. Each rejected band now also tries the last line that ends above the next band, and searches up from there. An edge that narrows and widens again within one band can still hide an earlier fit. Needs `layout_css_shapes_enabled`. Drop when upstream Servo has `shape-outside`.
1813. **Start a new subpath after `close` in `path()` and `shape()`.** Drawing after `Z` continues from the start of the closed subpath. The resolved path had no move there, so in `shape-outside` the next lines joined the closed polygon and curves were dropped. `clip-path` and `offset-path` use the same function. Motion paths already came out right, because the path library reads a missing move that way. Drop when upstream Servo resolves these paths itself.
1814. **Resolve a cyclic percentage against zero in the automatic minimum of a replaced flex item.** The min-content contribution of `width: 100%` or `max-width: 100%` on an image was already zero, but the content-based automatic minimum of a flex item raised it again. The minimum is zero in that case too, unless `min-width` is set. Drop when upstream does the same. The pair leaves out six pages that change between runs of one build.
1815. **Resolve `transform-box` on SVG groups in images.** In an SVG image, `transform-box: fill-box` or `stroke-box` on a `<g>` still resolved `transform-origin` and percentages against the view box. Measure the group's children first and use their bounding box, as shapes already do.
1816. **Accept the SVG 1.1 parts of an `svgView()` fragment.** A fragment with `zoomAndPan()` or `viewTarget()` was rejected whole, so its `viewBox()` was lost. SVG 2 dropped both from the grammar. Check their syntax and ignore them; anything else unknown still rejects the fragment.
1817. **Resolve `perspective-origin` against the transform reference box.** It always used the border box, so with `transform-box: content-box` the vanishing point was off by the padding and border.
1818. **Fire `close` once on a message port.** Starting a port fired `close` whenever the port had no partner. That is right when the partner closed while the port was in transfer, the case the check was written for. Since stage 174 a port also loses its partner when the other side closes normally, and that path has already fired the event, so a later `start()` or `onmessage` fired it again, in the same global as well as across globals. The port now records that the event is owed when its transfer completes without a partner, and starting it asks once. Drop when upstream fires the event from one place.
1819. **Don't fire `close` again on a port whose partner closed in the same global.** Closing a port fires `close` on its partner directly when both are in one global. The constellation then told that global to finish the disentanglement, which fired the event a second time. The unpatched pin does the same. The second step now fires only for a port that still had a partner. Drop when upstream stops the second event.
1820. **Size a block from its definite block size and aspect ratio.** A block with `height: 100px; aspect-ratio: 1` was stretched to its container. When the block size is definite, the ratio now gives the inline size, unless `justify-self` asks for something else. Drop when upstream stops stretching these boxes. The pair leaves out six pages that change between runs of one build.
1821. **Keep a box with an aspect ratio as tall as its contents.** When the ratio determines the block size, the automatic minimum is the min-content size, capped by the maximum size. Boxes that scroll in the block axis keep the size from the ratio. With `height: 50%` or `stretch` in a container of automatic height, the height behaves as `auto`, so the minimum applies there too, as the specification says; Chromium skips it. A fieldset grows with its contents as well, as Firefox and Safari do and Chromium doesn't. Drop when upstream resolves its FIXME about this minimum. The pair leaves out six pages that change between runs of one build.
1822. **Do not stretch the axis that an aspect ratio determines in absolutely positioned boxes.** With insets on all sides and an automatic width and height, only the inline axis stretches. If the height is definite and the width is automatic, the ratio gives the width. An intrinsic width such as `min-content` still leaves the height stretching. Drop when upstream handles the ratio in `AbsoluteAxisSolver`. The pair leaves out six pages that change between runs of one build.
1823. **Transfer block size limits to the inline axis through an aspect ratio.** `min-height` and `max-height` now also limit an automatic or intrinsic inline size, in layout and in intrinsic contributions. Definite sizes, including `stretch` during layout, aren't affected, and the limits of the inline axis win. Drop when upstream transfers these limits. The pair leaves out six pages that change between runs of one build.
1824. **Grow a flex container with an aspect ratio to fit its items.** The only line of a row container fills the height that the ratio gives. The items are measured first, and laid out again with a taller line if they need it. Items that stretch don't make the container grow. Drop when upstream applies the automatic minimum to flex containers. The pair leaves out six pages that change between runs of one build.
1825. **Grow a grid container with an aspect ratio to fit its items.** Taffy resolved the ratio itself and never compared the height with the tracks. Servo now measures the tracks without a height first, and gives Taffy the final size. Taffy still uses the ratio while measuring the intrinsic width of a grid with automatic repetitions, because the number of tracks depends on it. Drop when Taffy implements the automatic minimum. The pair leaves out six pages that change between runs of one build.
1826. **Do not shrink a flex item with an aspect ratio below its contents.** The automatic minimum used the size transferred through the ratio as the content size. It now uses the larger of that and the min-content size of the contents. Replaced items keep the transferred size. Chromium keeps the smaller size when the main size is a keyword such as `min-content`, or a percentage without a definite height to resolve against. The specification doesn't count either as a specified size. Drop when upstream measures the contents of these items. The pair leaves out six pages that change between runs of one build.
1827. **Lay out ruby annotations next to their bases.** Add the ruby values of `display`, the [pairing of bases with annotations](https://drafts.csswg.org/css-ruby-1/#pairing), spanning annotations and nested ruby. Annotations widen their bases, and make a line taller if its leading has no room for them. A line can break between bases, never inside an annotated one. Firefox's default styles for ruby apply behind `layout_css_ruby_enabled`, which `--enable-experimental-web-platform-features` turns on. [Notes](notes/ruby.md) list what is missing. Upstream tracks ruby in [servo/servo#22548](https://github.com/servo/servo/issues/22548). Drop when it lands there.
1828. **Place ruby annotations on the side given by `ruby-position`.** Support `over`, `under` and `alternate`. Changing it lays out the ruby again. `inter-character` is not parsed. Drop with `rubylayout`.
1829. **Align ruby bases and annotations with `ruby-align`.** Support all four values, and use `center` for Chinese like the default styles of Firefox. Space goes between words, not between ideographs. Changing it lays out the ruby again. Drop with `rubylayout`.
1830. **Hide collapsed ruby annotations and the ones that repeat their base.** `visibility: collapse` and an annotation with the [same text as its base](https://drafts.csswg.org/css-ruby-1/#autohide) keep their place in the pairing but take no space. A change to the text or to `visibility` pairs them again. Drop with `rubylayout`.
1831. **Do not propagate text decorations to ruby annotations.** An underline around ruby [only applies to the bases](https://drafts.csswg.org/css-ruby-1/#ruby-text-decoration). Annotations can still have decorations of their own. Drop with `rubylayout`.
1832. **Keep partitioned cookies for each top-level site.** A cookie with `Partitioned` and `Secure` belongs to the top-level site it was set under, has its own limit and goes away when either site is cleared. `network_third_party_cookie_blocking_enabled` is on by default and turns this off. See the [note](notes/third-party-cookies.md).
1833. **Withhold cookies from third-party contexts.** Below a cross-site document, or for a URL of another site, cookies without `Partitioned` are neither sent, stored nor exposed. RFC 6265bis recommends this. The same preference turns it off. See the [note](notes/third-party-cookies.md).
1834. **Add the `storage-access` permission.** WebDriver can set it and pages can query it. It belongs to a pair of a top-level and an embedded site, and pages see `prompt` instead of `denied`. Nothing uses it yet. See the [note](notes/third-party-cookies.md).
1835. **Give frames with storage access their cookies.** `requestStorageAccess()` uses the permission or asks the embedder after user activation. A granted document gets its unpartitioned cookies back, also for requests to its own origin and after navigating itself. See the [note](notes/third-party-cookies.md).
1836. **Turn the Storage Access API on by default.** Third-party cookies are withheld by default, and this is how a frame asks for them. The embedder has to allow it, and no answer is a refusal. `dom_storage_access_enabled` still turns it off. See the [note](notes/third-party-cookies.md).
1837. **Enforce `SameSite` on cookies.** Cross-site requests no longer send `Strict` cookies, and send `Lax` ones only for a top-level navigation with a safe method. Cross-site responses, frames and `document.cookie` can't set either. `SameSite=None` needs `Secure`. The document that started the request, every document above it and every redirect count, and a site includes the scheme. WebDriver and the embedder still see every cookie. See the [SameSite notes](notes/samesite-cookies.md). Drop when upstream Servo enforces `SameSite`.
1838. **Treat cookies without `SameSite` as `Lax`.** They are no longer sent or stored in cross-site frames and subresources. For two minutes after such a cookie is set, cross-site top-level form posts still send it, as in Chrome. Firefox and Safari don't restrict these cookies, so `network_cookie_lax_by_default_enabled` can turn this off. See the [SameSite notes](notes/samesite-cookies.md#lax-is-the-default). Drop when upstream Servo has the same default.
1839. **Break a long word beside a float.** With `overflow-wrap: anywhere` or `break-word`, a word was measured against the full width of the container until its line had been placed among the floats. Its pieces were then too wide for the space beside a float and went below it. The line is now placed before the word is measured. A float that starts part of the way down the line is still found only afterwards. Drop when upstream Servo breaks words beside floats.
1840. **Size a vertical block beside a float in its own axes.** A block whose writing mode is orthogonal to its parent had its width and height the wrong way round when its formatting context held a float, or when layout ran without a thread pool. The same page could differ by thread count. The block now gets the size it has without floats and is then placed among them. It does not get narrower to fit beside a float. Needs `layout_css_writing_mode_enabled`. Drop when upstream Servo lays out orthogonal flows.
1841. **Stop laying out again when a motion path property changes.** `offset-path`, `offset-distance`, `offset-rotate`, `offset-anchor` and `offset-position` asked for a new box on every change, so animating one of them laid out the element every frame. They now only recalculate overflow, as `transform` and `rotate` do. Setting or removing `offset-path` still lays out, like the first transform on a box. On a box of 4,000 lines, 40 changes of `offset-distance` took 1.4 s before and 0.3 s after, about what `rotate` takes. Needs `layout.css.motion-path.enabled`. Drop when upstream Stylo gives these properties the same damage.
1842. **Use the later line for a caret at a wrap.** Where text wraps without a space, one offset is the end of a line and the start of the next. `Selection.modify()` with `lineboundary` always took the first of the two, so `forward` from there did not move and `backward` jumped a line too far. It now takes the line that starts at the offset, and the line that ends there only when no line starts there. Drop when upstream Servo has `Selection.modify()`.
1843. **Leave the contents of `content-visibility: hidden` out of layout.** A box that skips its contents was still laying them out on every pass. It now takes its contained size and no fragments. A query for geometry inside the contents, or for the scrolling area of the box, names the skipping boxes to layout and reflows once more with their contents included; they stay laid out until the box is next laid out. A layout that newly leaves contents out clears their old fragments, which a query without a reflow could otherwise read. Scroll containers, tables, fieldsets with a rendered legend and `content-visibility: auto` still lay out their contents. Relayout of 1,000 hidden sections goes from 67.1 to 1.63 ms. [Design, checks and timings](notes/content-visibility-layout.md). Drop when upstream layout skips these contents itself.
1844. **Draw SVG images in 2D canvases.** `drawImage()`, `createPattern()` and `createImageBitmap()` accept an `<img>` with an SVG. `drawImage()` draws it at the resolution of the canvas, so it stays sharp. Results are in [the SVG canvas note](notes/svg-canvas.md). Drop when upstream Servo implements it.
1845. **Stop counting SVG text characters after the target.** `getNumberOfChars()` walked the whole enclosing `<text>` on every call, so asking each of N spans cost N walks of all the text. Read the collapse state from the text before the target, count the target, and stop once nothing of the target is still pending. Counts are unchanged. A line feed kept by `pre-line` still counts as one character at the edges and when doubled: SVG 2 does not list a preserved line feed among the characters that are not addressable, though Chromium counts fewer there.
1846. **Map `xml:space` to `white-space-collapse` only.** The rule set the `white-space` shorthand, so an SVG root with `xml:space="preserve"` also reported `text-wrap-mode: nowrap` and passed it to HTML in a `foreignObject`. Set only the collapse longhand and keep the rule with the other SVG rules in the user-agent sheet.
1847. **Put the Navigation API behind `dom_navigation_api_enabled`.** The preference is off by default and on with experimental features, which the WPT runner uses. A router that finds `window.navigation` stops using the History API, and the API still has [limits](notes/navigation-api.md).
1848. **Leave `navigation.activation.from` null after a traversal from outside the entry list.** Only a replaced entry is still exposed once it is not in `entries()`.
1849. **Wait for a traversal that a precommit handler defers.** The queue of traversals moved on at once, so a second `history.back()` was worked out from the old position and went back one entry instead of two.
1850. **Keep the `state` of `navigation.navigate()` and `navigation.reload()` across documents.** The load carries the serialized state to the first entry of the new document, if that has the origin of the URL that was asked for. State that holds platform objects, such as a `Blob`, is still lost.
1851. **Reload for a refresh with a separator or `url=` but no address.** `content="0;"` and `content="0; url="` name no other page, like `content="0"`. `compat_refresh_reload_enabled` turns the reload off, also the one of stage 482.
1852. **Report a form submitted with the Enter key as started by the user.** The click on the default button is trusted when it comes from a key press, and a form with no button is submitted the same way, so `navigateEvent.userInitiated` is true.
1853. **Keep web pages from navigating to `file:` URLs, however they try.** Only `navigation.navigate()` refused, and `location.href`, links and forms still opened the file. The rule is now in the shared navigation steps, and `compat_local_file_navigation_enabled` turns it off.
1854. **Fire `navigate` for traversals that the document did not start.** Back and forward from the browser, from another frame, or over several frames changed the entry with no event, and left an intercepted navigation and `navigation.transition` in place. The event cannot be cancelled, and `userInitiated` is true for the browser's buttons.
1855. **List the fragment entries of a discarded page in the embedder's history.** The list repeated the URL before them, because it only looked at documents that are still loaded.
1856. **Skip the contents of `content-visibility: auto` that are not relevant to the user.** Script already found which of these elements are close to the viewport, focused, selected or in the top layer, but only to fire `contentvisibilityautostatechange`. It now tells layout, and does so before the resize observers and the layout that is painted. A box whose contents are not relevant gets size containment and leaves its contents out, as `skippedlayout` does for `hidden`; a box that has not been checked yet counts as not relevant. One rendering update goes on making contents relevant while its layouts bring more of them close to the viewport, which `compat_content_relevancy_rounds_enabled` turns off. `overflow-clip-margin` counts, as contents can show that far outside the box. Every scroll into view first makes the boxes around its target relevant. Relayout of 1,000 `auto` sections goes from 71.1 to 2.03 ms. [Design, checks and timings](notes/content-visibility-layout.md#content-visibility-auto-skippedauto). Drop when upstream layout skips these contents itself.
1857. **Parse `Cross-Origin-Opener-Policy`.** This adds the values and the rules for when a navigation needs a new browsing context group. Nothing uses them yet.
1858. **Switch browsing context group for the opener policy.** The two sides of the switch lose their references to each other, including `opener`, `postMessage()` and focus. A group for `same-origin` with an embedder policy is origin-keyed. Documents of both groups can still share a script thread and a process.
1859. **Find named windows in the same browsing context group only.** A link or `window.open()` could reach a window that an opener policy had cut off.
1860. **Open popups of cross-origin frames without an opener under `same-origin`.** The policy of the top-level document applies, so its frames cannot keep a reference to the popup.
1861. **Block opener policies in sandboxed windows.** A response with a policy is a network error if the window it loads in is sandboxed, but not if only its own Content Security Policy sandboxes it.
1862. **Inherit the opener policy for `about:blank`, `blob:` and `javascript:`.** `about:blank` and `blob:` take it from the top-level document of a same-origin initiator.
1863. **Report navigations that switch browsing context group.** Both documents can name a reporting endpoint. URLs of the other origin are left out. Access to a window is not reported.
1864. **Report what `Cross-Origin-Opener-Policy-Report-Only` would switch.** It has no effect on the navigation.
1865. **Expose `crossOriginIsolated`, which is always false.** Other sites can share the process, so no opener or embedder policy makes it true.
1866. **Check opener policy reports against the `Connection-Allowlist` of the page that asked for them.** They had no policies, so a report could go to an endpoint outside the page's list. [Causes and measurements](notes/connection-allowlist.md).
1867. **Give elements inside an SVG their client rectangles.** `getBoundingClientRect()` and `getClientRects()` returned nothing for a shape or group, so tooltips and brushes in charts were misplaced. They now return the fill box of the element, mapped to the viewport. An element that is never drawn has none. Text still has none. [Behavior and measurements](notes/library-trial.md#shapes-inside-svg).
1868. **Hide the overflow of SVG viewports by default.** The computed `overflow` of `<svg>`, `<symbol>`, `<image>`, `<marker>` and `<pattern>` was `visible`, while the drawing was clipped. Add the rule that SVG 2 has for browsers.
1869. **Parse the SVG values of `pointer-events`.** Values such as `stroke`, `all` and `visiblePainted` needed the preference for unfinished SVG properties. They now always parse. `bounding-box` still doesn't.
1870. **Find the shape under a point in an SVG.** `elementFromPoint()`, clicks, `:hover` and the cursor only found the outer `<svg>`. They now find the shape by its fill and stroke, `pointer-events`, `visibility`, transforms, viewports, `<use>` and `<switch>`. Script works this out only when a point is on the SVG. Text is not found yet.
1871. **Leave out what a `clipPath` hides when finding a shape.** A point outside the referenced `clipPath` no longer hits the shape or anything in the group.
1872. **Add `isPointInFill()` and `isPointInStroke()`.** They use the same geometry as the search for the shape under a point.
1873. **Measure everything that a `<use>` element draws.** `getBBox()` was empty for a `<use>` of a group, symbol or nested `<svg>`, and for `<switch>`. It now follows them, and applies the nested viewport.
1874. **Observe the intersection of elements inside an SVG.** `IntersectionObserver` never reported a shape. It now uses the shape's client rectangle, and the outer `<svg>` as its container. It doesn't clip to a `clip-path` or a nested viewport.
1875. **Serialize a changed inline SVG once per rendering update.** Every layout query from script, such as `getBoundingClientRect()`, serialized each `<svg>` that had changed, although only painting needs its image. Queries now remember the element, weakly, and the next rendering update serializes it before its own layout. Until the document has loaded nothing changes, because the `load` event waits for these images. A changed `width`, `height` or `viewBox` now causes layout by itself instead of through the discarded image. Drop when upstream Servo paints inline SVG without serializing it.
1876. **Skip the boxes that a hit test cannot reach.** `HitTest::run` visited every fragment of the document for each `elementFromPoint` call and each mouse event. `PaintTraversalHandler` gains `skips_box`, which the hit test answers from bounds kept on each box fragment for one stacking context tree: the border box, joined with everything the traversal reaches through the box. The root element, a replaced box with visible overflow and a box near the limit of `Au` have no bounds, and a tree that is due to be rebuilt is searched in full. One call on 20,000 paragraphs goes from 38.1 ms to 2.12 ms, and 100 calls on the ECMA-262 specification from 8.1 s to 0.74 ms. Each box fragment grows by 24 bytes. [The notes](notes/hit-testing.md) have the checks, the timings and what is left of the issue. Drop when upstream hit testing no longer visits every fragment.
1877. **Search the children of a box for a hit test.** After `hittestcull` a hit test still asked about every child of a box it entered, so a point in a document of 20,000 paragraphs cost 20,000 comparisons. A box with 16 or more children now keeps, for one stacking context tree, the lowest bottom edge of each child and the ones before it and the highest top edge of each child and the ones after it. Both grow along the list whatever order the children are in, so two binary searches give the range of children that can reach the point. `PaintTraversalHandler` gains `children_to_visit` for this. A table wrapper, which paints its grid first, always visits all. A hit test on 20,000 paragraphs goes from 2.25 ms to 3 µs. [Design, checks and timings](notes/hit-testing.md). Drop with `hittestcull`.
1878. **Stop the viewport height from limiting columns in quirks mode.** In quirks mode a box with an automatic height carries the height of `<body>` or `<html>`, so that percentage heights inside it resolve. Columns took that for their own limit, so a tall multi-column container stopped at the viewport and overflowed sideways. A `max-height` on such a container still does not make more columns in quirks mode, because the quirk replaces it. Needs `layout_css_columns_enabled`. Drop when upstream Servo has multi-column layout.
1879. **Keep an outside list marker beside a spanning first child.** In `<li style="column-count: 2"><h3 style="column-span: all">`, the marker made a row of its own above the heading and pushed it down a line. The marker now goes in the row of the heading and lines up with it. Needs `layout_css_columns_enabled`. Drop when upstream Servo has multi-column layout.
1880. **useragentgecko**: the default user agent now carries `Gecko/20100101` before the `Servo/` token, as Firefox's does. Discourse takes an agent with neither a Gecko nor a WebKit token for a crawler and serves it a page without scripts. A user agent set with `-u` or by the embedder is never changed, and the preference `compat_user_agent_gecko_token_enabled` turns the token off.
1881. **Draw prefixed linear gradients in the right direction.** `-webkit-linear-gradient(top, …)` names the side where the gradient starts, and its angles turn the other way. Convert both before painting.
1882. **Say that HTTP/1.1 requests keep the connection open.** Send `Connection: keep-alive`, as other browsers do. HTTP/2 requests still leave it out.
1883. **Map the body element's margin attributes.** `marginwidth`, `marginheight`, `leftmargin`, `topmargin`, `rightmargin` and `bottommargin` on `<body>` are presentational hints. The attributes of a containing `<iframe>` don't reach the child document yet.
1884. **Send the right mutation records from `normalize()`.** Join each run of text into its first node with one change, then remove the others.
1885. **Call node filters with the filter as `this`.** An object with an `acceptNode` method used to see the traversal instead.
1886. **Add `PopStateEvent.hasUAVisualTransition`.** It is always false, because Servo has no visual transitions for history navigation.
1887. **Accept every valid attribute name in `dataset`.** Setting a property used the XML name rules, which are stricter than the ones for `setAttribute`.
1888. **Let `dataset` and other `[LegacyOverrideBuiltIns]` objects hide built-in properties.** A `data-to-string` attribute now wins over `Object.prototype.toString`.
1889. **Fill in `performance.timing`.** The fetch, connection, request and response times were always 0. Take them from the data that `PerformanceNavigationTiming` uses. `document.open()` no longer changes the navigation start.
1890. **Let `pageshow` and `pagehide` bubble and be cancelable.** The HTML specification fires both that way for compatibility.
1891. **Serialise XML as the DOM Parsing specification says.** `XMLSerializer`, `innerHTML` and `outerHTML` in XML documents, and documents sent with `XMLHttpRequest` now keep prefixes, declarations and doctype identifiers, and throw for content that isn't well-formed where the specification asks. Also keep `xmlns` declarations as attributes in the XML parser, in source order. An `xmlns` attribute from the HTML parser no longer has an empty prefix: its name was `:xmlns`, and the serialiser would write `<xmlns:svg>`, so an inline `<svg xmlns="…">` would not be drawn. The serialiser uses its own stack, so deep trees are safe.
1892. **Give a copied `Request` its own body.** `new Request(request)` shared the body stream, so reading one disturbed the other. A blob body that isn't in memory is still shared.
1893. **Refuse to define properties over a collection's own.** `defineProperty` on an `HTMLCollection` or `NodeList` hid supported indexes and names behind an expando. The part for indexes is the same as `indexedsetter`. Interfaces with unforgeable members, such as `HTMLDocument`, still accept names.
1894. **Leave frames in shadow trees out of the window's properties.** `window.length`, indexes and names only count frames in the document tree. The count for a window in another process still includes them.
1895. **Measure `offsetX` and `offsetY` from the padding edge.** They subtracted the width of the target's border instead of its position, so they gave viewport coordinates. Image buttons sent the wrong coordinates for the same reason. A click from the keyboard has no position, so it reports 0. Transforms are still ignored.
1896. **Make `<dialog>` a block.** The user agent style sheet left it out of the `display: block` list in the HTML specification.
1897. **Clear a pointer capture before `lostpointercapture` fires.** `hasPointerCapture()` returned true inside the event handler.
1898. **Leave the origin of message port events empty.** Only `window.postMessage()` sets one.
1899. **Add `navigator.oscpu` and `taintEnabled()` to windows only.** Servo claims Gecko compatibility mode, which requires both. Workers don't have them.
1900. **Add `movementX` and `movementY` to mouse events.** Real mouse and pointer moves report the distance from the previous one.
1901. **Add `drawFocusIfNeeded()` to the 2D canvas.** It draws a ring around the path when the given fallback element has focus. It ignores shadows, global alpha and compositing, as the specification says.
1902. **Let an XML comment start with `>`.** `<!-->` closes a comment in HTML but not in XML.
1903. **Stop at XML that isn't well-formed.** The tokeniser's errors now make `responseXML` null and `DOMParser` return an error document. Two kinds don't count: character references that only HTML forbids, and errors in a document with an internal DTD subset, which Servo skips. A stray `&` still passes.
1904. **Don't turn the XML declaration into a node.** `<?xml …?>` is not a processing instruction. One that comes later in the document is an error. A byte order mark can come before it.
1905. **Report when a navigation was redirected.** `redirectStart` and `redirectEnd` were always 0, because each hop of a navigation started new timing data. They stay 0 if any hop was on another origin.
1906. **Report when the previous page unloaded.** `unloadEventStart` and `unloadEventEnd` were always 0. As in the specification, they stay 0 after a cross-origin page or redirect. They also stay 0 for the first page in a frame, as in other browsers. The preference `compat_blank_document_unload_timing_enabled` turns that off.
1907. **Only delete `dataset` properties that exist.** `delete dataset['-foo']` removed `data--foo`, which is the property `Foo`. Also stop doubling a hyphen before a character that isn't a letter.
1908. **Add `ongotpointercapture` and `onlostpointercapture`.** Servo fired the events but had no handler attributes for them.
1909. **Reject pointer ids that don't exist.** `setPointerCapture()` ignored them instead of throwing `NotFoundError`. Releasing capture of a mouse without a pressed button no longer throws.
1910. **Keep the `detail` of a keyboard event.** The constructor dropped it.
1911. **Skip preloads of image and font types that Servo can't use.** `type="font/foobar"` used to load. Audio and video types aren't checked yet.
1912. **Create canvas pixel arrays in the canvas's own realm.** A method called from another frame returned an array from the caller's frame.
1913. **Treat `about:blank?query` as `about:blank`.** It inherits the origin of the page that opened it, so that page can reach it. Servo compared the whole URL.
1914. **Refuse to delete a collection's named properties.** In strict mode `delete collection.name` now throws, as Web IDL requires.
1915. **Only queue mutation observers that have records.** Creating an observer also put it on the pending list. That ran it one pass too early, before the `slotchange` events that should come first.
1916. **Keep the matching rules of a `getElementsByTagName()` list.** Moving the root to an XML document changed which names an existing list matched. The rules now come from the document at the time of the call.
1917. **Accept empty items in CORS allow lists.** `Access-Control-Allow-Headers: ,x-print,,` dropped the names after the first empty item.
1918. **Don't cache a preflight with a negative max age.** Servo treated the value as missing and used the default of five seconds. Other browsers don't cache these.
1919. **Ignore broadcasts from a worker that is closing.** `BroadcastChannel.postMessage()` after `close()` now does nothing. The matching check for inactive documents is still missing.
1920. **Let `'strict-dynamic'` allow inline scripts that a script inserts.** The policy check only did this for external scripts. Includes tests for the CSP library.
1921. **Add `document.all`.** The collection is falsy, equals `undefined` and can be called, as the HTML specification requires for old pages.
1922. **Report documents without a window as hidden.** `visibilityState` was `visible` for documents from `DOMParser` and `createHTMLDocument()`.
1923. **Map the `border` attribute of images and objects.** It sets a solid border on `<img>`, `<object>` and image buttons, and follows changes to the attribute and the button's type.
1924. **Fill in `nextHopProtocol`.** Resource and navigation entries report the HTTP version of the response. It stays empty when the timing check fails and for responses from the cache.
1925. **Don't construct custom elements inside a `<template>`.** The parser looked them up in the page's registry, but template contents belong to a document without one.
1926. **Count `timeOrigin` and `performance.timing` from 1970.** They counted from when the computer started, so `Date.now() - performance.timing.navigationStart` was wrong. Later changes to the system clock have no effect.
1927. **Load `<?xml-stylesheet?>`.** SVG and XHTML files can link a CSS file this way. The node gets a `sheet`, blocks scripts while it loads, and follows changes to its data. Its `charset` is still ignored.
1928. **Send enter events when the pointer first reaches a page.** Without a previous target, no `pointerenter` or `mouseenter` was sent at all. The matching leave events were missing when the pointer left the page.
1929. **Give each paragraph its own direction with `unicode-bidi: plaintext`.** Blocks used one direction for all their lines. This is the default for `dir=auto` on `<textarea>` and `<pre>`. A paragraph without letters is ordered left to right, but its line is aligned like the previous one. The `line-clamp` ellipsis follows its paragraph too. The way of tracking paragraphs comes from `plaintextalign` in #389, which this replaces. `text-overflow` shows no ellipsis yet if a paragraph overflows and runs the other way from its block.
1930. **Update focus in other frames right away.** After focusing something in a frame, the parent's `document.activeElement` and `:focus` stayed the same until a later task, and the element that lost focus got its `blur` event late. Frames in other script threads still update later.
1931. **Finish documents from `XMLHttpRequest`.** `responseXML.readyState` stayed at `interactive`.
1932. **Use the `Last-Modified` header for `responseXML.lastModified`.** It always gave the current time.
1933. **Do not match `:focus` or `:focus-within` on a focused `<iframe>`.** HTML excludes navigable containers. `iframe.blur()` still works.
1934. **Reject XML with content outside its root element.** A second root element or stray text was added to the document. `responseXML` is now `null` and `DOMParser` returns an error document.
1935. **Tell each page which of its own frames has focus.** With frames two levels deep, the outer pages got the id of a frame that wasn't theirs. They dropped their focus instead, so `document.activeElement` went back to the body.
1936. **Parse markup for XML documents as XML.** `innerHTML`, `outerHTML`, `insertAdjacentHTML()` and `createContextualFragment()` used the HTML parser in XHTML and SVG documents. They now see the prefixes in scope, and throw a `SyntaxError` for markup that isn't well-formed. Undeclared prefixes still pass.
1937. **Remember focus in other frames when a dialog opens.** A dialog only remembered the focused element of its own document. Closing one in a frame now gives focus back to the page around it, and closing one in the page gives it back to the element inside the frame. Frames in other script threads are not searched.
1938. **Hide the connection of protected `<object>` resources.** `secureConnectionStart` and `nextHopProtocol` were still readable when the response didn't allow it with `Timing-Allow-Origin`.
1939. **Keep the connection times of a document in a frame of another origin.** The failed timing check removed when the connection started and ended, but not when it was secured. A page may see its own connection.
1940. **Lay out the whole document when the viewport changes.** If something else had just marked one element as dirty, only that element saw the new size, and the rest kept the old one. An SVG that loads in a frame before the frame is resized does this. It made `css-sizing/dynamic-available-size-iframe.html` unreliable. A page that resizes such a frame right after it loads failed 10 of 10 runs on stage 1562, and passes 10 of 10 with this patch. Drop when upstream starts from the root for a changed device.
1941. **Use the last row for the last baseline of a table.** A table without baseline-aligned text in its last row took its last baseline from the first row, so an inline block with a table sat too low. Drop when upstream synthesizes the last baseline from the last row.
1942. **Move table cells with `position: relative`.** The offsets of cells were ignored, although rows and row groups already moved. Drop when upstream passes a containing block to the cells.
1943. **Treat overflow out of `contain: layout` as ink overflow.** It made ancestors scrollable. Drop when upstream leaves it out of the scrollable overflow.
1944. **Start a `path()` in `offset-path` at the box itself.** Chrome, Safari and WPT do this. The specification starts it at the corner of the containing block. `compat_offset_path_origin_enabled` turns this off. Drop if upstream does the same.
1945. **Clamp the lines of nested blocks with `line-clamp`.** Only lines directly in the clamped box counted. A first pass now counts the lines of all block descendants and a second one leaves out what follows the last. Drop when upstream clamps nested blocks.
1946. **Resolve percentages of orthogonal flows against the fallback size.** In a parent with an indefinite block size, `width` or `height` in percent became `auto`. It now uses the viewport, like the available space. Drop when upstream does the same.
1947. **Clip fixed descendants with `clip`.** A fixed box inside a clipped absolute box stayed visible, because its containing block is further up. Drop when upstream clips them.
1948. **Keep combining marks with `::first-letter`.** A letter lost its accent to the next run, and punctuation with a mark turned off the pseudo-element. Drop when upstream goes by grapheme clusters.
1949. **Count preserved spaces as the first character for `text-overflow`.** Text after leading spaces was clipped instead of replaced. The glyphs of one character are now replaced together too. Drop with `textoverflow`.
1950. **Leave `nowrap` lines beside floats.** Chrome, Safari and WPT don't move the lines of a `nowrap` block below a float when they don't fit. CSS 2 does. `compat_nowrap_beside_floats_enabled` turns this off. Drop if upstream does the same.
1951. **Return the size of the border box from `getComputedStyle()`.** With `box-sizing: border-box`, the resolved `width` and `height` left out the border and padding. Drop when upstream includes them.
1952. **Give only HTML `slot` elements `display: contents`.** The user agent rule also matched other namespaces. Drop when upstream adds the namespace.
1953. **Don't parse a style sheet again when nothing changed.** Setting `textContent` to the empty string on an empty `style` element discarded rules from `insertRule()`. Drop when upstream runs the children changed steps only for changes.
1954. **Accept unknown `::-webkit-` pseudo-elements.** One of them in a selector list made the whole rule invalid. They match nothing, and `@supports` still reports them as unsupported. Drop when upstream Stylo does this for Servo.
1955. **Turn on the `font-synthesis` shorthand.** Its longhands already worked. `font-synthesis-position` parses now but has no effect. Two pages stop passing on Linux, `standard-font-family-7` and `-18`. They asked for no synthetic bold and passed only because Servo added it anyway. Their `src: local("ui-sans-serif")` takes the first face of a family, where Chromium ignores it. Drop when upstream turns the preference on for Servo.
1956. **Store U+FFFD for a backslash at the end of a custom property.** The value kept the backslash as well. Drop when upstream Stylo removes it.
1957. **Accept `currentcolor` in any letter case in SVG.** Other spellings were invalid colors. Drop when upstream usvg does this.
1958. **Don't displace pixels by a color that a script must not read.** `feDisplacementMap` now passes its input through if the map depends on `currentcolor`, as Filter Effects requires. Drop when upstream usvg tracks tainted primitives.
1959. **Match `:placeholder-shown` only on inputs that can show a placeholder.** A date, color or range input with a `placeholder` attribute matched it. Drop when upstream checks the input type.
1960. **Leave an inside marker out of `::first-letter`.** The marker’s text took the style, and the list item’s first letter did not. Drop when upstream skips markers there.
1961. **Keep author `::marker` rules off the markers of `::before` and `::after`.** `li::marker` also styled the marker of a generated list item inside it. Drop when upstream matches nested markers separately.
1962. **Detach the old style sheet when a link loads another one.** After `href` changed, `link.sheet` and `document.styleSheets` kept returning the old sheet, and rules inserted through it were lost. Drop when upstream clears its CSSOM sheet.
1963. **Drop and reload the sheet when a link’s `disabled` attribute changes.** Disabling now removes it from `document.styleSheets`. Enabling fetches it again. Drop when upstream follows the attribute.
1964. **Apply only the preferred set of titled style sheets.** The first titled sheet names the set, and later sheets with another title start disabled. Every titled sheet applied before. Drop when upstream tracks the preferred name.
1965. **Return null from `ownerRule`.** The getter was missing. Drop when upstream adds it.
1966. **Block script from reading a sheet whose load failed.** Its `cssRules` were readable after a network error on another origin. Drop when upstream marks such sheets as cross-origin.
1967. **Accept `:hover` and similar states after an unknown `::-webkit-` pseudo-element.** One such selector dropped the whole rule, including the other selectors in its list. Drop when Stylo accepts them for Servo.
1968. **Reify a single specified `border-image-repeat` keyword as `CSSKeywordValue`.** Two different keywords still give a plain `CSSStyleValue`. So does the computed value, which is always a pair. Drop when Stylo does the same.
1969. **Leave table rows and row groups out of hit testing.** `elementsFromPoint` listed them, though other browsers report only cells, captions and the table. A hit on an anonymous cell still gives the row or row group around it. WebDriver can still click a row, through its contents. That departs from the specification, so `compat_webdriver_table_rows_enabled` turns it off. Drop when upstream does the same.
1970. **Let the margins of `<body>` collapse when its `overflow` moves to the viewport.** Layout decided that `body { overflow: hidden }` needs its own formatting context before it knew that the viewport takes the value. The page then sat 8px too low. Script changes to `overflow` on the root or body rebuild the page’s boxes when the viewport’s value changes. Drop when upstream fixes servo#39932.
1971. **Position absolute boxes against their table cell.** A cell with `position: relative`, a transform or layout containment didn’t hold its absolute children, so they moved to the next ancestor. Fits with `relativecells`, which moves the cell itself. Drop when upstream lays them out with the cell.
1972. **Clip a table with `contain: paint`.** Overflowing cells still painted outside it. Drop when upstream clips tables.
1973. **Resolve `lh` and `rlh` when `line-height` is `normal`.** Both were 0. They now use the line height of the first available font, and follow a web font when it loads. Drop when Stylo measures normal line heights for Servo.
1974. **Return the containing block of a fixed element as its `offsetParent`.** It was always null, even when a transformed ancestor contained the element, so `offsetLeft` and `offsetTop` were relative to the page. Without such an ancestor it is still null. Upstream has the same bug. Drop when it is fixed there.
1975. **Synthesize a flex container's baseline from its first or last item.** When that item had no baseline, the container used one from a later item, or its own margin edge if there was none. It now uses the item's border edge. Upstream has the same bug. Drop when it is fixed there.
1976. **Allow 10,000 columns in a multi-column container.** `multicolumn` stopped at 1,000. Its separate limit on the number of pieces still bounds the work for many boxes side by side. Drop with `multicolumn`.
1977. **Skip table cells and tables when finding the `offsetParent` of a positioned element.** Only an element with `position: static` stops at a `td`, `th` or `table` that isn't positioned itself. Servo always stopped there, so a sticky or relative element in a table reported its offset from the table. `position-sticky-table-thead-top` stops passing. It draws a marker at that offset, and Servo paints header groups before the rest of the table, not in document order. Upstream has the same bug. Drop when it is fixed there.
1978. **Measure `ch` and `ic` in upright vertical text for fonts without vertical metrics.** Such a font advances each glyph by its line height, but the units used the font size, so `height: 5ch` was shorter than five zeros. Drop when upstream reads the same advance.
1979. **Round the font metrics behind `line-height: normal` to whole pixels.** Blink and WebKit round the ascent, the descent and the line gap. Servo kept fractions such as 18.65px, so each line of text moved later content to a fractional position. `1cap` and `font-size-adjust` still use the exact ascent. `math-script-level-font-size-clamping-001` stops passing, as one row of its square is drawn differently. On macOS, `grouping-pre-reftest-001` and one assertion in `mo-axis-height-1` do too. A fallback font on one side rounds up there, which moves the pages just past what they allow. CSS leaves the value of `normal` to the browser. Drop when upstream rounds them.
1980. **Reject `random()` in media queries.** There is no element or property that a random value could belong to.
1981. **Look up `@keyframes` from the tree of the `animation-name`.** A name set by an outer style sheet, as with `::part()` or `::slotted()`, could find the keyframes of a shadow tree, and a name set by `:host` could find those of the document first.
1982. **Match the argument of `:host()` in the tree of the host.** `:host(:host)` matched, although the host is an ordinary element in the tree that contains it.
1983. **Accept exactly one function as a registered `<transform-function>`.** `none` and lists were valid values too, and `none` was a valid `<transform-list>`.
1984. **Transition custom properties with `transition-property: all`.** Only names that were listed had transitions. Add the custom properties that differ between the two styles, so that pages without a change do no extra work.
1985. **Keep `::part()` from matching the host of its own tree.** `::part(x)` on its own is `*::part(x)`, and `*` doesn’t match the host in a style sheet of its shadow tree. `:host::part(x)` still does.
1986. **Resolve system colors without an element.** Setting `fillStyle` of an `OffscreenCanvas` to a color such as `CanvasText` did nothing. Use the light color scheme. Elsewhere a color without an element still can't be a system color, as `@font-palette-values` requires.
1987. **Treat a registered `<transform-list>` as a list.** With the syntax `<transform-function> | <transform-list>`, a function and a list were interpolated in place of a discrete change.
1988. **Ignore `<input>` when parsing the contents of a `<select>`.** `select.innerHTML = '<input>'` reported the parse error but still inserted the element.
1989. **Report a sample for blocked `javascript:` navigations.** The `sample` of the violation was empty even with `'report-sample'`.
1990. **Hide `FileReaderSync` from service workers.** The File API exposes it to dedicated and shared workers only.
1991. **Add the `lighter` operator to `SVGFECompositeElement`.** `operator.baseVal` was 0 for it, and the constant was missing.
1992. **Reject WebAssembly streaming with the error of the body.** `compileStreaming()` and `instantiateStreaming()` always rejected with an `AbortError` when reading the response failed.
1993. **Keep cross-origin frames from navigating the top without activation.** `top.location = url` in a frame that the user has not interacted with now throws, unless `url` is on the site of the top-level page. Links, forms and `window.open()` do nothing there. This differs from the specification, so `compat_top_navigation_activation_enabled` turns it off.
1994. **Add the Remote Playback API without any devices.** `video.remote` reports that no device is available, and `prompt()` rejects. `disableRemotePlayback` works as specified.
1995. **Apply `<meta name=referrer>` after inserting all nodes.** A script that is inserted in the same step, but before the element, used the new policy.
1996. **Return used sizes of SVG elements from `getComputedStyle()`.** `width` and `height` of `<rect>`, `<image>` and `<foreignObject>` were percentages, and `auto` for a `<foreignObject>` without a size. Elements that are never drawn, such as those inside a `<pattern>`, keep their computed values.
1997. **Check the type of imported style sheets.** `@import` loaded any response as CSS. Quirks mode documents still accept other types from their own origin, as for `<link>`.
1998. **Foster-parent nodes into the contents of a template.** Script can move a table into a `<template>` during parsing. Nodes that the parser moves out of that table became children of the template element.
1999. **Skip intersection targets in documents without a window.** An observer without a root reported targets in the document of a removed frame or from `createHTMLDocument()`.
2000. **Add `MediaMetadata.artwork`.** The constructor ignored the images. Parse each URL, throw a `TypeError` if that fails, and return frozen copies.
2001. **Return used values for `margin`, `padding` and `inset`.** `getComputedStyle()` returned percentages for these shorthands and pixels for their longhands.
2002. **Use the ID of the service worker client for Web Locks.** `navigator.locks.query()` made up an ID of its own, so it never matched `Client.id`.
2003. **Report a violation when the default policy throws.** If the default Trusted Types policy threw for a `javascript:` URL, the exception reached the script that navigated, and no violation was reported.
2004. **Include empty members in CSP violation reports.** `toJSON()` and reports sent to a server left out members without a value, such as `sourceFile`. They are null in the specification.
2005. **Copy the base URL when cloning a document.** `cloneNode(false)` lost the URL that a `<base>` element had set.
2006. **Answer `checkVisibility({contentVisibilityAuto: true})` for skipped contents.** The step was left out of `checkvisibility` because nothing was skipped for `content-visibility: auto` then. Since `skippedauto` layout skips the contents of an `auto` element that the last rendering update did not find relevant to the user, and of one it has not checked yet. The method now returns false under such an ancestor. Drop when upstream implements the step.
2007. **Show a hyphen where a word breaks at a soft hyphen.** Lines could already break at `&shy;`, but nothing was drawn there. Now the line ends with a hyphen, and a piece only stays on the line if its hyphen fits too. The hyphen counts as the soft hyphen character for selections and ranges. With `overflow-wrap`, a piece that fits exactly can still leave its hyphen outside. `hyphenate-character-001.html` only passed because nothing was drawn, and passes again with `hyphensproperty`. Drop when upstream draws the hyphen ([servo/servo#42641](https://github.com/servo/servo/issues/42641)).
2008. **Support `hyphens` and `hyphenate-character`.** `hyphens: none` stops breaks at soft hyphens, and `hyphenate-character` replaces the hyphen that is drawn. There are no hyphenation dictionaries, so `auto` only breaks at soft hyphens, like `manual`. Set `layout_css_hyphens_enabled` to turn the properties on. It is on with experimental features. Drop when upstream supports them.
2009. **Override only the inline styles that set `clip-path` in SVG images.** `svgclipshapes` gave every element without a clip a new `style` attribute when any inline style in the image had `clip-path`, each time the image was serialized. An inline style only affects its own element, so check each one by itself. A `<style>` element still affects them all. [Speedometer's stock chart](notes/speedometer-baseline.md#svgclipinline-and-capsgroupcheck) sets `clip-path` inline.
2010. **Ask the font group for `font-variant-caps` before its fonts.** Since `fontvariantcaps`, choosing the font of a character read the value from each font it tried. Layout threads share the fonts, and [the TipTap editor in Speedometer](notes/speedometer-baseline.md#svgclipinline-and-capsgroupcheck) got slower. Every font of a group has the group's value, so skip the check when that is `normal`.
2011. **Keep the current font for bidi control characters.** These are invisible, but Servo looked for a font with a glyph for each. Such a font could make the line taller, and split the text around it into separate runs. On macOS that costs `grouping-pre-reftest-001` its pass. Drop when upstream does the same. `servo/bench/bidi-control-font.html` tests it.
2012. **Skip fonts that exclude `0` or `水` for the `ch` and `ic` units.** The first available font can have a `unicode-range` that leaves out the character that a unit measures. It never draws that character, but `ch` and `ic` still used its width. They now use the font that would draw it. Drop when upstream Servo checks the range for these units.
2013. **Paint `background-clip: text`.** Stylo parses the value behind a preference that Servo never set, so a gradient heading drew as a filled box with invisible text. `layout_css_background_clip_text_enabled` turns it on with the other experimental features. Layers with that value are painted in a group whose mask is the outlines of the text in the box and its in-flow and floated descendants, made the same way as a `clip-path` mask. Upright and sideways glyphs in vertical text, synthetic bold and oblique, decorations and emphasis marks are not in the mask, and the masked layers are always above the other layers. See [the page](bench/background-clip-text.html). Drop this when upstream paints `background-clip: text`.
2014. **Show the `alt` text of an image that has no image.** An `<img>` that failed to load, or that has no source, is laid out as an ordinary box around its `alt` text. It draws the broken-image icon only without an `alt` attribute. With `alt=""` it stays a replaced element without an icon or a natural size, as in other browsers, and `compat_image_empty_alt_replaced_enabled` turns that off. Changing `alt` lays the image out again, and `img.width` and `img.height` measure the text. An image that is still loading stays a replaced element. The text has no selection and is not part of `innerText`. On 1,299 pages with images, 1,115 passed before and 1,122 after. One of the seven, `to-javascript-parent-initiated-parent-csp`, times out now and then on both builds. One assertion in `img-aspect-ratio-alt-text` stops passing: a grid item with an aspect ratio and `height: 100%` is taller than its area, which a `<div>` shows without this change. This pair ran on Linux x86_64. Drop this when upstream lays out alternative text.
2015. **Let the `content` property replace an image button.** `content: url(…)` on an `<input type=image>` now shows that image, as it does on an `<img>` and on other elements. The button was a widget, which skipped the property, so it drew nothing. Other form controls are unchanged. This pair ran on Linux x86_64.
2016. **Keep the font size and the link when typing replaces a selection.** The typed text was wrapped in `<font size="7">`, because `insertText` compared nothing before it restored the font size and could not read a size in pixels. It now only restores a font size or a link that has changed, as the specification says. Send upstream.
2017. **Support `document.designMode`.** The whole document becomes an editing host. Turning it on keeps the focus and the selection, or puts the caret at the start of the body, as other browsers do. The specification moves both to the start of the document, where nothing can be typed. Turn off `compat_design_mode_selection_enabled` for that. Send upstream.
2018. **Move the caret in editable content with the keyboard.** The arrow, Home and End keys did nothing. They now move the caret, or extend the selection with Shift, by character, word, line or to an end of the line, and scroll it into view. Page Up and Page Down still scroll the page. `Selection.modify()` now also collapses a selection whose end cannot move any further. Send upstream.
2019. **Type outside of links at their edges.** Text typed right before or after the text of a link no longer extends the link, unless it replaces a part of the link or a script put the caret in the `<a>` element itself. It keeps the formatting of the text beside it. Firefox, Safari and Chromium do this, and the specification always extends the link. Turn off `compat_link_edge_typing_enabled` for that. Drop when upstream supports it.
2020. **Match `:read-write` to editable elements.** Elements in an editing host match it, and so does everything in a document with `designMode` on. They matched `:read-only` before. The state follows `contenteditable`, `designMode` and moves in the tree. Custom form controls no longer match `:read-write` because of a `readonly` attribute, which did the opposite of what it says. Send upstream.
2021. **Look past `<font>` elements without a size.** `queryCommandValue("fontSize")` returned an empty string in a `<font>` element without a `size`, instead of the size around it. It now also sees a `font-size` in the `style` attribute of a `<font>`. Send upstream.
2022. **Keep the formatting after joining paragraphs.** Text typed after Backspace or Delete joins two paragraphs continues the text before the caret, so it stays bold after bold text. Text typed after a link stays outside it and still gets the formatting inside it. The specification leaves the caret between the two parts, where text has no formatting. Turn off `compat_join_formatting_enabled` for that. Drop when upstream supports it.
2023. **Draw SVG `use` elements that refer to other files.** `<use href="icons.svg#name">` drew nothing and made no request. The document now loads each file once, only from its own origin and never from a `data:` URL, holds back `load` for it, and keeps it parsed without running anything in it. The image that the renderer gets has a copy of the target and of the gradients, clips and masks it refers to, with IDs that cannot clash with the page. The file can be XML or HTML, and without a fragment its root element is drawn. Style sheets in the file do not apply, as with those outside an inline SVG, and `getBBox()` and hit testing do not see the copy. WPT gains 12 pages, among them seven `fetch` assertions that waited for this request. Drop when upstream Servo loads these files.
2024. **Send each mouse move that WebDriver asks for.** Moving the mouse to where it already is sent no `pointermove` or `mousemove`, because a system can repeat a move and Servo drops those. The WebDriver specification says that a move always sends events. Repeated moves from the system are still dropped. Drop when upstream does this.
2025. **Follow `xlink:href` on the SVG `use` element.** An inline SVG drew nothing for `<use xlink:href="#id">` when the element with that ID was in another `<svg>`. Only an unprefixed `href` was looked up to copy the element into the image that the renderer gets. With both attributes, that image had two `href` attributes, and none of the SVG was drawn. The `use` element in the image now gets the one reference that applies, `href` before `xlink:href`, as `href`. WPT `href-use-element.html` passed before because the page and its reference were both blank, and both now draw the square. [`svg-use-paint.py`](bench/svg-use-paint.py) compares each way to refer to a shape with the shape drawn directly, in the build and in Chromium. [What a `use` element draws](notes/svg-use-references.md) has the measurements. Drop when upstream Servo paints inline SVG without serializing it.
2026. **Draw an SVG `use` element again when its target changes.** A change inside an `<svg>` drew that `<svg>` again and no other. A `use` element in another `<svg>` kept the old shape, and one whose target was added or named later stayed empty, with `href` as well as `xlink:href`. The document now keeps, weakly, the `<svg>` elements that looked up each ID for a `use` element. They are drawn again when an element gets or loses the ID, or when an element with it or anything below it changes. [What a `use` element draws](notes/svg-use-references.md) has the cases and measurements. Drop when upstream Servo paints inline SVG without serializing it.
2027. **Draw an SVG image that has a cycle of `use` elements.** usvg skipped a `use` element that refers to itself, to its parent or to an element whose children refer back to it. A cycle through two groups ran to the depth limit instead, which rejects the image, so the whole `<svg>` was blank. The parser now remembers the elements it is drawing and skips the `use` element that would repeat one, as [SVG 2](https://svgwg.org/svg2-draft/struct.html#UseElement) says and Chromium does. [What a `use` element draws](notes/svg-use-references.md) has the cases.
2028. **Attach view timelines to elements inside an SVG.** A `view()`, named or `ViewTimeline` timeline of a shape was never active, and neither was `scroll(nearest)`. A shape now uses its stroke bounding box and the scroll container of the outer `<svg>`. Firefox and the specification include the shape's own position, which Chromium and WebKit leave out. Text still has no timeline.
2029. **Keep the scroll position of an element while it is not a scroll container.** An element lost its position with `display: none` or `contents`, `overflow: visible` or `clip`, or a hidden ancestor, because only the scroll tree had it. Layout now keeps the position until the element leaves the document, and restores it within the new limits. Chromium does this too. [Results and differences](notes/hidden-scroll-offsets.md). Drop when upstream Servo keeps these positions.
2030. **Float a `::first-letter` that has `float`.** The letter stayed an inline box on the first line, so a drop cap had no later lines beside it. It is now a float that holds the letter, placed like a floated element at the start of the text. The letter inside the float is generated text, so a selection or a `Range` over it has no rectangle yet. See [the page](bench/first-letter-float.html). Drop this when upstream floats the first letter.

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

The [per-page comparison](results/blitz-overlap.csv) and [assertions](results/batches/tryorder-sanitizerdeclarative.json.gz) compare the relevant part of the stage 106 full suite with a focused run at stage 204. The worker count, test order and Servo source pin differ. Use the list to prioritize shared work. Only complete runs contribute to the [overall support table](results/progress.md). The [progress report](../blitz/results/servo.md) continues this table through the newest full run, so `blitz_overlap.py --check` fails after a full run until the report is written again.

### Timing and layout

The 53 resource and navigation timing tests gained two complete pages and three assertions. The lookup timing uses the connection boundary only when available through the existing timing filter. Image inputs and modules no longer report an ordinary image or a generic fetch as the initiator.

The layout check includes column, CSSOM, text shaping, alignment and calculated value tests. The first wrapping build lost the reftest for the interaction of `word-break: break-word` with `overflow-wrap`. A 203-page bisection reproduced it at the first wrapping change. The legacy keyword was still behind a disabled Stylo preference. Stage 226 connects that preference to Servo’s experimental features.

The [geometry check](bench/column-geometry.html) exercises column placement, the height of a float, hit testing, offsets and client rectangles after resize. Reflow each block, grid and flex case with room for all content, then check that no geometry from the earlier split remains. There were eight failures at stage 216 and none at stage 227. The visual reftest alone had missed the zero-size rectangles because both the test and the reference were fragmented.

On the same 3,335 URLs, the final layout batch gained 86 passes and lost one, with 20 additional passing assertions and no assertion losses. The one loss was `shape-outside-ellipse-031.html`. Both versions passed it on four paired repeats of 32 pages and ten further pairs on four pages. Its neighbor `shape-outside-ellipse-030.html` failed once in the larger repeats with the same pair of image hashes. The [repeat results](results/column-repetitions.csv) are separate from the original score. The cause of the intermittent image difference remains open.

A separate zoom change was left out after regressions in the preliminary batch. The `csszoom` patch revisits it on its own. The text and alignment changes were coordinated with the Blitz experiment and use Servo’s existing segmentation, shaping and writing mode APIs.

### CSS Typed OM

The initial value and arithmetic check went from 6 to 63 complete passes on 95 URLs. The property and transform check went from 62 to 220 on 388 URLs. Newly reachable tests account for 10,538 of the 11,113 assertion gains in the second check.

Two previously passing assertions in `css/css-typed-om/idlharness.html` now fail. The transition is between stages 244 and 245 on a seven-page repeat. Previously, parsing a translation returned a generic CSSStyleValue. A CSSTransformValue inherits the static methods `parse` and `parseAll` from CSSStyleValue. The pinned IDL harness requires own properties on the returned instance’s constructor. The pinned Chrome, Safari and Firefox reports fail both checks with the same message. The [direct check](bench/typed-inheritance.html) verifies the component type, method inheritance and TypeError for too few arguments. It fails on stage 244 and passes on 245. Both WPT losses remain in the table.

The [seven-page bisection](results/batches/typedperspective-typedtransformparse.json.gz) retains the original assertion names. The two subsequent batches used the same 494 URLs. The [end-to-end pair](results/batches/inlinebreaks-typedtransformroots.json.gz) compares stage 227 with stage 263 on all of them, including the first two batches’ tests. Whole-page passes increased from 70 to 333 (14.17% to 67.41%), gaining 263 and losing none. There were 12,274 newly passing assertions and no lost assertions against stage 227. Of those gains, 11,242 had no earlier result. Both builds had one timeout. These are focused scores.

The [value checks](bench/typed-values.html) cover relative units, clamp bounds, large operand lists, transform method lookup and token boundaries. All eight groups pass on stage 263.

### Grid measurement cost

The [paired measurements](results/grid-cost.csv) use [nested-8](bench/grid-resize.html#nested-8) with 41 iterations instead of nine, dropping the first sample. They compare the two changes on stage 144 with both dependencies built from local paths, using 20 interleaved pairs in a quiet window. Time is in milliseconds per eight forced resizes. Instructions cover the entire process. The controls are separate builds of the unmodified stage 144 sources.

Against the rebuilt stage 144, the pair reduced instructions by 0.54%. The median time change was −0.42% with an interval of −1.06% to +1.70%. The interval includes zero and the timings are sensitive to rebuilds. The pair was still 3.58% slower than the local unpatched base. Skipping measurements with known dimensions was slower and is excluded.

The WPT pair compares stages 263 and 265 on 5,257 grid, alignment and flex URLs. No pass or assertion was lost. The single apparent gain in `flexbox-align-self-baseline-horiz-001a.xhtml` passed on both builds in a nine-page reverse repeat. There is no confirmed support gain from this change.

### MathML layout and link handling

The [789-page comparison](results/batches/gridaxes-mathmlblockstretch.json.gz) runs the same selection at stages 265 and 375. Passes rose from 316 to 692 (40.05% to 87.71%). There were 382 new page passes, six losses and 3,948 new assertion passes against three losses. Timeouts fell from 37 to four. The selection includes link and referrer controls. All 86 referrer-policy pages passed at the end.

Four page losses involve operator spacing. The [MathML Core dictionary](https://www.w3.org/TR/mathml-core/#operator-dictionary) places an infix slash in class K, with no added spacing. The pinned test still expects 4/18 em. U+223F uses the default 5/18 em, while the reference uses 3/18 em. Both `stretchy-munderover` cases compare explicit zero spacing to a reference that acquires spacing from its arrow. Chrome and Safari both fail those two.

Two other page losses, `stretchy-mover-2a` and `stretchy-mover-3`, appeared when a nested row started stretching its core operator. A reduced 25px test grew to 50px and 75px respectively, with unchanged overscript positions. Chrome fails both and Safari passes both. Two additional assertions in `display-2` still disagree on the size of a table under script sizing on macOS. These all count as losses.

### SVG rendering and external image sizes

The [97-page SVG repeat](results/batches/mediabackendtiming-svgwaiters.json.gz) gained 14 pages and lost one. The ten new timeout reports in the first pair cleared. Finishing a canceled raster request now wakes its listeners even if a replacement has already been queued. Before that change, 18 of 39 repeated navigations timed out. After it, 39 of 39 passed. A direct check captured 48 painted frames without a stall. The remaining `textpath-shape-001` mismatch varied between runs.

The [external-image comparison](results/batches/mathmlitempaint-ratiowidth.json.gz) improved from 462 to 594 of 786 with 196 additional assertion passes. A first attempt introduced eight losses including four crashes on extreme tile sizes. Keeping the existing raster size cap and using saturating conversions removed those crashes. The follow-ups cover empty viewports, partial natural dimensions, background painting and aspect ratio transfer. All eight page losses cleared. One unrelated form-control test lost two assertions on the wider selection and passed three times on each build in isolation.

[Viewport controls](results/batches/svgtextside-spacefont.json.gz) still show two skew reference losses. A separate raster trial restored the first. In the second, the box geometry is unchanged. A reduction with only a white rectangle behind a transformed green box reproduced the two extra edge pixels even before the SVG change, one above the allowed channel difference. The comparison keeps both losses. No reference tolerances changed.

### Text, grid and motion paths

The [flex and text repeat](results/batches/idbclosewait-flexdistribution.json.gz) gained 36 of 1,043 pages and 133 assertions, with no losses. The first pair lost a space distribution case. The follow-up preserves the browser behavior for an overflowing reversed axis, with separate handling for explicit safe alignment. The later text batch gained 35 of 1,190 pages and 14 assertions. Motion paths gained 77 of 1,112 pages and 3,789 assertions. Both pairs retained all prior passes.

The grid placement and ratio pair gained eight pages and five assertions on 1,591 URLs. Independent checks improved from 200 to 216 of 216 named placements and from 24 to 72 of 72 orthogonal ratio cases. Folding grid item checks into a single traversal retained all 5,558 previous outcomes except one extra flexbox pass. That case passed on both binaries in three repeats. On the [nested grid workload](bench/grid-resize.html), the median for eight resizes went from 4.188 to 4.160 ms in 30 paired rounds against stage 338. This recovered the cost of the named-area change. It does not establish parity with unpatched Servo.

### IndexedDB transactions and worker lifetimes

The storage tests passed 61 of 61 on both sides of the idle reader change. Reuse is limited to one idle connection per database. Transactions and snapshots end between batches. A two-connection check covered 130 reads, 32 commits and 16 aborts per run. An idle worker can be woken for termination without polling. Media initiator timing now records both audio and video on a dummy backend error. The range-header test still waits for an audio progress event. A request probe recorded both the expected range and identity encoding.

The first cursor optimization improved forward and reverse cursor times but slowed a [burst of 128 reads](bench/indexeddb-readers.html) over 16 simultaneous read-only transactions. Serve the page over localhost with a fresh profile and check for a sum of 576 on each line. Across 22 interleaved rounds, reusing the reader cut the burst from 6.595 to 2.315 ms versus stage 338, retaining the cursor gains. This comparison applies the reader change alone to the same stage. Times are local to this host.

Two pages in the 376-URL reader pair lost the complete-event assertion. Four reruns of the three affected variants recorded one loss, in a different worker. The test submits a cursor request and a count on [separate read-only transactions](https://w3c.github.io/IndexedDB/#transaction-lifetime). In 384 fresh databases per build, the count returned first 57 times before and 13 times after. Upgrade completion order was correct in all 768. The original losses stay in the report.

### Rechecking stages 395–486 together

The 26 matched selections cover 6,222 distinct URLs. The [combined replay](results/batches/siblingsubtree-flexcentral.json.gz) checks the 608 pages with a newly passing or lost page or assertion, or a new timeout, error or crash. This deliberately selects changed outcomes. Across that selection, passes went from 7 to 537, with 532 gains and two losses. Assertions gained 1,599 passes and lost three. The full comparison still counts every URL once.

The combined run kept the grid constraint and vertical spacing fixes. Flex baseline checks against the 243 cases where Chromium and WebKit agreed rose from 116 matches to 243. The first attempt lost four assertions on orthogonal items. Resolving each cross size in the item’s writing mode and synthesizing the central baseline recovered them.

One page loss concerns overflow-hidden flex baselines. A separate nowrap min-content assertion also varied. Both pages use Ahem. The [font check](bench/flex-font-load.html) compares geometry before and after loading it. In the controlled flex check all eight boxes measured 43px with the fallback font and 42px with Ahem. The WPT can read both heights during the same script. The other page loss, legacy-mrow-like-elements-002, involves the optional line gap of the generic math family.

The input pattern test that previously exceeded the runner watchdog now finishes. JavaScript still validates the pattern syntax and handles expressions outside the linear matcher’s supported grammar. A separate comparison of 47,520 matches agreed with JavaScript. Two independent reruns on stage 439 passed in 54 and 77 ms around a 22-second watchdog report on stage 437.

Navigation is experimental. The combined run recorded 29 new timeouts on pages with failing assertions at stage 394. The tests include cross-window events, interrupted navigation and traversal after restoration. A timeout remains a failure even when other assertions improve.

### Rechecking stages 492–564

The [stage 492 comparison](results/batches/siblingsubtree-mathmlleading.json.gz) returned to the same 608 URLs selected for the earlier comparison. It gained 532 page passes and 1,600 assertion passes from stage 394 with no lost passes in that run. It still recorded 29 new timeouts on previously failing pages. These selected results do not estimate the full score.

The MathML font correction fixed both offscreen Canvas crashes. On the [12 new crash reports at stage 394](results/batches/siblingsubtree-canvasmath.json.gz), only these two repeated before the fix. Both passed afterwards. With the experimental MathML setting unchanged, repeated page and worker probes also measured the same text widths and alpha values as an explicit 10px font.

The [embedded image comparison](results/batches/naverrorurl-objectrender.json.gz) covered 425 URLs, including CSP and image loading checks. It gained 38 page and 69 assertion passes with no losses. The first object change started loading an image on a hidden object. Waiting for the rendered state restored that assertion. The cache keeps destination-specific results separate. The image cache suite passed 17 tests before and 18 after, including the added partition check.

The [line clamp comparison](results/batches/svgviewfragment-clampbutton.json.gz) gained 72 page and 30 assertion passes on 1,206 URLs with no losses. Counting phantom lines and applying outer limits to control contents had caused five page losses in the first attempt. Three button passes returned when button text was allowed to wrap normally. Two intermediate matches involving legacy vertical boxes still fail. Implementing the legacy cascade alone does not implement their layout.

The [font timing repeat](results/batches/startingstyleexperimentalautospace-strutfont.json.gz) isolates a regression introduced at stage 399. The root font lookup moved before shaping even without text autospace. Stage 562 delays that lookup for ordinary text. In 27 paired launches with controlled font delivery, the number of mixed-height results fell from ten to zero. An additional eight single-threaded trials all went from mixed to consistent. The original flex test recovered both assertions in four paired reruns. Four other flex reference pages varied in the broad pair, then matched on each build in all four smaller comparisons.

The precommit traversal test involving window.stop lost an assertion in the first frame removal run. Three isolated pairs passed on both builds. A nowrap assertion varied during the button run and kept its prior result in all three repeats.

The [focused table](results/focused.md) uses the standard runner preferences. Script-driven Web Animations remain behind their own preference. Diagnostics that force that preference are excluded from both the focused and full scores.

### Live collections and attribute writes

[Issue #92](https://github.com/jonathanKingston/browser-engine-experiments/issues/92) reported that upstream Servo makes a loop over a live `HTMLCollection` quadratic when each iteration writes an attribute. Every attribute change revved the version of each inclusive ancestor. That cleared the cached length and cursor of every collection rooted above the element. Stage 824 keeps the node version for tree changes and the other existing callers. Attribute writes update three counters on the document instead: `class`, `id` or `name`, and any attribute. Each `CollectionFilter` names the counter it depends on. Tag name, `*`, `children` and `options` collections depend on the tree alone. Class collections compare the `class` counter. The document and window named getters compare the `id` and `name` counter. Form `elements`, `selectedOptions` and the collections built from static functions, such as `links`, keep invalidating on any attribute change. Adopting a node into another document revs its subtree, so a collection never compares counters from two documents. XPath iterators compare the tree version and the any-attribute counter, so attribute changes still invalidate them. Attribute writes on connected SVG elements still rev the tree version for any enclosing SVG image.

The [benchmark](bench/collection-attributes.html) builds 4,000 spans and writes one attribute on each while indexing a collection. A fragment such as `#tag-attr` runs one case. Without one the page runs every case once. First it prints `COLLECTION_CHECK` for 34 checks that collections still update. These cover class changes, named getters, form owners and input types, select options and selectedness, `links`, insertions, removals, adoption and XPath invalidation. Both builds and Chromium pass all 34. Run release builds as `servoshell --headless --exit --temporary-storage --enable-experimental-web-platform-features`. The table gives medians in milliseconds from ten interleaved launches per build on a 4-vCPU Linux x86_64 machine. Chromium 158 ran the same page ten times on the same machine through Playwright.

| Case | Stage 823 | Stage 824 | Chromium 158 |
| --- | ---: | ---: | ---: |
| `getElementsByTagName`, `setAttribute` | 1,091.3 | 5.5 | 1.9 |
| `getElementsByTagName`, `className` | 1,166.3 | 6.5 | 2.1 |
| `getElementsByTagName`, `style.color` | 1,180.2 | 9.3 | 3.0 |
| `getElementsByClassName`, `setAttribute` | 1,282.6 | 7.1 | 1.8 |
| `children`, `setAttribute` | 277.3 | 5.3 | 1.6 |
| `childNodes`, `setAttribute` | 5.6 | 5.3 | 1.6 |
| Array, `setAttribute` | 4.7 | 4.4 | 1.2 |
| `getElementsByTagName`, read only | 1.4 | 1.3 | 0.8 |

Each collection loop now costs about the same as the array control on the same build. The remaining gap to Chromium is the cost of the attribute write itself. The issue's Firefox 162 figures, from a similar page, range from 0.6 to 4.6 ms.

The [focused comparison](results/focused/collectionattributes.json.gz) covers 457 URLs under `dom/collections`, the `getElementsByClassName` and `getElementsByTagName` node tests, `Element-children`, `Document-adoptNode`, `Element-classlist`, `dom/nodes/attributes`, the document tree accessors, the common collection interfaces, the form and select element directories, named access on the window object and `domxpath`. Both builds passed 232 URLs and 3,423 of 3,914 assertions with identical results. This pair ran on Linux x86_64, not macOS. On this host wptrunner recorded the Servo commit as the run revision because it reads Git from the Servo checkout. Before saving, both reports had that field replaced with the WPT pin, which the runner had already verified.

### WebCodecs

Stages 882–889 add the parts of [WebCodecs](https://www.w3.org/TR/webcodecs/) that need no codec library: the data types and an `AudioDecoder` for linear PCM and G.711. `VideoDecoder`, the encoders, `ImageDecoder` and compressed audio are missing, so those constructors stay undefined or report the codec as unsupported. [Pending stages](notes/webcodecs-video.md) add `VideoDecoder` and `VideoEncoder`.

The three focused pairs share 1,706 URLs: all 375 under `webcodecs`, all of `IndexedDB` and `webmessaging`, structured cloning, history and related canvas tests. Passing WebCodecs URLs went from 5 to 99 and passing assertions from 13 to 2,107. The [data types](results/focused/webcodecsframedraw.json.gz) and the [audio decoder](results/focused/webcodecsaudiodecoder.json.gz) lose no WebCodecs URL. Sixteen WebCodecs URLs that failed before now time out: 15 wait for `VideoEncoder`, and one sends objects to shared and service workers.

The [exposure check](results/focused/structuredcloneexposed.json.gz) gains `postMessage_CryptoKey_insecure.sub.html` and loses no URL.

Some pages in this selection are intermittent. In 12 repeated runs of each build, made when `main` had 846 stages, `the-history-interface/001.html` failed 7 of 12 without these patches and 17 of 36 with them. The `idbtransaction-oncomplete` pages failed 8 of 36 without them and 14 of 108 with them. The first pair records the loss of the history page. It passes again in the second pair and is lost again in the third. The `createImageBitmap` pages under `canvas/element/manual/imagebitmap` are intermittent for another reason. Their shared script loads a video, which fails with the dummy media backend, and the unhandled rejection sometimes ends the page before its results arrive. This happens without these patches too.

These pairs ran on Linux x86_64 with the dummy media backend, not macOS.

Known gaps:

- `VideoFrame.metadata()` is always empty. Frames cannot be made from SVG images, from `SharedArrayBuffer` or by WebGPU. PQ and HLG content converts to RGB without tone mapping.
- `copyTo` converts to Display P3 correctly, but the canvas its test compares with ignores that color space.
- `AudioDecoder` decodes on the script thread. A chunk that ends inside a frame fails with an `EncodingError`.
- IndexedDB stores the cloned value by position. A record from before these stages ends before the new optional fields, so the reader fills them with `None`. A plain object and one holding a `Blob` written before these stages load after them, and the reverse.

Drop each interface when upstream Servo ships it. Stage 888 does not depend on WebCodecs and can go upstream alone.

### Source formatting and measured revisions

For stages 266–390 the [original measured trees](https://github.com/jonathanKingston/browser-engine-experiments/blob/e242b38ab7cf44a15243501cd7175ff96f8f4e67/servo/pins.json) identify the builds behind the focused reports. A formatting pass updated the replay trees starting with stage 282 for Servo and stage 337 for Taffy. Each changed Rust file has identical output when both versions are formatted using the project's options. The recorded WPT outcomes and benchmark samples are unchanged.

### Cross-platform checks

[Linux runs](results/linux/README.md) use a separate branch off gridaxes. The [main focused reports](results/focused.md) apply the same changes after gridpasses on macOS. Each paired run uses exactly the URL selection from its Linux counterpart. Overlapping selections count once per URL in the full table.

[Repeat Acid3 on one build](acid3.md) to check all 100 numbered tests twice and track the visual comparison separately. The Acid2 picture passes from stage 1741 on. Acid3 fails for [a cause outside the series](notes/acid-reference-pictures.md).

## Replay a patch

Use dedicated directories, Servo's [build prerequisites](https://book.servo.org/building/building.html) and a full WPT checkout at the revision in [pins.json](pins.json). The recorded builds used macOS arm64, Rust 1.99.1, Python 3.11, the dummy media backend and Servo's experimental WPT configuration. The runner uses the WPT project's Servo product with its temporary profile and test-only certificate settings. Use it only on a local WPT server. It leaves browser defaults alone.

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

Add `--raw-log FILE` to keep the screenshots of each reftest that fails. `python3 scripts/servo_pictures.py FILE --out DIR` then writes each test picture, its reference and their difference, and prints how many pixels differ, by how much and where.

The runner starts WPT's HTTP/3 server for the pages under `webtransport`. It needs `aioquic`, which Servo's bootstrap installs in the environment used above. On a machine without IPv6, the runner checks that server over IPv4. Reports recorded before this option cannot show gains on those pages.

Omit `--build` for a clean application check. Add `--media-stack gstreamer` to build with codecs, saved as `STAGE-gstreamer`, and give `servo_wpt.py` the same option. On macOS, `--gstreamer DIR` names an unpacked `GStreamer.framework/Versions/1.0` to use without installing it. From `rtclibnotices` on, builds use [libwebrtc](notes/webrtc-libwebrtc.md) for WebRTC. That downloads a prebuilt library, and on Linux `LIBWEBRTC_CXX` must name clang 21.1 or later. Add `--webrtc rtc` to build with `rtc` instead, saved as `STAGE-rtc`, and give `servo_wpt.py` the same option. Earlier stages, sanitizer builds and the build workflows still use `rtc`. Each report records libwebrtc, and a pair can’t mix the two, so a pair that starts before that stage needs `--webrtc rtc` for both. Add `--optimized` to build with Servo's own release settings, which takes longer, and save the binary as `STAGE-optimized`. Use it for timings. Use `--sources DIR` to fetch the pinned revisions from local `DIR/servo` and `DIR/stylo` clones. Stages with a Taffy tree also use `DIR/taffy`. The replay verifies each staged tree and rejects unstaged changes. It can resume at a verified stage. The build uses a local Cargo patch and restores the upstream lockfile on exit. The local paths replace the 11 locked Stylo sources. If a stage patches [Taffy 0.17.0](https://github.com/DioxusLabs/taffy/tree/c74da34971bf2dceb597dedb937e7dbbf83a96dc), replay checks its pinned tree and replaces only that crate’s exact registry source and checksum as well. Earlier stages continue using the registry package. Taffy’s [MIT license and copyright notices](https://github.com/DioxusLabs/taffy/blob/c74da34971bf2dceb597dedb937e7dbbf83a96dc/LICENSE) apply to its sources.

Starting at stage 171, a group of patches can share a single pair. For example, stages 171–174 use the union of the four checks and their regression controls. Build `srcsetselect` and `porttarget` and use `--urls porttarget` for both. Pass the last stage of a group to `--urls`, `--changes`, `--compare` and `--save`. Each intermediate stage is still available to replay when isolating a loss. Compare the two builds on identical pages, inspect individual losses and bisect the group if a regression appears.

Stages 185 and 187 add local patches to [content-security-policy 0.9.0](https://github.com/rust-ammonia/rust-content-security-policy/tree/a75b255dcb668982b7586f08edb3f5293b0622ea) and [keyboard-types 0.8.3](https://github.com/rust-windowing/keyboard-types/tree/24446d6fe974bca4303affd07072939f4a7aab6f). Replay checks each registry version and checksum before substituting its pinned source. The patches include the crates' MIT notices. `svgscriptend` and `parserregistry` do the same for [html5ever 0.40.1](https://github.com/servo/html5ever/tree/d7232d746d3112f08926d169591576bd12fe2fdf) and [markup5ever 0.40.0](https://github.com/servo/html5ever/tree/a193ea7f2492d1e51eb32955a09c241345348dba). `canvaspalette` does the same for [glifo 0.5.0](https://github.com/linebender/vello/tree/b7e8f523b45c07a5edb806bb7241ef5afe34a882/glifo).

The `--changes` command prints saved URL and subtest changes as JSON lines. Occurrence zero is the URL. Numbered occurrences distinguish repeated assertion names. Each compressed report stores the first build’s outcomes and complete changed rows for the second, with a digest over the reconstructed result. Patch files are named after their stage, as in `selectors.patch` and `selectors-stylo.patch`. Earlier files start with the stage's position too. Rename those if a rebase moves the stage. When recording a new pair, add the stage's files and trees to `pins.json`, run `python3 scripts/servo_results.py --save STAGE BEFORE.json AFTER.json`, record the printed `focused_sha256`, then regenerate the table with `python3 scripts/servo_results.py`. Park the stage before opening a pull request.

The [Servo build workflow](../.github/workflows/servo-build.yml) runs these steps on a GitHub Linux runner. Add the `servo-build` label to a pull request to check its newest pair. The pair needs a saved comparison, which supplies the URLs. Remove the label and add it again to repeat the build after a push. To check another pair, start the workflow by hand with the last stage of its comparison. It lists lost passes and newly crashed pages in the run summary and keeps both reports for a week. Neither fails the run. It builds on the current Servo pin. Many saved pairs come from macOS and earlier pins, so compare the two Linux builds with each other and not with the saved counts.

For a full run, replace `--urls` and its argument with `--shard N` for each N from 1 to 6, using a different report file for each shard. The runner partitions by WPT’s URL hash, uses six processes for focused checks and twelve per full shard, and reuses the generated manifest. Run full shards serially. Focused comparisons can use a separate checkout with non-overlapping WPT server ports.

The [full WPT workflow](../.github/workflows/servo-full.yml) runs all six shards on two versions of the series, on GitHub's Linux runners. It takes hours, so keep it for changes that focused pairs can't cover:

* Add the `servo-full` label to a pull request that lands many stages. It compares the last stage on the target branch with the last one on the pull request. Pending entries are not built, so land them on the branch first. Remove the label and add it again to repeat the run after a push.
* Every Sunday it compares the last stage of eight days ago with the newest on `main`. To start from another stage, or from `base`, start it by hand.

Both versions use the current Servo pin and the same runner. Every page with a loss then runs once more on both. The run summary lists the losses that repeated apart from those that did not, and neither fails the run. The reports are kept for 30 days. Compare them only with each other: the saved full runs come from macOS and the unmodified WPT server, so `servo_full.py --save` rejects these. To compare two builds made elsewhere, name the reports `STAGE-N.json` and pass their folder:

```sh
python3 scripts/servo_full.py --compare BEFORE AFTER DIR
```

With losses, the folder also needs `STAGE-N-again.json` for both builds. `--lost` prints the pages that shard N has to repeat.

WPT's HTTP/2 server stalls once a page, or a connection shared by several pages, has sent it 65,535 bytes. Which pages then time out depends on the order of the run. New focused comparisons should use the [server fix](harness/README.md#http2-uploads-that-stall) on both sides, as the build workflow does:

```sh
python3 scripts/replay_servo_harness.py --harness h2flow --out "$wpt"
```

Then add `--harness h2flow` to both `servo_wpt.py` commands. Each report records it, and a pair or full run can't mix reports with and without it. Full runs still use the unmodified server, so that they compare with the earlier ones.

Runs use one process, also with builds that give each site its own by default, so that they compare with earlier ones. Add `--multiprocess` to run pages in content processes. The report records it, and `scripts/servo_modes.py` compares runs of the two modes. See the [multiprocess notes](notes/multiprocess.md) for known differences and a short page list.

The [optional Servo runner cleanup](harness/README.md) has a separate manifest at the same WPT pin, a patch digest and paired lifecycle tests. Its dedicated checkout requires `--harness servoprocess`; the default remains the pristine pinned runner. It is not an engine stage and gives no support-score credit.

## Check rooting

Servo's `crown` lint finds JavaScript-managed values that are held without a root. Run it on the last stage when a patch touches `components/script`, and before recording a new pair.

```sh
rustup component add --toolchain 1.99.1 rustc-dev llvm-tools
python3 scripts/replay_servo.py --out "$out" --lint
```

To check parked entries before they land, name them. Their pending dependencies and the rest of each batch are included. Without a name, this checks the end of the series:

```sh
python3 scripts/land_servo.py --lint --out "$out" STAGE...
```

The [Servo build workflow](../.github/workflows/servo-build.yml) runs the same check as a separate job when a pull request gets the `servo-build` label, or when started by hand. It covers the end of the series and the entries that the pull request changes, and fails if the lint finds an error. That does not block a merge.

`--lint` installs the lint from the replayed stage into the output directory and checks the workspace without building Servo. The unpatched pin reports no errors, so every error comes from the series. An ordinary build does not run the lint. The series had 65 errors before `crowniterators`, and no build had shown them. At stage 1605, `timerclear`, on Servo `875075355c13`, it has none, and the same four warnings as at stage 1522.

Fix a report by borrowing the value, rooting it or marking its type as traced. Add an exception only on the function concerned, with `#[cfg_attr(crown, expect(crown::unrooted_must_root))]` and the reason next to it. An `expect` that is no longer needed is reported as a warning. The stages from `crowniterators` through `unrootedlocals` add these exceptions:

| Where | Why it is safe |
|---|---|
| `Document::append_constructed_stylesheet` | The caller already roots the stylesheet's owner. The neighboring upstream function has the same exception. |
| `NavigateEvent::Constructor` | Nothing allocates before the event is boxed and reflected. |
| `advance_svg_animations` | Its `NoGC` token rules out a collection while the previous sample is held. |
| `EmbeddedImageContext` | It holds a `Trusted` element, which keeps the element alive. |

### Borrows held across a collection

Tracing borrows every traced `DomRefCell` and `RefCell`, so a `borrow_mut()` guard that is still alive when a call collects panics. That needs a collection at exactly that point, which a test run seldom gives, and the lint does not look for it. [servo#51038](https://github.com/servo/servo/issues/51038) is an example: the guard in `if let Some(id) = cell.borrow_mut().take() { … }` lasts for the whole body. `safe_borrow_mut()` makes the compiler reject these. List the plain `borrow_mut()` calls that are left when a patch touches `components/script`:

```sh
python3 scripts/servo_borrows.py --out "$out"
```

It prints the guards that the series adds and that stay alive across a call given the context. Each line has the place, what keeps the guard alive, whether the field is traced, and the call with its line. A `block` guard is in the head of an `if let`, `while let`, `match` or `for`. An `argument` guard lasts while the rest of its statement is evaluated. A `binding` guard is held by a `let` until its block ends or it is dropped. A `?` after the call means no function of that name takes `&mut JSContext`. An `untraced` field is marked `#[no_trace]`, so only a call that borrows it again can panic.

`--pin` also lists what the pin already has. `--blocks` adds guards held for a whole block that passes no context on, which can still be borrowed again from inside. `--tree DIR` lists everything in another Servo checkout. The script reads the source as text and knows functions only by name, so read each line it prints.

At stage 1289 it lists 12 guards, 11 of them the pin's. Four of those are traced and held across a call that can collect, the one in the issue among them. The series adds `FinishNavigation::handler` in `navprecommit`, whose cell is untraced, and `precommitborrow` takes the value out first.

### Park and land stages

Pull requests that append to `pins.json`, this list and `focused.md` conflict with each other. Build and measure a stage as above, then park it:

```sh
python3 scripts/land_servo.py --park STAGE
```

This moves the stage and any after it to `servo/pending/STAGE` and restores the shared files. Each entry holds its patches, its one-line note and the source trees that were built. For a measured entry, parking also checks the saved comparison and keeps its `focused_sha256` in `stage.json`. Older entries without that field still use the checks inside their saved comparison and gain a digest on landing. Put longer notes in a file under `servo/notes`, not in this one, and refer to other stages by name because an entry has no number yet.

A stage can add a source, such as another crate. List the crate in `CRATES` in `scripts/replay_servo.py`. Parking moves its revision from `pins.json` to the entry, and landing puts it back. If the series has gained the same source in the meantime, both must use the same revision.

Pending entries can merge in any order, before they are measured. The Servo workflow checks that the entries a pull request changes apply to the end of the series and are formatted. Checking one member includes its pending dependencies and the rest of its batch. To run the same check:

```sh
python3 scripts/land_servo.py --check --out .runs/servo STAGE
```

Entries measured apart can change the same lines, so their patches then fit in only one order. Put `"lands_after": "NAME"` in the later entry's `stage.json`. Leave `after` alone, because it names the stage the entry was measured on.

If the entry it was measured on is dropped, point `after` at the one before that. Add a `recorded_sources` record, like those in `pins.json`, with the two stages and trees that were measured.

Until an entry has a comparison, it can list the pages it should change in `urls.txt`, one signed WPT URL per line:

```
+/css/css-flexbox/gap-015.html
-/css/css-flexbox/row-005.html?variant
```

The check rejects a URL that is repeated or missing from the pinned WPT inventory. It cannot tell whether the claim is true. `python3 scripts/servo_pending.py` adds up every pending entry, and the workflow shows the result in its run summary. A URL in several entries counts once, and as lost if any of them loses it. The dashboard adds these changes to its estimate and marks each entry as measured or claimed. A saved comparison replaces the list. Landing still needs that comparison.

To land entries, name them on an up-to-date `main` and commit the result:

```sh
python3 scripts/land_servo.py --out .runs/servo STAGE...
```

Each entry needs a comparison or a batch that ends in one. Landing checks the destination filenames, appends the stages in dependency order and replays them. If a move, table update or replay fails, the script restores the original files.

An entry can land behind stages that its comparison did not include. `recorded_sources` in `pins.json` then keeps the two measured builds. The focused table and dashboard identify the saved base. `python3 scripts/servo_results.py --measured-pair STAGE` prints the saved stage names. The build workflow uses `--pair STAGE` for the current replay instead. Both commands warn when the sources differ, even if the names agree. Patches that apply cleanly can still affect each other, so check them together with the build workflow or the next full run.

On the last build of each batch, compare one process with several. Run the 404 pages in `servo/bench/multiprocess-urls.txt` twice in each mode and compare them with `scripts/servo_modes.py`. Run `servo/bench/webdriver-tabs.py` too. Together they take about four minutes. Commit the counts that `servo_modes.py --save batch` writes to `servo/results/multiprocess`. [Checking a batch](notes/multiprocess.md#checking-a-batch) has the commands and says what to do about a difference.

Checking and landing report lost passes, missing assertions and new error outcomes for review. If a patch produces different trees on the same input trees, remeasure the affected pair. Keep runs with extra browser preferences in separate controls.

To convert a branch that already appended stages, borrow the current scripts, park its first new stage, put the branch's own scripts back, commit, then merge:

```sh
git checkout origin/main -- scripts
python3 scripts/land_servo.py --park STAGE
git restore --source=HEAD --staged --worktree scripts
git add -A servo
git commit -m "Park STAGE"
git merge origin/main
```

A branch cut before the last Servo rebase needs rebasing first.

## Find the stages behind a test or file

```sh
python3 scripts/servo_index.py --url css/css-sizing/contain-intrinsic-size/animation/contain-intrinsic-size-interpolation.html
python3 scripts/servo_index.py --file components/layout/flow/columns.rs
python3 scripts/servo_index.py --expected > .runs/expected.tsv
```

`--url` lists the saved comparisons that ran a URL, oldest first, with its status before and after each. The last line is the newest saved status. `--file` lists the stages that patch a source file, in series order. `--expected` prints every saved URL with its newest status and the comparisons that changed it. A comparison shared by a batch is named `first..last`.

Each status comes from the build and platform of its saved pair, so a current build can differ. For an assertion, use `servo_results.py --changes`.

## Check drift from upstream

```sh
python3 scripts/servo_drift.py --out .runs/servo-drift
```

This fetches the pinned and current revisions of Servo, the Stylo commit that Servo main locks, and the file lists of WPT at its pin and at master. It writes the tree after each pinned stage through a Git index, then carries each stage onto the new revisions with a three-way merge of those trees. It checks nothing out and builds nothing. Use `--servo` or `--wpt` to name another full revision.

Each stage applies unchanged, needs a three-way merge because the lines around its hunks moved, is already upstream, or conflicts. A conflicting stage is left out and the later ones are still tried. The report marks a conflict that patches a file an earlier conflict left out, because the first may be its only cause. A stage that applies can still depend on one that was left out, and a merge that succeeds can still be wrong. Only a build and its saved pair settle either.

The report also covers:

* The Rust toolchain, and patched crates whose locked version changed. A stage that patches such a crate is left out.
* Saved URLs whose Servo expectation file changed. Servo keeps one only for a test that does not fully pass. Where Servo removed it, upstream may have caught up with the stage that changed the URL.
* Saved URLs whose WPT test file changed or was removed. Changes to references and shared resources are not traced to the tests that load them.

`drift.json` keeps every row. `affected.txt` lists the URLs to run again on the new revisions. These are the URLs above, and those changed by a stage that patches a file upstream also changed.

The [Servo drift workflow](../.github/workflows/servo-drift.yml) runs the check daily and for pull requests that change it. It shows the report in its run summary and keeps the report files and the refreshed series for 30 days. A conflict does not fail the run.

### Refresh the series

The check also writes `series` in its output directory. It has the same layout as this directory: a `pins.json` with the new Servo and Stylo revisions and trees, and the patches rewritten against them. Each patch keeps the text before its first `diff` line, which holds its subject, credits and license notices. Patches for other crates are copied.

The series stops before the first stage that conflicts or is already upstream, because both need a decision. To check out the new revisions, apply it and verify every tree, or to build it:

```sh
python3 scripts/replay_servo.py --series .runs/servo-drift/series --out .runs/servo-new --build
```

For a conflict, `series/conflict` holds the stage as a patch that applies after the series and leaves Git's conflict markers in the files. The first side of each marker is upstream with the earlier stages. The second is the stage as pinned. Resolve them, save the result as a patch under the stage's own file names in a separate directory, and name the same revisions again:

```sh
python3 scripts/servo_drift.py --out .runs/servo-drift --servo REVISION --wpt REVISION --resolved DIR
```

A resolved patch replaces the merge for its stage. It must apply to the new trees and keep no conflict markers. The series then continues to the next stop. For a stage that is already upstream, compare its saved pair on the new base before dropping it from `pins.json`.

### Rebase in progress

No rebase is in progress. The last one ended with the [move to `158dd1a988`](notes/rebase-158dd1a988.md).

While one is, `rebase/target.json` names the Servo and WPT revisions that the series is being moved to, and `rebase/patches` holds the stages resolved against them. For a patched crate that Servo has moved to another version, the target also gives its revision, version and checksum. `--rebase` uses both in place of `--servo`, `--wpt` and `--resolved`. The drift workflow reports this rebase after the nightly check, with the stage that stops it. Each resolution moves that stop.

To resolve the stop, check out the refreshed series and apply the conflicting stage to the working trees. Use `-stylo.patch` in the Stylo checkout when the stage has one.

```sh
python3 scripts/servo_drift.py --rebase --out .runs/servo-drift
python3 scripts/replay_servo.py --series .runs/servo-drift/series --out .runs/servo-new
git -C .runs/servo-new/servo apply "$PWD/.runs/servo-drift/series/conflict/patches/STAGE.patch"
```

Edit the files, then save the unstaged changes as the stage's resolved patches. This runs the check again and prints the next stop.

```sh
python3 scripts/servo_drift.py --rebase --out .runs/servo-drift --save .runs/servo-new
```

Restore both working trees with `git restore .` before replaying the longer series.

* Read what upstream did to the lines first, with `git -C .runs/servo-drift/servo diff PIN TARGET -- FILE`. Both revisions are already fetched.
* Resolve the stage and not only its markers. A hunk that merged can still call something upstream changed. Only a build finds those.
* Where upstream now does part of the stage's job, take upstream's side and shrink the patch. A repository left without changes is saved as a patch with no diff, which drops that file from the stage.
* Keep what later stages use. `servo_index.py --file` lists them. The count of stages that fail after a conflict should not grow.
* Format the changed files with the settings in `scripts/check_patch_format.py`.
* Add an entry to `rebase/notes.md` with what upstream changed, what the resolution does and what to recheck.

### Hand a stop to a model

```sh
python3 scripts/servo_resolve.py --out .runs/servo-resolve --pull-request
```

This finds the stage that stops the rebase, opens a checkout as above and writes three things beside it: `brief.md` with the task and these rules, `upstream.diff` with what upstream did to the stage's files, and the stage's own patches in `pinned`. It then runs a command in that directory with the brief on standard input. The default is Claude Code without a terminal, allowed only to edit files there, read Git and run the type check. `--agent` names any other command.

`--model` and `--base-url` point Claude Code at another model, or at a local server that speaks its API. That needs no account. For a model in LM Studio, load it with a large context first, because the brief and the files it reads are long:

```sh
lms load zai-org/glm-4.7-flash --context-length 100000
python3 scripts/servo_resolve.py --out .runs/servo-resolve \
    --model zai-org/glm-4.7-flash --base-url http://localhost:1234
```

`--chat` needs no coding agent. It asks a model for replacement code directly, through any server that speaks the OpenAI chat API:

```sh
~/muse-glimmer/venv/bin/muse-inference serve --port 8765 --concurrency 1
python3 scripts/servo_resolve.py --out .runs/servo-resolve \
    --chat http://127.0.0.1:8765 --model glimmer_1_5
```

[`scripts/servo_resolve_chat.py`](../scripts/servo_resolve_chat.py) does the work. The model runs nothing and opens no file:

1. It shows the model one conflict at a time, with the lines around it and what the stage and upstream each did to that file. The model's fenced answer replaces the conflict.
2. It runs `./check`. On a failure it sends the compiler's output, the code at each place it names and the stage's diff. The model answers with `FILE`, `FIND` and `REPLACE` edits. An edit applies only to a file the stage changes, and only where its `FIND` text appears once.
3. It repeats step 2 up to `--rounds` times, six by default, then writes `note.md` from the model's account of each step.

Each stop adds a line to `trials.jsonl` in the output directory: the command, the model, the attempts, the minutes, what each attempt failed and whether the result was kept.

The command's work is judged afterwards, whatever it reports:

* No conflict marker is left, and something of the stage remains.
* The saved patches apply after the refreshed series.
* No more later stages fail than before.
* `rustfmt` accepts the changed lines, with the check and settings of `scripts/check_patch_format.py`.
* `./mach check` passes with the checked-out Stylo and prints no compiler warning. This needs Servo's build prerequisites and its Rust toolchain, and the first run compiles every dependency, which took under two minutes on an 18-core Mac. The command can run the same check as `./check`. The series is checked once before the stage is applied, and a failure there stops the run.

`--no-check` skips the type check on a machine that cannot build Servo. Nothing then compiles the work before it is saved, so build it before trusting it. In one trial without the check, a local model's resolution of `orthogonal` passed every other gate while calling `ConstraintSpace::new` with an argument missing.

A failure goes back to the command with the brief, up to `--attempts` times. Work that passes is saved to `rebase/patches`, and the note the command wrote is added to `rebase/notes.md`. Work that fails is left in the checkout and nothing is saved. `--stops N` goes on to the next stop.

`--pull-request` needs a clean working tree. It commits the rebase files to a new `rebase/STAGE` branch, opens a draft with the `servo-rebase` label and returns to the branch it started on. It skips a stage that already has that branch, so a nightly run waits for the last draft to merge.

### Run it each night

[`scripts/servo_rebase_nightly.sh`](../scripts/servo_rebase_nightly.sh) is one night's run on a machine with a local model. It pulls `main` and starts `muse-inference`, unless a server already answers on its port. It then runs the runner with `--chat` and `--pull-request` at low priority, and stops the server if it started it. A stop that the model resolves becomes a draft pull request. A stop it cannot resolve leaves a line in `.runs/servo-resolve/trials.jsonl` and nothing else. While no rebase is in progress it prints that and stops before starting the model. Committing a `rebase/target.json` to `main` is what starts the next one.

Give it a clone that nothing else uses, because the runner switches branches there. On a Mac:

* Keep the clone on the internal disk. A launchd job cannot read an external disk until the user allows it in Privacy settings.
* Two files in this repository have names that differ only by case. On a disk that ignores case, leave them out, or the tree is never clean:

```sh
git clone --no-checkout https://github.com/jonathanKingston/browser-engine-experiments.git ~/servo-rebase-nightly/repo
cd ~/servo-rebase-nightly/repo
git sparse-checkout init --no-cone
printf '/*\n!/servo/libraries/react/src/stream.jsx\n' > .git/info/sparse-checkout
git checkout main
```

A launchd agent in `~/Library/LaunchAgents` then runs the script from that clone. This one runs at 04:30, after the hosted drift check:

```xml
<key>Label</key>
<string>local.servo-rebase-nightly</string>
<key>ProgramArguments</key>
<array>
    <string>/bin/sh</string>
    <string>/Users/NAME/servo-rebase-nightly/repo/scripts/servo_rebase_nightly.sh</string>
</array>
<key>StartCalendarInterval</key>
<dict>
    <key>Hour</key>
    <integer>4</integer>
    <key>Minute</key>
    <integer>30</integer>
</dict>
<key>StandardOutPath</key>
<string>/Users/NAME/Library/Logs/servo-rebase-nightly.log</string>
<key>StandardErrorPath</key>
<string>/Users/NAME/Library/Logs/servo-rebase-nightly.log</string>
```

`launchctl bootstrap gui/$(id -u) FILE` loads it, and `launchctl kickstart gui/$(id -u)/local.servo-rebase-nightly` runs it once now. Run it once that way before trusting the schedule: a launchd job starts with a bare path and none of a terminal's settings.

The job does one stop a night and then waits. While a stage's `rebase/STAGE` branch exists and `main` lacks its patch, later nights skip it. Merge the draft to move on. To have a stage tried again, close its draft and delete the branch.

The runner leaves these to a person: a stage that upstream already has, a stage that patches another crate, and a resolved patch that no longer applies. It does not build Servo or run tests. The label below does.

Add the `servo-rebase` label to the pull request to build it. The [Servo build workflow](../.github/workflows/servo-build.yml) refreshes the series, builds both sides of a comparison and runs that comparison's saved URLs on the pinned WPT revision. On a `rebase/STAGE` branch it runs that stage's own comparison, if it has one. Otherwise it runs the newest comparison the series reaches, which says little about an earlier stage: the first build of `orthogonal` passed on the next stage's 165 URLs, and its own 1,332 then showed a page that the resolution had broken.

The runner is not the machine that saved the comparisons, and it differs from them on a few pages whatever the series. [Pages the hosted runner decides differently](notes/hosted-runner-differences.md) lists the ones with a known cause, by pair. Before blaming a resolution for a page, build the same stage without rebase mode and see whether the runner differs there too. Each build keeps its raw logs, which hold the screenshots of the reftests that failed. Compare the result with the saved row. A pass the stage no longer gains needs a reason: the first build already passes it because upstream caught up, or the resolution lost it. The saved pairs mostly come from macOS, so judge the two Linux builds against each other.

### Finish a rebase

1. Run the pages in `affected.txt` on both patched builds. Repeat each loss and find its cause.
2. Run a selection on four builds: both revisions, with and without the series. Save it as the report that [rebases.json](rebases.json) names.
3. Archive the old `pins.json` and patch digests under `history/`. Use a commit on `main` that has the old patches.
4. Replace `pins.json` and the patches with the refreshed series. Delete `rebase/target.json` and `rebase/patches`, and move the notes to `notes/`.

Pending entries keep the trees they were measured on. `land_servo.py --check NAME` tries one at the end of the new series, and says when it needs refitting.

## Look for memory errors and data races

`replay_servo.py --sanitizer asan` and `servo_wpt.py --sanitizer asan` build a stage with AddressSanitizer and run it. `tsan` does the same with ThreadSanitizer. `scripts/servo_sanitizer.py` counts the distinct reports of those runs and of the fuzzer's. The [sanitizer notes](notes/sanitizer-builds.md) have the commands, the results and the time each step takes.

## Time page loads on recorded sites

Live sites change between visits, so two loads of one cannot be compared. Firefox's performance tests load recorded copies instead. [`scripts/servo_pageload.py`](../scripts/servo_pageload.py) replays the same recordings to Servo, Chrome and Firefox and times each load. [The saved run](results/pageload/README.md) has the results. This is a separate test from the sample of popular sites, which counts the sites that load. This one times a fixed set of pages.

The sites are the 15 in the desktop page-load set of Firefox's raptor tests: Amazon, Bing, BuzzFeed, CNN, ESPN, Fandom, Google Docs, Google Search, Google Slides, IMDb, Microsoft, Reddit, Twitter, Wikipedia and YouTube. [`pageload.json`](pageload.json) lists each recording by file name, size and SHA-512, as Firefox's own manifests do, with the Firefox revision they came from. The recordings are full copies of other companies' pages, 236 MB in all, so they stay out of this repository. The script downloads each one from Mozilla's tooltool server by its digest, keeps it under `.runs/pageload` and refuses a file whose size or digest differs. The list pins the mitmproxy releases that replay them and raptor's playback script in the same way.

```sh
export RUSTUP_TOOLCHAIN=1.99.1
python3 scripts/replay_servo.py --out .runs/servo-pageload --through svgimagesize --build --optimized
python3 scripts/servo_pageload.py --run .runs/pageload/run.json \
    --servo .runs/servo-pageload/servo/target/release/svgimagesize-optimized
python3 scripts/servo_pageload.py --save .runs/pageload/run.json
python3 scripts/servo_pageload.py --table
```

The saved run times `svgimagesize`, the stage of the latest full run. Name another landed stage in both commands to time it. `--optimized` builds with Servo's own release settings. The quick build that the WPT runs use has a low optimization level, and `--save` refuses its timings. `--save` also checks that the run has every pinned site in all three browsers, then replaces [`results/pageload/run.json`](results/pageload/run.json). `--table` prints the medians of the saved run. Paste them into [`results/pageload/README.md`](results/pageload/README.md), with the machine and versions from `run.json`. A test fails while the page and the run differ.

The run needs Linux on x86-64 or macOS, Python 3.12, `chromedriver` and `geckodriver`, and network access to `tooltool.mozilla-releng.net`, which redirects to `net-mozaws-prod-tooltool.s3.amazonaws.com`, and to `raw.githubusercontent.com`. Chrome and Firefox come from `PATH` unless `--chrome` and `--firefox` name them. `--sites`, `--browsers` and `--rounds` make a shorter run. `--screenshots DIR` saves what each browser painted on its first load of each site, to check by eye. `--mitmdump VERSION=PATH` replays with another copy of mitmproxy on a machine that has no pinned release.

For each site the script starts mitmproxy with raptor's `alt-serverplayback.py` and the options raptor passes it. A request gets its recorded answer, and a request the recording lacks gets a 404, so nothing reaches the network. Raptor replays with mitmproxy 12.2.1, and with 11.0.0 for Google Search. Each sample starts a new browser with a new profile and a 1024×768 viewport, loads the page through the proxy over WebDriver, waits two seconds and reads the times from the page. The browsers take turns, five times each by default, and the order rotates so that none always goes first.

The replay has one addition of ours, in [`replayed.py`](bench/compare/replayed.py). Firefox, which made the recordings, sends a `|` in a path as the page wrote it. Chrome and Servo send `%7C`, and the playback script matches the exact path. Without the addition, both load Amazon without its style sheets and most of its scripts. A request for a path that the recording holds with a `|` gets the recorded spelling. The same file logs each answer, so every sample records how many requests the recording answered and how many it lacked.

mitmproxy makes a new certificate authority for each site in a temporary directory. Servo adds it to its trusted roots with `--certificate-path` for that process and takes the proxy from its `network_http_proxy_uri` and `network_https_proxy_uri` preferences. Chrome and Firefox get the proxy and `acceptInsecureCerts` as WebDriver capabilities of that one session. Nothing changes the system's trusted roots, a browser's installation or a profile that outlives the sample.

Load time is the end of the load event. First contentful paint comes from the page's paint entries, and largest contentful paint from its `largest-contentful-paint` entries. Servo reports the largest paint only with its `largest_contentful_paint_enabled` preference, which the script turns on. A sample counts when the navigation finishes in 60 seconds without an error, the recording answered the page's own URL and the page reports a load event. Otherwise the table names what went wrong, such as `timeout`, `crash` or WebDriver's `unexpected alert open`. A site loads in a browser when most of its samples count. The table gives the median of those samples. The dashboard's readiness row takes each browser's geometric mean over the sites that load in all three.

To move the list to a newer Firefox, run `python3 scripts/servo_pageload.py --pin CHECKOUT` on a checkout of `mozilla-firefox/firefox`. It reads raptor's `browsertime-tp6.toml` for the sites and the manifest each one uses, and stops if a site replays with options this script does not have.

## Record full runs

[Local runs](results/full/runs.json) start with the unpatched local `base`. Record new builds in patch order, after testing their separate focused pairs. Use all six shards from the same stage on the same platform. For a fresh series use a separate experiment checkout with an empty `servo/results/full` directory.

```sh
python3 scripts/servo_full.py --save "$stage" "$out"/full-"$stage"-?.json
python3 scripts/servo_score.py
python3 scripts/servo_score.py --check
python3 scripts/servo_peers.py
python3 scripts/servo_peers.py --check
python3 scripts/blitz_overlap.py
python3 scripts/blitz_overlap.py --check
python3 scripts/servo_full.py --summary
```

From `hyphensproperty` on, build full runs with `--media-stack gstreamer` and the default libwebrtc, so that pages with audio, video and calls can pass. The tests use fake cameras and microphones, never real ones. Before the first shard of a new GStreamer build, open a page that plays media in it and close it again. On macOS the first launch can freeze for about 16 seconds, which times out the first pages. Focused pairs can stay on dummy media, but only compare builds with the same backends.

A full run can repeat the stage of the run before it when the setup changes: the WebRTC backend, the media backend or `--multiprocess`. The repeat is saved as the stage and what is new, such as `hyphensproperty-gstreamer`. The two runs share their patches, so their difference is what the setup alone changes. The dashboard marks the place on its chart. Older runs are not converted, because that needs a new build and run of each stage. Do this whenever the setup changes, before scoring new patches on it.

`multiprocessdefault` gives each site a process of its own, and full runs score that mode from then on. The first full run at that stage or a later one is a pair of the same build:

1. Run and save the six shards as before, in one process.
2. Run them again with `--multiprocess` and save them, which adds `STAGE-multiprocess`. This is the run that counts.

Every later full run uses `--multiprocess` alone. `servo_full.py` refuses a one-process run after that, and a later stage while the second half of the pair is missing. `servo_score.py` refuses to score until it is there. `--multiprocess` keeps the browser's output beside each report, so check the free disk space first.

The import verifies the WPT pin, product, stage, platform, duplicates and exact URL inventory. The compressed baseline retains every normalized URL status and ordered assertion name and status. Later files store complete replacement rows only where the outcomes changed. Each file identifies the Servo and Stylo source commits for base or all active source trees for patched builds and pins its predecessor by hash. The index uses SHA-256 of the uncompressed JSON. This keeps the table reproducible without publishing timestamps, console output or per-test diagnostics.

Use `python3 scripts/servo_full.py --changes "$stage"` for every changed URL and assertion since the preceding local run. Inspect the losses, including missing repeated assertions, before interpreting the net change. The score table, per-area CSV and work queue use the last verified full inventory. A local result can differ from the public nightly because of the build, operating system, media backend and timing.

`python3 scripts/servo_dashboard.py` writes a one-page dashboard of these results to `.runs/servo-dashboard`. It opens with one figure for each part of the readiness checklist that has one: the URLs that Chrome and Safari both pass, the sampled sites, Speedometer, crashes, and how many checks are measured. It shows Servo beside Chrome, Firefox, Safari and Ladybird, each browser's passes that Servo misses by full run, the URLs the other browsers agree on, a burndown of the oldest failing URLs with a chart and table by the year each test joined WPT, a burndown of the crashes by full run, the pages left in each focus area of the yearly Interop project, the focused pairs since the last full run, an estimate that applies their URL changes to it, the same estimate beside the WPT shares, the Interop scores and the year of public runs, the patch notes and every browser's pass rate by area. A readiness checklist near the top lists what a browser with a stable release tracks, from benchmarks and real sites to security and shipping. [`readiness.json`](readiness.json) holds the list. Each check names the WPT directories to add up, names a measure that `servo_dashboard.py` computes from a saved result, or gives a value and a link to one. A check with neither shows as "no data". Serve the folder over HTTP, because the page fetches `data.json` beside it. The Servo workflow builds the same page for each pull request that changes `servo/` and keeps it as the `servo-dashboard` artifact. The Servo dashboard workflow publishes it to [GitHub Pages](https://jonathankingston.github.io/browser-engine-experiments/) from `main`.

The dashboard leaves out every URL with "tentative" in its path, for all browsers. WPT uses that word for tests that no agreed specification covers. The reports and tables in `results/` still count them, so their totals are higher than the dashboard's. The checks for flaky pages and for several processes keep them too, because their samples were drawn from all pages.

That workflow also runs daily, so that the page can show the newest stable and nightly runs on wpt.fyi. `python3 scripts/servo_latest.py` counts them on the same URLs and writes `latest.json` beside the page. The charts, scores and comparisons don't use it. They keep the runs in [browsers.json](results/browsers.json).

The Speed section charts Speedometer 3 scores by stage, for the series, unpatched Servo and Safari's engine on one Mac. It reads `results/speedometer.json`, which has one line for each timed stage. `scripts/servo_benchmarks.py` makes the runs and adds them. Do that after a batch of stages lands, so that a slowdown can be traced to it. [The note](notes/speedometer-history.md) has the commands and the method. [An older note](notes/speedometer-baseline.md) traces earlier slowdowns to their patches.

The first chart has a second line for the URLs that the newest Chrome Canary and Safari Preview both pass. It uses the saved copy in `results/nightlies.json.xz`, so the line doesn't move from day to day. `python3 scripts/servo_latest.py --save` refreshes the copy. Do that after the reference results change, too.

A chart beside the other browsers follows each of them over a year, with our latest full run above the newest Servo nightly. It takes a public run of each browser about every thirty days, and counts only the URLs that all of those runs include, so a line rises when a browser passes more of the same tests and not when WPT gains tests. It opens on the URLs among them that Chrome and Safari both pass, the measure of the first figure, and can show every shared URL. For now that leaves out the test262 suite, which the public runs gained between April and May 2026. The runs and the URLs are saved in `results/history.json.xz`. `python3 scripts/servo_latest.py --history` rewrites that file with the year up to today. Do that about once a month and after the reference results change.

The page takes test ages from `results/first-added.tsv.xz`. When the WPT pin or the reference results change, rewrite it with `python3 scripts/servo_age.py --wpt .runs/wpt --save`. The script says how to fetch the history it needs.

It takes the Interop focus areas and their tests from `results/interop.json.xz`. `python3 scripts/servo_interop.py --save` rewrites that file when the WPT pin moves or a new year starts, and the script says what to download. Without `--save` it prints the same table, with the pages that open pull requests claim. [The note on it](notes/interop-focus-areas.md) compares that list with the priority list.

It also charts each year's Interop score, from 2021 on, the way wpt.fyi works it out. Our score comes from the full runs. The scores of the other browsers, the public Servo nightlies and the lines that wpt.fyi published are in `results/interop-scores.json.xz`. `python3 scripts/servo_interop.py --scores` rewrites that file. Do that after `--save`, after the WPT pin moves, and now and then to extend the lines. Unlike the rest of the dashboard, these scores count tentative tests, because the official ones do. `scripts/servo_interop_scores.py` lists the other differences.

The known security advisories for the crates in Servo's `Cargo.lock` are in `results/advisories.json`, for the newest stage and for unpatched Servo. A readiness check on the dashboard shows them. `python3 scripts/servo_advisories.py --cargo-audit PATH --save` counts them again. [The note](notes/dependency-advisories.md) lists them and says what the count leaves out.

The distinct reports of the AddressSanitizer and ThreadSanitizer builds are in `results/sanitizer.json`, for the newest stage that has such builds and for unpatched Servo. A readiness check on the dashboard shows AddressSanitizer's count, with ThreadSanitizer's in its note. `python3 scripts/servo_sanitizer.py --stage STAGE --sanitizer asan --fuzz DIR --wpt RAW --save` counts a build's reports again.

The JetStream and MotionMark scores are in `results/benchmarks.json`, for the newest stage measured, unpatched Servo and Chrome on one machine. A readiness check on the dashboard shows the series' JetStream score beside Chrome's. The MotionMark scores come from a machine without a GPU, so they only compare Servo builds with each other. The dashboard's MotionMark check counts the tests that run to the end instead. `scripts/servo_benchmarks.py` runs these too, and [the note](notes/jetstream-and-motionmark.md) has the commands and the scores of each test. [Another note](notes/javascript-speed.md) explains the gap to Firefox and Chrome.

The pages whose result changes between runs of one build are in `results/flaky/`, for the newest stage measured, unpatched Servo and four browsers' runs on wpt.fyi. A readiness check on the dashboard shows the share for the series. `scripts/servo_flaky.py` picks the sample and saves the runs, and [the note](notes/flaky-results.md) has the method.

The WPT pages of each Baseline web feature are in `results/baseline.json.xz`. `python3 scripts/servo_baseline.py` counts the features that Servo and the other browsers pass. A readiness check on the dashboard shows them. Rewrite the file when the WPT pin or the reference results change. [The note](notes/baseline-features.md) has the figures, the rule and the commands.

The dashboard's WebGL section counts the pages of the Khronos WebGL suite that pass, from [`results/extra/webgl.tsv.gz`](results/extra/webgl.tsv.gz). It has one line for the pages outside `deqp` and one for `deqp`. A page passes when every run of it passes. These pages are outside the WPT inventory, so no score includes them, and only the readiness check for WebGL reads them. [`results/extra/webgl.json`](results/extra/webgl.json) holds the date and the renderer of the run, so change it with each new run. [The note](notes/extra-suites.md) has the method.

The dashboard shows how much of WPT Firefox and Safari could pass, given the positions that Mozilla and WebKit have published on new features. The positions and the pages they cover are in [`results/standards-positions.json`](results/standards-positions.json), and [`position-links.json`](position-links.json) holds the links made by hand. `python3 scripts/servo_positions.py` prints the counts. Refresh the saved copy now and then, and after the WPT pin moves. [The note](notes/standards-positions.md) has the rules, the figures and the command.

The dashboard counts the tests of features that a browser plans to remove, from `removals.json`. They stay in every score. [The note](notes/features-being-removed.md) lists them and says how to refresh the list.

The dashboard's two real-site checks come from [`results/sites.json`](results/sites.json), once a run is saved there. [`sites.txt`](sites.txt) is the sample: 100 origins drawn from the 1,000 most visited in the Chrome UX Report, less adult, gambling and piracy sites. Live sites change between visits and turn away browsers they don't know, so `python3 scripts/servo_sites.py --record DIR --browser chrome=PATH` first loads each home page in Chrome and keeps every answer as a HAR file. `--replay DIR --browser servo=PATH --browser chrome=PATH --report run.json` then loads each page from its recording in every browser named, through a local mitmproxy that answers from the recording alone. A site counts when it let Chrome in and Chrome shows text on it again from the recording. Servo counts on it when it loads the page with at least half of Chrome's text. A crash or a hang counts on those sites only, because a recording of a site that kept Chrome out can redirect to itself. A recording has no body for a first page that a script replaced at once, so the proxy redirects that address to the page that came next. A site with no text in Chrome has nothing to compare and doesn't count. `--save STAGE run.json` keeps the run. Recording needs the `playwright` package and replaying needs `mitmdump`. The recordings are copies of other people's pages, so keep them out of the repository. The [Servo sites workflow](../.github/workflows/servo-sites.yml) does all of this on a GitHub runner for the newest stage, an upstream Servo nightly, Chrome and Firefox when a pull request gets the `servo-sites` label, and keeps the reports for a week. Each run records afresh, so its browsers compare with each other and not with an earlier run.

`python3 scripts/servo_safari.py` loads the same 100 pages in Servo and in Safari's engine on a Mac, and compares where each element is. [The note](notes/safari-sites.md) has the figures and what still differs. The dashboard shows them from [`results/safari-sites.json`](results/safari-sites.json), under Readiness. No score uses them.

The dashboard also compares media pages on the dummy and GStreamer backends, from `results/media.json.gz`. No score or estimate uses them. To replace them, build the last stage once with each `--media-stack`, run the same media URLs on both, and pass the two reports to `python3 scripts/servo_media.py --save STAGE DUMMY GSTREAMER`.

`python3 scripts/servo_devtools.py` tries 51 features of the developer tools through Servo's devtools server, with Firefox as the control, and keeps the answers in `results/devtools.json`. [The note](notes/developer-tools.md) has the figures and says what fails.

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

The [full run through svgroot](results/full/svgroot.json.xz) covers all 128,648 inventory entries exactly once across six shards. It counted 96,836 complete passes (75.27%) and 319 skips. Of the 95,184 URLs passed by both Chrome and Safari, Servo passed 83,369 (87.59%).

Compared with stage 106, 1,052 URLs gained a pass and 100 lost one. Assertions gained 11,512 passes and lost 217. Fragmentation, multicolumn layout and editing account for 626 of the new page passes. Crash reports fell from 273 to 40, while timeouts increased from 1,919 to 1,942. The media backend and the harness can change how a failed URL ends. A crash that becomes a timeout still counts as a failed URL.

Stage 106 used `eeea6a9254` and stage 159 used `d7997db411`. The 952-pass difference includes the change of upstream revision. See the [focused upstream comparison](results/progress.md#focused-rebase-comparison) for checks which held the patch series constant. Later patches are measured separately.

The [paired rerun](results/batches/tryorder-svgroot.json.gz) covers all 266 URLs that lost a page or assertion pass or newly reported an error, timeout or crash. It reproduced 76 of the 100 page losses and 62 of the 217 assertion losses. A further 32 assertion losses appeared only on repeat. Of the repeated page losses, 37 were in CSS fragmentation and multicolumn layout, and 11 in SVG text. Check the reference rendering as well as the test before treating a lost match as a regression.

Of the 40 crash reports, 27 also crashed at stage 106. All 27 are in the [recurring set](results/recurring.csv) checked through stage 204. None of the 13 newly reported crashes repeated in the paired rerun. These reruns do not replace the original full results.

### First 265 patches

The [full gridaxes run](results/full/gridaxes.json.xz) passed 97,522 of 128,648 URLs (75.81%). Against stage 159 that is 711 gains and 25 losses. In the Chrome and Safari intersection, 550 gains and 15 losses brought Servo to 83,904 of 95,184 (88.15%). Assertion passes rose by 14,651. CSS Typed OM accounted for 256 of the page gains and IndexedDB for 131. All six shards used the same Servo and WPT pins as the preceding full run.

The [paired rerun](results/batches/svgroot-gridaxes.json.gz) covers all 43 pages with a lost pass or a newly reported error, timeout or crash. Seven of 25 lost page passes repeated, along with eight of 65 lost assertions. The page losses were four reversed flex cases, two wrap-inside cases and one iframe timing case. The assertion losses involved the iframe, four encoding checks and three SVG path checks. The path test reuses element IDs and leaves a stylesheet behind when an earlier assertion fails. All original outcomes remain in the score.

Six URLs reported a crash, down from 40. Three also crashed at stage 159. None of the three newly reported crashes repeated on the paired selection. Two of the recurring reports are [watchdog timeouts](results/recurring.csv) involving mutation during unload and form validation. These still count as crashes.

### First 394 patches

The [full siblingsubtree run](results/full/siblingsubtree.json.xz) passed 98,575 of 128,648 URLs (76.62%). From stage 265, 1,095 pages gained a pass and 42 lost one. The Chrome and Safari intersection gained 783 and lost 19, reaching 84,668 of 95,184 (88.95%). Individual assertions gained 9,085 passes and lost 97. Both builds use the same Servo and WPT revisions. The [support table](results/progress.md) counts each URL once, using the macOS run.

The [paired rerun](results/batches/gridaxes-siblingsubtree.json.gz) covered all 67 pages that lost a pass at either level or newly reported an error, timeout or crash. It reproduced 24 of the 42 page losses and 21 of the 97 assertion losses. In three Canvas layer tests the test pixels never changed. Both builds lack `beginLayer`, and the reference started painting shadows. Those losses remain in the score.

Timeouts fell from 1,939 to 1,898. Of the 14 reported crashes, two also occurred at stage 265. Two of the 12 new reports reproduced in the paired run. Both involve `font-size: math` on an offscreen canvas, on the page and in a worker. Toggling the MathML preference at the boundary reproduced the failure independently of the Canvas shadow and pattern patches.

### First 531 patches

The [full canvasmath run](results/full/canvasmath.json.xz) passed 99,441 of 128,648 URLs (77.30%). Compared with stage 394, 894 pages gained a pass and 28 lost one. The Chrome and Safari intersection gained 661 and lost 22, reaching 85,307 of 95,184 (89.62%). Individual assertions gained 2,282 passes and lost 135.

All six macOS shards used the same Servo and WPT revisions as stage 394. The measured trees for Servo and Taffy were `725fe491f0e4119b338119f08c0916f95aeb6f02` and `a000579c29ca28ccadbe2f78d00ab089814124b0`. The result file names the trees pinned when it was saved, so [the historical pins](previous.json) keep the measured ones beside them, under `measured` in the `canvasmath` record. Those two trees are not in the repository and cannot be rebuilt from it. The replay series includes formatting changes checked by formatting both versions of the affected Rust files and comparing the results.

The [paired rerun](results/batches/siblingsubtree-canvasmath-losses.json.gz) covered all 97 pages that lost a pass at either level or newly reported an error, timeout or crash. Fourteen of 28 page losses and 59 of 135 assertion losses repeated. Another 30 assertion losses appeared on the rerun. Thirteen previous crash reports cleared and eight new ones appeared, for nine total. Only the history traversal crash repeated among the eight new reports.

Later focused checks recovered the file input and popover inside clamped lines, the flex baseline during font loading and two shape gradient cases. Dynamic MathML operator spacing and an SVG paragraph background still need corrections. The [support table](results/progress.md) keeps every original full result, including failures subsequently resolved in focused runs.

No bisect over stages 394–531 was run for the fourteen page losses that repeated. This is what each page did in the later full runs, through `svgimagesize` at stage 1210. Thirteen pass there.

| Page | After stage 531 | At stage 1210 |
|---|---|---|
| `mathml/presentation-markup/operators/mo-form-dynamic.html` | Fails at 531 and 638, passes from 819. Stage 448 kept an operator's inferred form in a box that stage 491 began to reuse. Stage 739 rebuilds such operators with their row. | PASS |
| `css/css-overflow/line-clamp/line-clamp-034.html`, `line-clamp-037.html`, `line-clamp-form-fieldset-001.tentative.html`, `line-clamp-form-input-001.tentative.html`, `line-clamp-with-popover-001.html` | Fail at 531 only, pass from 638. | PASS |
| `css/compositing/mix-blend-mode/mix-blend-mode-paragraph-background-image.html` | Fails at 531 and 638, passes from 819. Its SVG background has no dimensions and covered 2,178 of the tile's 10,000 pixels until the correction recorded with the checks through stage 823. | PASS |
| `css/css-flexbox/flex-baseline-overflow-hidden.html` | A failing assertion at 531 only. The baseline was read while the font loaded. | PASS |
| `css/css-shapes/shape-outside/shape-image/gradients/shape-outside-radial-gradient-003.html` and `-004.html` | A failing assertion at 531 only. | PASS |
| `IndexedDB/idbtransaction-oncomplete.any.sharedworker.html` | A failing assertion at 531, 846 and 894, passes at 638, 819, 825 and 1210. Unstable. | PASS |
| `html/semantics/forms/the-input-element/show-picker-does-not-focus.html` | ERROR at 531 and 819, passes at the other five. Unstable. | PASS |
| `infrastructure/testdriver/click_iframe.html` | A failing assertion at 265, 531, 638 and 825, passes at 394, 819 and from 846. Unstable, and already so before stage 394. | PASS |
| `intersection-observer/v2/delay-without-track-visibility.html` | Passes at 819 and 846 and fails one assertion at 531, 638, 825, 894 and 1210. Unstable. | OK, with "'delay' throttles the frequency of notifications without trackVisibility" failing |

Each of the four unstable pages changed result at least twice across these runs. Three of them did so between `scrollsettle` and `containershorthand`, which are six stages apart. A page like that can lose its pass in two runs of one build pair without a patch in 394–531 being the cause, and a bisect would need repeats of each build to say more. The last one counts notifications against a timer.

### Web Animations stages before the preference was on

Stages 518–529, 535–545 and 552–557 are behind `dom_web_animations_enabled`. The runner used the standard preferences, which left it off until stage 691 added it to the experimental profile. So the focused pairs of those stages show no change, such as [`animationprogress`](results/focused/animationprogress.json.gz) at 6 / 50 before and after, and no saved pair has the feature on at both ends of them. The three [controls that force the preference](results/controls/historyobjects-cssdetachgroups-pref.json.gz) start at stage 566, after all of them.

The [`scrollsettle` full run](results/full/scrollsettle.json.xz) at stage 819 is the first to measure these stages with the feature on. Between the full runs at 638 and 819, `web-animations` went from 35 to 169 of 209 URLs, `css/css-animations` from 121 to 189 of 220 and `css/css-transitions` from 86 to 129 of 151. The [1,278-page animation check](results/batches/svgeventoffsets-scrollsettle.json.gz) from stage 690 to 819 spans the switch. Both measure the stages together with everything else up to 819. What each of the earlier patches changes on its own was never measured.

### Upstream comments that stages 466, 520 and 522 remove

Three patches delete upstream comments that their change does not make wrong:

- 466 removes `// TODO: check inline-axis is parallel to main axis, check no auto cross margins` from `components/layout/flexbox/layout.rs` and implements only the auto margin half.
- 520 removes the quoted specification text in `AnimationEffect::GetComputedTiming`, and a `FIXME` about placeholder values.
- 522 removes the numbered steps of the keyframe algorithms it rewrites, and the note that says where the implementation departs from them.

They are not restored in place. A comment is part of the source tree, so putting one back changes the Servo tree hash of that stage and of every later one, more than a thousand in all. Each saved focused pair and full run is checked against those hashes. The only re-pin the reader accepts without a new measurement is a pair of trees that differ by formatting, and a comment is not formatting. Restore them when a patch is next rewritten for another reason, or when it is prepared for upstream. No later patch puts any of them back.

### History object restoration

Stage 432 lets the history traversal test reach a state containing ImageData. Reading that state without its object table could stop Servo. Stages 565 and 566 handle missing data as a clone read failure and retain the tables with the live document. State after a full document eviction remains outside this change.

The [77-page comparison](results/focused/historyobjects.json.gz) kept all 70 URL passes and gained 28 passing assertions. The history test now reaches 28 of 29 assertions before timing out on traversal order. It receives no URL pass credit. In a separate same-origin iframe check, the guard alone restored the original pixel values on 0 of 8 traversals. Retaining the table restored them on all 8, including after an earlier result was mutated.

### First 638 patches

The [full svgsubpixels run](results/full/svgsubpixels.json.xz) passed **99,618 of 128,648 URLs (77.43%)**. Against stage 531, 200 pages gained a pass and 23 lost one. Among pages Chrome Stable and Safari Stable both pass, 143 gained and 13 lost a pass, bringing Servo to 85,437 of 95,184 (89.76%). Individual assertions gained 911 passes and lost 103. The six shards had 1,875 timeouts and eight crash reports.

The [matched repeat](results/batches/canvasmath-svgsubpixels.json.gz) covers 51 URLs selected for pass losses and new severe outcomes. Nine of the original URL losses and nine assertion losses repeated. One other URL loss and 18 other assertion losses appeared. Only the anchor download case repeated among the seven new crash reports. It hit the runner watchdog. Rapid ordinary clicks again commit the last requested URL by stage 682. The download case still times out. These repeats do not change the full score.

Two balanced text cases ignored clamping when a prefixed declaration was also present. Both recovered by stage 665. Two skew cases with invalid units recovered after the change to SVG transform parsing. A table caption check still depends on whether different boxes see the same font while Ahem loads. Its widths agree once fonts settle. Initial MathML spacing checks are also sensitive to font delivery on both sides of this comparison.

All shards used the same pinned Servo, WPT, dummy media backend and experimental settings as stage 531. The measured Servo tree was `3ed2d8bcc416609fb84231294a2f9ac6ec43e140`, kept under `measured` in the `svgsubpixels` record of [the historical pins](previous.json). Replay includes Rust formatting changes verified by comparing the formatted sources.

### Focused checks through stage 823

The [batch table](results/focused.md) identifies the exact endpoints of each matched pair. Page and assertion changes belong to the pair as a whole. The selections overlap.

* With `--pref=dom_web_animations_enabled=true` on both sides, 210 URLs gained 29 page passes and 199 assertions but lost six assertions from [stage 566 to 596](results/controls/historyobjects-cssdetachgroups-pref.json.gz). Relative to the same baseline, [638](results/controls/historyobjects-svgsubpixels-pref.json.gz) gained 32 pages and 209 assertions, and [690](results/controls/historyobjects-svgeventoffsets-pref.json.gz) gained 37 pages and 234 assertions. Neither later comparison lost a page or assertion.
* The [1,278-page animation check](results/batches/svgeventoffsets-scrollsettle.json.gz) used the regular experimental settings at stages 690 and 819. It gained 618 pages and 18,430 assertions with no lost passes at either level. After enabling Web Animations, slot reindexing, invalid range handling and cycle detection needed follow-up corrections. The custom property check retains animation provenance without skipping CSS-wide keyword handling.
* The [47-page review](results/batches/historyobjects-scrollsettle.json.gz) repeats every page with a lost pass at either level or a new error, timeout or crash in a focused pair from 567 through 819. Compared with stage 566, 22 pages gained a pass and two lost one. Assertions gained 111 and lost none. Both losses are outer SVG transform comparisons. Applying equivalent CSS matrices to the old build reproduces the raster differences. The zoom case also needs CSS zoom. Five previously failing pages now time out, covering transition completion, iframe scroll completion, seeking past an SVG repeat and two cross-document history traversals.
* The history traversal check now passes all 38 assertions, including ImageData after a round trip. Dynamic MathML operator spacing and an SVG background with unspecified dimensions again match their references. The corrected SVG paints all 10,000 pixels of the 100 by 100 tile, up from 2,178.
* [Stage 820](results/focused/navjscompletion.json.gz) restored navigation cases that stalled when a script returned a string after starting a new document request. The 88-page comparison gained three pages and 20 assertions with no losses. Both native tests for superseded and delayed navigation approvals passed.
* [Stage 821](results/focused/coloroverride.json.gz) restored an editing assertion after inserting HTML at a collapsed selection. All 13 pages still have failures, with 33 more passing assertions and no losses.
* A shadow-root animation test in the 819 full run recorded a native signal while starting iterator conversion. [Stage 822](results/focused/animationkeyframeroot.json.gz) roots the keyframe input across effect allocation. [Stage 823](results/focused/argumentobjectroot.json.gz) also roots WebIDL object arguments while later conversions can run script. The same 61 URLs and all 602 assertions had identical outcomes at 821, 822 and 823. Two reversed repeats of 14 pages passed on both endpoints. The signal did not reproduce before the changes, so these checks give no measured crash reduction.
* The pinned popover test expects four callbacks after an iframe is removed or navigates away. The popover closes in each case. Stage 787 suppresses callbacks on inactive targets, consistent with [DOM event dispatch](https://dom.spec.whatwg.org/#concept-event-listener-inner-invoke) and a Chromium control. These remain recorded as failures.

### Stages 826–846

The [matched pair](results/focused/areaedges.json.gz) compares stages 825 and 845 on 3,763 pages at Servo `875075355c`. It gained 124 page passes and 884 assertions, lost one page pass and lost no assertions. Safari passes 110 of the new pages, and Chrome or Firefox fails 62 of those. That pair ran on Ubuntu 24.04 x86_64.

* The lost page is `streams/readable-byte-streams/crashtests/cross-realm-read.html`, which timed out. It is intermittent on both sides. Ten repeats of 194 crash tests on each build at the previous Servo pin timed out on it twice without these stages and twice with them.
* The gain on `html/canvas/offscreen/text/2d.text.draw.align.start.ltr.html` is not credited to these stages. It failed once at stage 825, then passed eight repeats on both builds.
* `@scope` and the tree counting functions are enabled only in the experimental configuration.

The [macOS arm64 repeat](results/batches/containershorthand-areaedges.json.gz) used the same 3,763 URLs at stages 825 and 845. Page passes rose from 2,506 to 2,629. The 123 gains include 67 pages that Firefox and Safari both pass and 120 that at least one passes. The pair gained 883 assertions and lost no page or assertion passes. Neither build recorded a crash. The implicit descendant assertion in `css/css-cascade/scope-implicit.html` failed when scoped rules were first enabled at stage 839 and passed again after the implicit root change at stage 841.

At stage 845 the native context menu lost the image and link on mapped areas. Stage 846 restores both. The new native test right-clicks the second of two images sharing a map, then a point outside the area. It failed before the fix. All eight context menu tests passed individually afterwards. The [48-page comparison](results/focused/mapcontext.json.gz) kept every page and assertion status unchanged. These focused results do not change the full score.

## Full run through stage 819

The [scrollsettle report](results/full/scrollsettle.json.xz) covers the same 128,648 URLs as stage 638, with no missing or extra URLs. Servo passes 100,847 pages, or 78.39%. Of the 95,184 pages both stable Chrome and Safari pass, Servo passes 86,389, or 90.76%.

Against stage 638, the full run gained 1,243 page passes and lost 14, a net gain of 1,229. The Chrome and Safari intersection gained 961 and lost nine. Assertions gained 21,484 and lost 100. The runner recorded 1,616 timeouts and 10 crashes, compared with 1,875 and eight at stage 638. The 319 skips remain in the denominator.

The [48-page matched repeat](results/batches/svgsubpixels-scrollsettle.json.gz) includes every lost page or assertion and every new severe outcome. Eight original page losses repeated, one additional page loss appeared and six original losses did not repeat. At assertion level, 36 original losses repeated and 23 additional losses appeared. These selected checks leave the full score unchanged.

Stages 820–823 were tested after this cutoff. They recover stalled script navigation and an editing failure, and add rooting across keyframe and WebIDL conversions. The native animation signal observed in the full run did not reproduce before those changes, so its cause and any reduction in crashes remain unconfirmed. The five editing assertion losses on a contenteditable span between block siblings expose an existing empty-line deletion gap. An earlier command had incorrectly wrapped the span in extra blocks, changing the setup for those assertions. Fresh inline hosts fail on both sides of the correction. The five losses remain in the recorded totals.

The attachment tests previously completed their server transfers while treating the response as a document. Stage 666 stops that navigation before attachment parsing. The three cases now time out because a download consumer is still missing. Their lost passes remain in the score. Inactive-document popover callbacks, font delivery, pointer interpolation and history event ordering also account for observed changes described in the focused checks.

All six shards used the existing d7997db4 Servo pin, c154e12b61 WPT pin, macOS build, dummy media backend and experimental settings. Upstream rebase checks are recorded separately.

## Full run through stage 825

The [containershorthand report](results/full/containershorthand.json.xz) covers all 128,648 URLs on WPT `c154e12b61`. Servo passed 100,859 (78.40%). Compared with stage 819, 29 pages gained a pass and 17 lost one. Passing assertions gained 248 and lost 71. The Chrome and Safari priority group gained 14 and lost 11, reaching 86,392 of 95,184.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| Both Firefox and Safari | 94,029 | 86,236 | 12 | 12 | 7,793 |
| Either Firefox or Safari | 112,894 | 98,867 | 24 | 16 | 14,027 |

All six shards used macOS arm64, experimental features and dummy media. Stage 819 used Servo `d7997db411` and stage 825 used `875075355c`. The comparison includes the upstream revision change. It does not isolate the effect of the six added stages.

WPT recorded 1,604 timeouts, 319 skips and eight `CRASH` results. Two crash URLs recurred from stage 819, eight left that status and six entered it. The six new entries ended after about 22 or 72 seconds. The runner logs showed no panic for those cases. All eight count against the score.

The [31-page comparison](results/batches/scrollsettle-containershorthand.json.gz) repeats both builds on every URL with a lost page, a lost assertion or a new severe result. Both passed 12 pages. Three of the 17 page losses repeated, covering keepalive quotas, navigation in a cross-site frame and user timing. All three also passed on stage 825 in earlier isolated repeats. Eight of the original 71 assertion losses repeated and 23 additional losses appeared. Neither build recorded a crash in this comparison. These controls leave the six-shard totals unchanged.

## Full run through stage 846

The [mapcontext report](results/full/mapcontext.json.xz) covers all 128,648 URLs. Servo passed 100,999 (78.51%), up 140 from stage 825. Both six-shard runs used Servo `875075355c`, WPT `c154e12b61`, macOS arm64, experimental features and dummy media. The comparison ends at stage 846.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| All URLs | 128,648 | 100,999 | 148 | 8 | 27,649 |
| Both Firefox and Safari | 94,029 | 86,319 | 87 | 4 | 7,710 |
| Either Firefox or Safari | 112,894 | 99,004 | 144 | 7 | 13,890 |
| Firefox | 109,281 | 97,305 | 102 | 6 | 11,976 |
| Safari | 97,642 | 88,018 | 129 | 5 | 9,624 |
| Both Chrome and Safari | 95,184 | 86,487 | 99 | 4 | 8,697 |

Of the 87 gains on URLs that both Firefox and Safari pass, 29 came from `css/css-cascade` and 12 from `compression`. Across the full suite, 977 assertions gained a pass and 101 lost one. WPT recorded 1,605 timeouts, 2,545 errors, 319 skips and five `CRASH` results.

Two URLs retained `CRASH` and six left it. The three new entries were `nav-cancelation-1.html`, `credentialless-cross-origin-isolated.tentative.window.html` and `swap-continues-when-skipping-preview.tentative.https.html`. Their runs ended after about 22, 22 and 72 seconds respectively. The runner logs showed no panic. All five count against the score.

We repeated the 29 URLs with a lost page, a lost assertion or a new severe result. The [first pair](results/batches/containershorthand-mapcontext.json.gz) passed four pages at stage 825 and five at stage 846. The [second pair](results/batches/containershorthand-mapcontext-repeat2.json.gz) ran in reverse order and passed four and three respectively. Neither pair recorded a crash. Only `textpath-shape-001.svg` lost a page pass in the first pair and only `space-like-002.html` in the second. Both builds have passed and failed each of these tests in isolated runs. The picture-in-picture navigation test changed from `ERROR` to `TIMEOUT` in both pairs. Its first subtest timed out on both builds and the other five did not run.

Nine of the original 101 assertion losses repeated in the first pair and 13 in the second. Only the non-modal dialog assertion in `css/selectors/user-action-pseudo-top-layer.html` repeated in both. At stage 825 the preceding modal test stops at a failed focus check. At 846 it passes and clicks a button before the non-modal dialog replaces it at the same point. A separate test that clicked the first button on both builds reproduced missing hover on both. Moving one pixel away from the origin during cleanup or reusing the pointer source restored hover. All losses remain in the score.

## Full run through stage 894

The [hoverretarget report](results/full/hoverretarget.json.xz) records 101,339 passes out of 128,648 URLs (78.77%), a net gain of 340 over stage 846. On the pages that both Firefox and Safari passed, the gap fell from 7,710 to 7,515. Both six-shard runs used Servo `875075355c`, WPT `c154e12b61`, macOS arm64, experimental features and dummy media.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| All URLs | 128,648 | 101,339 | 352 | 12 | 27,309 |
| Both Firefox and Safari | 94,029 | 86,514 | 200 | 5 | 7,515 |
| Either Firefox or Safari | 112,894 | 99,300 | 306 | 10 | 13,594 |
| Firefox | 109,281 | 97,593 | 298 | 10 | 11,688 |
| Safari | 97,642 | 88,221 | 208 | 5 | 9,421 |
| Both Chrome and Safari | 95,184 | 86,684 | 202 | 5 | 8,500 |

The comparison spans 48 stages, including WebCodecs. Of the 200 gains on pages that both Firefox and Safari passed, 26 came from `css/css-break` and 24 from `css/css-writing-modes`. Across all URLs, 3,587 assertions gained a pass and 76 lost one. The full run includes 1,575 timeouts, 2,476 errors, 319 skips and ten `CRASH` results.

Two URLs retained `CRASH`, three left it and eight acquired it. The eight new results came after about 22 or 72 seconds. A WPT status alone does not establish why a process stopped. The original report keeps every result, including those that changed on repeat.

The 16 new WebCodecs errors and 16 new WebCodecs timeouts also occurred on the earlier stage 889 build. The dummy-media run lacks encoder support. None of those 32 pages passed at stage 846.

We reran all 61 URLs with a lost page, a lost assertion or a new severe status. In the [first pair](results/batches/mapcontext-hoverretarget.json.gz) stage 846 passed nine pages and stage 894 passed eleven. In the [second pair](results/batches/mapcontext-hoverretarget-repeat2.json.gz) we ran stage 894 first. Stage 846 passed ten pages and stage 894 passed eleven. Neither pair lost a page or recorded a crash. All eight new crash cases completed on both builds in both repeats. Several still failed assertions.

Ten of the 76 original assertion losses repeated in the first pair and eleven in the second. Six repeated in both. All six were names that the media query test stopped emitting after it detected a color display. Its 1,349 checks went from 1,306 to 1,330 passes in each repeat. Four additional runs of the canvas and single-byte decoding pages on stages 846, 889 and 894 found no single lost assertion that persisted across all four runs.

The pen variant of `pointerevent_pointercapture_in_frame.html` timed out on stage 894 in the full run and the second repeat. Its first two assertions failed in both 61-page repeats. They passed in three smaller repeats at stage 894 and in both comparisons against stage 889. Stage 889 timed out in both of those comparisons. The page remains unreliable. The full score uses the original outcomes throughout.

## Full run through stage 1210

The [svgimagesize report](results/full/svgimagesize.json.xz) records 104,767 passes out of 128,648 URLs (81.44%), a net gain of 3,428 over stage 894. The Chrome and Safari priority group rose from 86,684 to 88,783 of 95,184 (93.28%). Both six-shard runs used Servo `875075355c`, WPT `c154e12b61`, macOS arm64, experimental features and dummy media. The build came from the series at `30c992ff`. No shard was interrupted.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| All URLs | 128,648 | 104,767 | 3,456 | 28 | 23,881 |
| Both Firefox and Safari | 94,029 | 88,432 | 1,923 | 5 | 5,597 |
| Either Firefox or Safari | 112,894 | 102,174 | 2,887 | 13 | 10,720 |
| Firefox | 109,281 | 100,135 | 2,552 | 10 | 9,146 |
| Safari | 97,642 | 90,471 | 2,258 | 8 | 7,171 |
| Both Chrome and Safari | 95,184 | 88,783 | 2,104 | 5 | 6,401 |

The comparison spans 316 stages. The largest gains are 687 pages in `css/css-break`, 194 in `service-workers/service-worker`, 148 in `html/editing`, 137 in `css/css-multicol` and 129 in `css/css-masking`. The focused pairs also saw 3,328 of the 3,456 gains. Across all URLs, 20,060 assertions gained a pass and 72 lost one. The full run includes 1,360 timeouts, down from 1,575, 1,779 errors, down from 2,476, and 319 skips.

One URL is recorded as `CRASH`, `multiple-append-mutated-in-unload.https.html`. It also was at stage 894 and [reloads an iframe forever](notes/webdriver-hangs-reported-as-crashes.md). The other nine left that status and none entered it.

### Lost pages

We ran the 43 pages that lost a pass or an assertion six times on each build, with a new browser for every page. Of the 28 lost pages, 25 failed all six rounds at stage 1210 and passed all six at stage 894. An asterisk marks pages that Chrome and Safari both pass.

| Stages | Lost pages | Cause |
|---|---|---|
| `timingbodysizes` | `prefetch-blocked-by-default`, `prefetch-blocked-by-default-multiple-policies`, `prefetch-ignores-prefetch-src`, `prefetch-transfer-size-iframe` | Servo reported every body size as 0. The first three treat a size of 0 as a blocked prefetch, and Servo does not block them. [The last one](notes/service-worker-streams-and-preload.md) loads a 404 page. |
| `svgimagedraw` | Four `density-corrected-image-svg` pages | [Nothing was drawn on either side](notes/svg-load-and-animation-timeouts.md). |
| `highlightpaint` | `custom-highlight-font-metrics-003`, `custom-highlight-painting-below-grammar`, `custom-highlight-painting-user-select-none` | [Other missing features](notes/custom-highlights.md) |
| `rtcenable` | `GUM-empty-option-param`\*, `GUM-unknownkey-option-param`\*, `MediaDevices-SecureContext` | [They passed because `navigator.mediaDevices` was missing](notes/webrtc-data-channels.md). |
| `clippolygon` | `corner-shape-bevel-overflow`, `corner-shape-fill` | [Probably false passes](notes/pending-together.md). The references now draw their `polygon()` clip. |
| `maskgeometry` to `screenshotimages` | `drawImage-from-bitmap-orientation-none`, `drawImage-from-element-orientation-none` | Lost in that pair. Probably from `orientationnone`. |
| `gridlastbase`, `gridbaseside` | `grid-baseline-003`\*, `column-fill-reverse-justify-items-003` | The grid matches Chromium. The reference is a flex container with the old fault. |
| `flexmincontent` | `row-008` | [Known cost](notes/single-line-flex-min-content.md) |
| `fieldsizing` | `field-sizing-placeholder-stretch`\* | [Upstream's version of the patch expects the same loss](notes/patches-adapted-from-open-servo-pull-requests.md). |
| `bodyoffsetflush` | `marker-text-transform-dynamic` | An older bug that now shows, see below. |
| Not isolated | `canvas-filter-object-turbulence`, `edit-context-canvas-caret` | [Probably false passes](notes/pending-together.md). Both use APIs that Servo lacks. |

`marker-text-transform-dynamic.html` changes `text-transform` on markers after reading `document.body.offsetLeft`. Until `bodyoffsetflush` that read did not cause a layout, so the test never made a dynamic change. The markers stay in lower case at stage 1210. With `getBoundingClientRect()` in its place, stage 894 renders the same wrong result.

The other three are not real losses. `align-content-multicol.html` and `location-ancestor-origins.sub.html` passed every round on both builds. `for-await-resolution-and-error.test262.html`\* is unstable on both. In 18 rounds it passed 12 times at stage 894 and 11 at stage 1210.

### Paired repeats, timeouts and errors

We also reran all 279 URLs with a lost page, a lost assertion or a new severe status. The [first pair](results/batches/hoverretarget-svgimagesize.json.gz) lost 25 of the 28 pages again and the [second pair](results/batches/hoverretarget-svgimagesize-repeat2.json.gz), which ran stage 1210 first, lost 26. Neither lost another page or recorded a crash. Of the 72 lost assertions, 54 and 53 repeated.

The full run has 74 new timeouts. Only `location-ancestor-origins.sub.html` passed before, and it passed in both pairs. The other 73 timed out again in both. The focused pairs link 48 of the 74 to later stages, among them 18 to `rtcenable`, 10 to `serviceworkers`, seven to `largestpaint` and four to `visualviewport`. These features now exist, so pages that used to fail at once wait for something that is still missing.

All 164 new errors repeated in both pairs, and none of those pages passed before. The pairs link 96 to `rtcenable` and 37 to `largestpaint`. In 36 pages of soft navigation tests a callback reads `droppedEntriesCount` from an argument that Servo does not pass. Another 19 are WebCodecs pages, which the dummy media backend cannot encode. The full score uses the original outcomes throughout.

## Full run through stage 1561

The [quirksbodyscroll report](results/full/quirksbodyscroll.json.xz) records 107,312 passes out of 128,648 URLs (83.42%), a net gain of 2,545 over stage 1210. The Chrome and Safari priority group rose from 88,783 to 90,670 of 95,184 (95.26%). Both six-shard runs used Servo `875075355c`, WPT `c154e12b61`, macOS arm64, experimental features and dummy media. The run had a pause of five minutes between the first two shards. No shard was interrupted.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| All URLs | 128,648 | 107,312 | 2,578 | 33 | 21,336 |
| Both Firefox and Safari | 94,029 | 90,200 | 1,778 | 10 | 3,829 |
| Either Firefox or Safari | 112,894 | 104,594 | 2,441 | 21 | 8,300 |
| Firefox | 109,281 | 102,386 | 2,266 | 15 | 6,895 |
| Safari | 97,642 | 92,408 | 1,953 | 16 | 5,234 |
| Both Chrome and Safari | 95,184 | 90,670 | 1,903 | 16 | 4,514 |

The comparison spans 351 stages. The largest gains are 203 pages in `css/CSS2`, 175 in `css/css-anchor-position`, 160 in `html/semantics`, 126 in `css/css-scroll-snap` and 109 in `html/browsers`. Across all URLs, 10,914 assertions gained a pass and 73 lost one. The full run includes 1,226 timeouts, down from 1,360, 1,555 errors, down from 1,779, and 319 skips.

Two URLs are recorded as `CRASH`. `multiple-append-mutated-in-unload.https.html` also was at stage 1210. `adoption-agency-pagehide-reentrant-write.html` is new. In neither does the browser crash. [The driver waits for a page that never finishes loading](notes/removed-frame-unload.md).

### Lost pages

We ran the 33 lost pages six times at stages 1210, 1504, 1522 and 1561, with six workers. 27 of them passed every round at stage 1210 and failed every round at the other three. So the last 57 stages lost none of them. An asterisk marks pages that Chrome and Safari both pass.

| Stages | Lost pages | Cause |
|---|---|---|
| `linestartspace` | `block-in-inline-nested-001`\*, `block-in-inline-remove-005`\* and its two references\*, `remove-from-split-inline-5-ref`\*, `split-inner-inline-1`\* | An older bug that now shows, see below. |
| `navigationcorp` | Five variants of `anonymous-iframe/embedding.tentative`, two of them\* | [They expect `<iframe credentialless>`](notes/pending-assertion-losses.md), which Servo ignores. |
| `floatnegativemargin`, `firstline` | `floats-wrap-bfc-with-margin-006` and `-007`, `text-decoration-color-selection-pseudo-01` | [Known losses](notes/css2-focus.md) |
| `firstline` | `first-line-first-letter-pseudo-elements-003` | The line around inline MathML gets the `::first-line` style of its block, which [MathML Core](https://w3c.github.io/mathml-core/#css-styling) rules out. The pending entry [`mathfirstline`](pending/mathfirstline/note.md) fixes it. |
| `capturedeviceids` | `MediaDevices-enumerateDevices-not-allowed-camera` and `-mic` | [They passed because the list was always empty](notes/media-capture.md). |
| `linkheadermodulepreload`, `linkheaderprefetch` | `link_header_modulepreload_deny`, `link_header_prefetch_as_document_deny`\* | [Servo never made the request before](notes/headers-modules-and-canvases.md). |
| `frameunload` and `blankpagehide` together | `adoption-agency-pagehide-reentrant-write`\* | See above. `parserunload`, pending, [fixes it](notes/removed-frame-unload.md#writing-to-a-page-that-is-still-being-parsed). |
| `emptyselect` | `contain-layout-select-001` | It hides the arrow with `appearance`, which Servo doesn't support. |
| `locationhandling` | `scripted_click_location_assign_during_load` | It expects a scripted click to add a history entry, which the specification doesn't do. |
| `forceloadattop` | `scrollIntoView-stuck` | Lost in that pair. The cause was not looked at. |
| `fullscreenpolicy` | `document-fullscreen-enabled-removing-allowfullscreen` | It expects a frame with the old rules, see stage 1474. |
| Probably `inlineblockarea` | `perform_actions/pointer_origin` | It points at an inline link around a block. That stage changed the area of such a link. |
| Not isolated | `multicol-span-all-016`\*, `colr-glyph-composition` | |

Stage 1210 drew text a fraction of a pixel off after a collapsed space. `linestartspace` fixed that at the start of a line, which changed the reference pages. The tests have a block inside an inline box and render the same as before, because the space before the block still kerned with the text after it. The pending entry [`blocklineshaping`](pending/blocklineshaping/note.md) fixes that.

The other six pages are not repeatable losses. `zh-Big5-late` passed all 24 runs. The other five, `mousemove-between`, `text-transform-upperlower-103`, `redirect-keepalive.https.any`, `the-history-interface/001` and `image-animation-paused-exact-frame`, passed and failed on builds of the same stage.

### Paired repeats, timeouts and errors

We also reran all 107 URLs with a lost page, a lost assertion or a new severe status. The [first pair](results/batches/svgimagesize-quirksbodyscroll.json.gz) lost 28 of the 33 pages again. The [second pair](results/batches/svgimagesize-quirksbodyscroll-repeat2.json.gz), which ran stage 1561 first, lost 29, and also lost `same-document-traversal-cross-document-traversal.html`. Of the 73 lost assertions, 35 and 36 repeated.

The full run has 56 new timeouts. Only `redirect-keepalive.https.any.html` passed before, and it is unstable. 53 and 52 of the 56 repeated, as did eight of the nine new errors. None of the pages with new errors passed before.

## Full run through stage 1605

The [timerclear report](results/full/timerclear.json.xz) records 107,389 passes out of 128,648 URLs (83.48%), a net gain of 77 over stage 1561. The Chrome and Safari priority group rose from 90,670 to 90,712 of 95,184 (95.30%). The setup is that of the stage 1561 run. No shard was interrupted.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| All URLs | 128,648 | 107,389 | 83 | 6 | 21,259 |
| Both Firefox and Safari | 94,029 | 90,237 | 40 | 3 | 3,792 |
| Either Firefox or Safari | 112,894 | 104,640 | 51 | 5 | 8,254 |
| Firefox | 109,281 | 102,427 | 46 | 5 | 6,854 |
| Safari | 97,642 | 92,450 | 45 | 3 | 5,192 |
| Both Chrome and Safari | 95,184 | 90,712 | 45 | 3 | 4,472 |

The comparison spans 44 stages, 43 of them landed after this run measured them together. Across all URLs, 557 assertions gained a pass and 30 lost one. Timeouts went from 1,226 to 1,203. No URL has a new crash.

We ran the 19 pages with a lost page, a lost assertion or a new severe status six times on stages 1562 and 1605. Two of the losses are real:

* `position-sticky-input-box-gets-focused-after-scroll.html` [passed only because its sticky box never moved](notes/sticky-positioning.md). Firefox and Safari fail it too.
* `getBoundingClientRect-shy.html` loses the assertion that a range from 1 to 7 includes the hyphen, and gains five others. Before `rangetextrects`, a range returned the boxes of the elements after it.

The other five lost pages passed again on both stages, except `send-redirect.htm`, which is unstable on both.

## Full run through stage 1756

The [topanchormode report](results/full/topanchormode.json.xz) records 108,120 passes out of 128,648 URLs (84.04%), a net gain of 731 over stage 1605. The Chrome and Safari priority group rose from 90,712 to 91,275 of 95,184 (95.89%). It is the first saved full run on Servo `158dd1a988`. The run at stage 1605 used `875075355c`, so the difference includes two days of upstream changes. The rest of the setup is the same. No shard was interrupted.

The build came from the series at `9721a975`. Its Servo tree, `4cb42e5936`, differs from the pinned one by one line wrap in `element.rs`, and its `usvg` tree by one argument in a test. The report names the pinned trees.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| All URLs | 128,648 | 108,120 | 753 | 22 | 20,528 |
| Both Firefox and Safari | 94,029 | 90,745 | 519 | 11 | 3,284 |
| Either Firefox or Safari | 112,894 | 105,282 | 663 | 21 | 7,612 |
| Firefox | 109,281 | 102,995 | 582 | 14 | 6,286 |
| Safari | 97,642 | 93,032 | 600 | 18 | 4,610 |
| Both Chrome and Safari | 95,184 | 91,275 | 574 | 11 | 3,909 |

The comparison spans 151 stages. The largest gain is 386 pages in `css/css-view-transitions`. Next are 52 in `css/css-box`, 40 in `service-workers/service-worker` and 37 in `connection-allowlist/tentative`. Across all URLs, 3,805 assertions gained a pass and 58 lost one. Timeouts went from 1,203 to 1,075. No URL has a new crash.

We ran the 39 pages with a lost page, a lost assertion or a new severe status six times on stages 1605 and 1756. 12 of the 22 lost pages passed every round at stage 1605 and failed every round at stage 1756. An asterisk marks pages that Chrome and Safari both pass.

| Lost pages | Cause |
|---|---|
| `clip-path-shape-circle-001.svg`\*, `-002.svg`\* and `-005.svg`\*, `preconnect-in-early-hints.h2`\* | [The move to the new Servo](notes/rebase-158dd1a988.md) |
| `websockets/unload-a-document/002.html` in three variants and `004.html?default`; `traverse-after-crossorigin-redirect`, `traverse-keeps-own-activation` and `traverse-to-entry-initiated-by-crossorigin` with `?store` | They want the old document back from the history. [`reloadedframes` loads it again](notes/history-timeouts.md#pages-that-need-the-old-document). That note names three of them, and the others fail in the same way. |
| `frame-ancestors-from-serviceworker-cross-site.https.sub` | [Partitioned service workers](notes/storage-partitioning.md) |

The other ten are not repeatable losses. `bidi-box-model-005`, `position-absolute-in-inline-002` and `paste.https.html?white-space=pre` passed all twelve runs. The rest pass and fail on builds of stage 1605 or 1756.

Ten of the 14 new timeouts and errors repeated in every round. Of those pages, only `frame-ancestors-from-serviceworker-cross-site` passed before. `table-attribute.html` loses 24 assertions every time, also from the move to the new Servo.

## Full run through stage 2008

The [hyphensproperty report](results/full/hyphensproperty.json.xz) records 109,128 passes out of 128,648 URLs (84.83%), a net gain of 1,008 over stage 1756. The Chrome and Safari priority group rose from 91,275 to 91,962 of 95,184 (96.61%). Both runs used Servo `158dd1a988`, WPT `c154e12b61`, macOS arm64, experimental features, dummy media and the `rtc` build. No shard was interrupted.

| Reference passes | Selected | Servo passes | Gained | Lost | Remaining |
|---|---:|---:|---:|---:|---:|
| All URLs | 128,648 | 109,128 | 1,036 | 28 | 19,520 |
| Both Firefox and Safari | 94,029 | 91,386 | 649 | 8 | 2,643 |
| Either Firefox or Safari | 112,894 | 106,245 | 981 | 18 | 6,649 |
| Firefox | 109,281 | 103,871 | 894 | 18 | 5,410 |
| Safari | 97,642 | 93,760 | 736 | 8 | 3,882 |
| Both Chrome and Safari | 95,184 | 91,962 | 695 | 8 | 3,222 |

The comparison spans 252 stages. The largest gains are 102 pages in `html/cross-origin-opener-policy`, 80 in `html-ruby-extensions`, 62 in `css/css-sizing` and 48 in `css/css-ruby`. Across all URLs, 3,235 assertions gained a pass and 46 lost one. Timeouts went from 1,075 to 1,027. No URL has a new crash.

We ran the 42 pages with a lost page, a lost assertion or a new severe status six times on stages 1756 and 2008. 24 of the 28 lost pages passed every round at stage 1756 and failed every round at stage 2008. An asterisk marks pages that Chrome and Safari both pass.

| Lost pages | Cause |
|---|---|
| Twelve in `html/canvas/*/layers/` | They passed by accident. Servo has no `beginLayer()`, and could not draw the SVG image in the reference either. `svgcanvas` draws it. |
| `ruby-intrinsic-isize-002`\*, `ruby-justification-001`\*, `pseudo-first-line`, `line-clamp-026` | [Ruby layout](notes/ruby.md) |
| `__secure.header.https`, `cross-origin-cookie-set`, `stateful-client-bounce.sub.https`, `stateless-client-bounce.sub.https` | [Third-party cookies are withheld](notes/third-party-cookies.md). |
| `position-sticky-table-thead-top`\* | `positionedoffsetparent` |
| `href-use-element`\*, `xml-lang-attribute.svg`\* | [They passed because nothing was drawn](notes/oldest-platform.md). `svgusexlink`, a later stage, fixes the first. |
| `grouping-pre-reftest-001`\* | Servo looks for a font with a glyph for the invisible U+202E, which makes the line taller. `bidicontrolfont`, a later stage, is meant to fix it, but has not been tried on macOS. |

The other four are not repeatable losses. `align-content-multicol` passed all twelve runs. `embedded-svg-document-fragment-does-not-scroll-parent.tentative`, `for-await-resolution-and-error.test262` and `mousemove-between` pass and fail on both stages.

Two of the three new timeouts repeated, `sourceElement-shadow-tree` and `a.target-dynamic-update`. Neither page passed before. A click on a `<use>` is now accepted, but doesn't navigate. The third, `permissions-policy-opaque-origin-history.https`, timed out in every round at stage 1756 too.

## Stage 2008 on real media

The runs before this one used dummy media, which plays nothing, and `rtc`, which connects peers but sends no audio or video. Most media and WebRTC pages could not pass on them. Two more full runs of stage 2008 change only that, on the same Mac and with the same patches. The [first](results/full/hyphensproperty-libwebrtc.json.xz) uses libwebrtc, and the [second](results/full/hyphensproperty-gstreamer.json.xz) GStreamer 1.22.3 as well. Later full runs use both.

These counts leave out tentative tests, as the dashboard does:

| Pages | URLs | `rtc`, dummy media | libwebrtc, dummy media | libwebrtc, GStreamer |
|---|---:|---:|---:|---:|
| All | 123,550 | 107,554 | 107,683 | 107,906 |
| Those that Chrome and Safari both pass | 94,145 | 91,093 | 91,198 | 91,318 |
| `webrtc*` | 330 | 70 | 179 | 179 |
| `webrtc*` that Chrome and Safari both pass | 194 | 51 | 137 | 137 |
| Media elements that both pass | 258 | 177 | 177 | 254 |
| `webcodecs` that both pass | 123 | 49 | 49 | 79 |
| `mediacapture*` that both pass | 107 | 79 | 101 | 99 |

* **libwebrtc:** 133 pages gained and 4 lost.
* **GStreamer:** 243 gained and 20 lost. Eleven of the lost pages are in `mediacapture-streams`, where the fake camera and microphone of a GStreamer build ignored the settings that a page asks for. Timeouts went from 843 to 536. One page newly crashed, `seeking/seek-to-negative-time.htm`.
* **Repeats:** three more runs of each build show 13 real losses: the 11 capture pages, and `video-default-object-width-constrained-by-max-height.html` and `video-default-object-height-constrained-by-max-width.html`, which give a PNG to a `<video>`. The other losses and the crash didn’t repeat. None of the four pages lost with libwebrtc did either.
* **Fake devices:** the package of a macOS build leaves out the GStreamer plugins `videotestsrc` and `audiotestsrc`, which make the fake camera and microphone. `GST_PLUGIN_PATH` supplied them for this run. The entry `capturetestsources` packages them. With it, ten capture pages gave the same results without the variable, and none crashed.

## Pending patches together

A [macOS run of 184 patches](notes/pending-together-stage-1299.md) compared stage 1299 with the same stage plus every patch then pending. It passed 106,509 of 128,648 URLs, up from 105,588, and 90,103 of the 95,184 that Chrome and Safari both pass, up from 89,422. Two repeats reproduced 932 gains and 11 losses, five of the losses in that group. The dashboard applies the repeated changes to its estimate with pending patches.

The [run before it](notes/pending-together-stage-1210.md) did the same for 63 patches at stage 1210. It passed 105,053 URLs, up from 104,767.

An earlier [Linux run of 115 patches](notes/pending-together.md) did the same for the series through `serviceworkers`. It passed 103,411 URLs, up from 102,894. Its totals are not comparable with the macOS runs.
