# Which shared utilities would move Blitz’s WPT results?

**Follow-up.** [Patches 0021–0023 and the complete filtered replay](replay/README.md) supersede the detached stylesheet and first-letter trials below. All four first-letter regressions now match their reference PNGs exactly. The original samples and their losses remain here for comparison.

The comparison covers **53,218 URLs** that at least two of Chrome, Firefox, Servo and Ladybird pass in full. This page covers 31,747 CSS and SVG URLs. [The other 21,471 URLs](outside.md) include the largest untested opportunity, Canvas 2D, and a seventh experiment on `document.currentScript`.

**Start with the inline text range for `::first-letter` if the goal is more passing URLs.** A local trial gained 380 and lost four. Of those gains, 338 pass in all four comparison engines. **For a smaller CSSOM change, give a stylesheet its own lifetime.** Keeping its rule list alive after detachment gained 23 URLs and 1,022 named assertions with no observed losses. Both trials expose work still needed before adoption.

[Every changed URL](changes.csv) · [Every lost pass](losses.csv) · [First-letter image comparisons](letter-images.csv) · [Filtered URL index](urls.csv.gz) · [Browser builds and checksums](runs.json)

## What counts

I matched the [pinned Blitz](../../pins.json) CSS and SVG inventory against [four wpt.fyi runs at the identical WPT revision](https://wpt.fyi/api/runs?sha=c154e12b61df783fb65da501f1b414c4a35db3bb&product=chrome&product=firefox&product=servo&product=ladybird). Each report contained all 38,113 local URLs. The Linux runs used Chrome Beta 160.0.8195.19, Firefox Beta 163.0b3, Servo 0.9.0-4f6d8c08f and Ladybird 1.0-37be42b5a8c. Blitz used Vello CPU on macOS. A single run per product gives evidence for those builds only.

* **Two or more distinct products must pass the whole URL.** Count a standalone `PASS`, or a harness `OK` with at least one subtest and every subtest passing. Keep query strings. An empty harness, partial pass, skip or error earns no vote. Apply the same filter to passing controls.
* **Named assertions need two votes of their own.** Match the name and its occurrence within the URL across products that passed it in full. A missing name can mean an early harness exit or a different name. Only existing failing names count as failures.
* **31,747 URLs qualify.** After [0015](../candidates/README.md), 19,777 pass, 11,647 fail, 270 skip and 53 time out. To find new work, take the **11,642 that fail after both 0002 and 0015**. This leaves the five known candidate regressions for separate review. Exactly two browsers pass 3,522 of these gaps, three pass 5,161 and all four pass 2,959.
* Among those gaps, Blitz reports 58,329 matching failed assertions and omits 13,858 names. In 525 harness tests Blitz reports zero subtests, accounting for 11,609 absent names. Whole-URL counts also catch visual failures that never produce a named assertion.

## Measured changes

Each CSS and SVG experiment started from the same tree after 0015 and ran the same qualifying URLs before and after, including previously passing controls. The final row isolates a correction to the container-query experiment. Each row covers its own sample. Adding the rows would imply a combined run that has yet to happen.

| Experiment | URLs tested | Passing before → after | URLs gained / lost | Named FAIL → PASS / PASS → FAIL |
|---|---:|---:|---:|---:|
| First-letter text range | 828 | 251 → 627 | **380 / 4** | 37 / 0 |
| Retain detached stylesheet rules | 1,666 | 937 → 960 | **23 / 0** | 1,022 / 0 |
| SVG properties | 2,946 | 1,329 → 1,354 | **25 / 0** | 234 / 0 |
| Text box trimming | 1,666 | 937 → 945 | **8 / 0** | 160 / 0 |
| `:has()` | 2,435 | 1,384 → 1,414 | **31 / 1** | 774 / 93 |
| Container queries | 1,666 | 937 → 953 | **18 / 2** | 0 / 0 |
| ↳ Correct the containing block | 1,666 | 953 → 955 | **2 / 0** | 0 / 0 |

The container-query preference also exposed **892 previously absent assertions**. Of these, 296 passed and 596 failed. The [CSV](changes.csv) keeps newly reported results separate. All other named transitions in the table compare assertions that ran both times.

### 1. Find a text range across inline nodes

The [diagnostic patch](first-letter.patch) adapts @bahadirdogru’s [Blitz #1740](https://github.com/DioxusLabs/blitz/pull/1740) to the pinned [inline builder](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/layout/inline/build.rs#L238). It looks up Stylo’s named pseudo, splits the input and applies a nested style span. All **339** qualifying CSS2 first-letter punctuation URLs changed from fail to pass. Chrome, Servo and Ladybird pass all 339. Firefox passes 303.

Of 379 visual gains, **378 matched the unchanged pre-patch reference PNG byte for byte**. The [floated letter](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-002.html) passed the [runner’s tolerance](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/wpt/runner/src/test_runners/ref_test.rs#L170-L202) with a different image. Treat floated drop caps as open work. The other URL gained was [a grid item](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-grid/grid-model/grid-item-accepts-first-letter-001.html). Another [punctuation and space test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-punctuation-and-space.html) recovered 35 of 43 assertions and still fails.

All four losses need to stay visible.

* [Static](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-background-image.html) and [dynamic](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-background-image-dynamic.html) backgrounds changed on **both** sides. The reference now paints the pseudo’s solid color. The equivalent image is missing on the test side. Route pseudo styles through image loading and invalidation.
* [A preserved newline](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-with-preceding-new-line.html) changed only the test. The scanner skips whitespace into the second line. It must stop at the preserved break.
* [Font synthesis](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/font-synthesis-style-first-letter.html) changed only the test. Check that `font-synthesis-style: none` reaches the italic span during font selection.

**Next patch.** Give the builder a range in original text coordinates. Preserve grapheme boundaries, leading and trailing punctuation rules, whitespace and offsets across nodes. [Servo’s range scanner](https://github.com/servo/servo/blob/4f6d8c08f/components/layout/flow/inline/construct.rs#L578-L635), [Chrome’s two punctuation predicates](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/dom/first_letter_pseudo_element.cc#L49-L108) and [Firefox’s text-frame range](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/layout/generic/nsTextFrame.cpp#L9779-L9848) offer concrete starting points. The trial uses a coarse non-alphanumeric test and pushes parts of one node separately. [Parley’s offset map](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/parley_web/src/collapse.rs#L136-L151) starts a node on every push. Verify selection, caret placement and edits across the split before promoting it. Retire the adaptation when upstream handles the same cases.

### 2. Separate stylesheet lifetime from attachment

[WPT’s selector helper](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/support/parsing-testcommon.js#L61-L117) takes `style.sheet`, removes the element and then calls `sheet.insertRule()`. Blitz [keys its wrapper by owner](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/runtime/bootstrap/stylesheets.js#L522-L539), [drops the backing sheet on removal](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/mutator.rs#L1454-L1476) and [fails the next lookup](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/cssom.rs#L446-L456). An invalid selector can therefore produce a missing-sheet error before the parser can reject it.

Omitting just `self.doc.nodes_to_stylesheet.remove(&node_id)` in `unload_stylesheet` proved the dependency. [One invalid-selector file](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-view-transitions/parsing/pseudo-elements-invalid.html) accounts for 675 gains and [keyframe names](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-animations/parsing/keyframes-name-valid.html) for 39. Ten other URLs improved without passing. Keeping entries forever risks stale owners, incorrect `document.styleSheets` enumeration and leaks.

**Next patch.** Keep a stable sheet handle with its own rule storage, clear the owner and remove it from the cascade on detach. A retained sheet stays mutable without restyling its former document. Test removal, reinsertion, live rule lists, invalid syntax and collection. Then reuse the backing object for constructed sheets and `replaceSync()`. See [CSSOM removal](https://drafts.csswg.org/cssom/#remove-a-css-style-sheet), [Servo’s nullable owner and shared sheet](https://github.com/servo/servo/blob/4f6d8c08f/components/script/dom/css/cssstylesheet.rs#L49-L60), [Chrome’s owner cleanup](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/css/css_style_sheet.cc#L434-L469) and [Firefox’s sheet ownership](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/layout/style/StyleSheet.cpp#L1456-L1477).

### 3. Check what Stylo already knows

I added one `style_config::set_pref!("layout.css.<name>.enabled", true)` at a time alongside [the existing preferences](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/stylo/prefs.rs#L28). These runs measure the difference between the available parser and the rest of Blitz.

* **`svg-properties`** unlocked CSS values, including paint order, marker properties, filter colors and inheritance. Seven other URLs improved but still failed. [Blitz’s presentation-attribute list](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/stylo/svg_attrs.rs#L96-L112) already anticipates this preference. Check that style changes reach SVG painting, especially when a stylesheet overrides a presentation attribute.
* **`text-box`** only gained files in the parsing directory. It leaves 144 of 152 matching failures. First and last line metrics need to affect [height and baselines](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/layout/inline/layout.rs#L1041-L1060) together. Compare [Chrome’s inline layout](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/layout/inline/inline_layout_algorithm.cc#L667-L700). Keep empty lines, a terminal break and vertical writing in the test selection.
* **`container-queries`** uncovered a second bug. The two lost passes cover [absolute](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-conditional/container-queries/no-layout-containment-abspos.html) and [fixed](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-conditional/container-queries/no-layout-containment-fixedpos.html) descendants. Removing the `container_type` size check alone from [the containing-block predicate](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/stylo_taffy/src/convert.rs#L323-L356) restored both, with every other result unchanged. That leaves **18 gains and zero losses** relative to 0015. [The size callback](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/stylo/dom.rs#L711-L719) still returns unknown dimensions. Store measured content-box sizes, track dependent descendants and restyle from outer containers inward. See [Ladybird’s pending boxes](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Rust/src/css/style/size_container_invalidation.rs#L14-L43), [Chrome’s evaluator](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/css/container_query_evaluator.cc#L359-L375) and [Firefox’s update ordering](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/layout/base/nsPresContext.cpp#L1051-L1110). Keep style queries and scroll-state queries separate.
* **`has-selector`** needs mutation invalidation first. [Sibling propagation](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/selectors/invalidation/has-sibling-propagation.html) lost a pass shared by all four browsers. Removing children should make a following sibling visible again. Eight other URLs lost 93 assertions, including 52 in complex `:not()` and 20 in complex `:is()`. The remainder cover sibling relationships, adjacency, `:empty` and complexity. [Blitz already stores search directions](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/stylo/dom.rs#L730-L745). Recheck [#1826](https://github.com/DioxusLabs/blitz/pull/1826) before adding invalidation on insertion, removal, attributes or text. Compare [Chrome’s mutation handling](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/css/style_engine.cc#L1650-L1805) and [Firefox’s Stylo integration](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/layout/style/ServoStyleSet.cpp#L1491-L1534). Require all 93 losses to recover even if the URL total goes up.

## Larger opportunities to investigate

The table counts qualifying failures that mention each feature or share a helper. Browser columns count **whole-URL passes** within each row. One URL can use several helpers. The counts measure reach, and only a before-and-after run can establish gains.

| Helper or dependency | URLs | Chrome | Firefox | Servo | Ladybird | Shared assertions failed / missing |
|---|---:|---:|---:|---:|---:|---:|
| Column fragmentation | 815 | 814 | 745 | 60 | 311 | 642 / 0 |
| View transition lifecycle | 307 | 307 | 302 | 0 | 62 | 99 / 0 |
| Web Animations interpolation | 211 | 207 | 168 | 0 | 205 | 18,999 / 36 |
| Typed OM property maps | 189 | 173 | 163 | 0 | 182 | 0 / 7,759 |
| Shadow roots | 188 | 184 | 179 | 139 | 169 | 114 / 296 |
| SVG animation test helper | 173 | 168 | 167 | 0 | 49 | 163 / 11 |
| SVG animated values | 148 | 148 | 148 | 0 | 38 | 220 / 28 |
| Size container query helper | 114 | 113 | 107 | 12 | 110 | 0 / 994 |
| Frame document or window | 85 | 80 | 77 | 32 | 65 | 414 / 2,833 |
| Shape-outside value suite | 52 | 52 | 52 | 0 | 42 | 4,363 / 0 |
| Constructed stylesheets | 42 | 39 | 41 | 17 | 38 | 245 / 47 |

### When the goal is more URLs

**Fragmentation.** [Blitz currently cuts a single strip between children](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/layout/multicol.rs#L1-L10). Among 815 CSS Break and Multicol gaps with column declarations, 774 are visual and 278 pass in at least three engines. These include different problems. For example, 101 sources mention `column-span` and 96 mention column rules. Start with a resumable block and line layout cursor carrying the next child, line offset, consumed block size and deferred floats. Test forced and avoided breaks before balancing or spanning content. Compare [Ladybird’s fragmentation state](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Rust/src/layout/fragmentation.rs#L168-L213), [Chrome’s block break token](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/layout/block_break_token.h#L104-L230) and [Firefox’s column reflow](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/layout/generic/nsColumnSetFrame.cpp#L756-L774).

**SVG sampling.** The [WPT animation helper](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/resources/SVGAnimationTestCase-testharness.js#L37-L85) pauses the timeline, seeks, then reads immediately. The 173 helper users overlap with 104 of the 148 files reading `.animVal`, leaving **217 distinct URLs**. First implement seek and synchronous sampling for a numeric length. Keep a stable base value and expose the sampled value separately, then cover transforms, colors and repeated intervals. See [Firefox’s SVG time controls](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/dom/svg/SVGSVGElement.cpp#L176-L237) and [Ladybird’s animation sampler](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Rust/src/svg/animation.rs#L215-L292).

**Shadow DOM and view transitions.** All four browsers pass 128 of the 188 files calling `attachShadow()`. Check [Blitz #892](https://github.com/DioxusLabs/blitz/pull/892) and separate the DOM tree from slot assignment and the flattened layout tree. Of 307 files mentioning `startViewTransition()`, 247 are visual. They need old and new rendering snapshots, update ordering and pseudo-element painting. A promise-only API would leave the visual work outstanding.

### When the goal is more working assertions

**Typed OM.** A targeted rerun of all 189 property files showed the same first error, `CSSKeywordValue is not defined`. [The shared setup](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-typed-om/the-stylepropertymap/properties/resources/testsuite.js#L44-L335) constructs keyword, variable, unparsed, numeric, math and transform examples before registering tests. Adding only the first constructor would move the exception. Implement that constructor set together, then connect [Blitz’s style access](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/dom/style.rs#L151) to property-aware conversion for `attributeStyleMap.set/get/getAll` and `computedStyleMap().get`. Use [width](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-typed-om/the-stylepropertymap/properties/width.html) as a 95-assertion check for registration, validation and computed units. Compare [Typed OM](https://drafts.css-houdini.org/css-typed-om-1/), [Ladybird’s conversions](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Rust/src/css/typed_om.rs#L127) and [map bindings](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Bindings/Rust/src/css/style_property_map.rs#L65), and [Chrome’s value factory](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/css/cssom/style_value_factory.cc#L336-L451).

**Web Animations.** Of 18,999 shared failures in 211 files, 9,737 contain the explicit support check. [The WPT helper](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/support/interpolation-testcommon.js#L177-L232) calls `animate()`, pauses and sets `currentTime`. Build on the [CSS animation timing work in 0019](../../patches/0019-css-animations.patch) where applicable. A script-created effect still needs to accept keyframes, resolve underlying values, apply easing, sample into computed style synchronously and handle cancellation. Compare [Chrome’s animation timing](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/animation/animation.cc#L576) and check [#1115](https://github.com/DioxusLabs/blitz/pull/1115) and [#1122](https://github.com/DioxusLabs/blitz/pull/1122) before duplicating work. The other failures include interpolation and endpoint behavior.

**Frames.** Four files account for 2,753 of 2,833 missing names in files reading frame windows or documents. [Media queries](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/mediaqueries/test_media_queries.html) contribute 1,349, attribute case [semantics](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/selectors/attribute-selectors/attribute-case/semantics.html) and [syntax](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/selectors/attribute-selectors/attribute-case/syntax.html) contribute 986, and [XML initial values](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-cascade/all-prop-initial-xml.html) contribute 418. Each same-origin frame needs its own document, mode, global, viewport and load lifecycle. The XML case also stops on a missing `Blob`. Compare [Servo’s frame accessors](https://github.com/servo/servo/blob/4f6d8c08f/components/script/dom/html/embedded_content/htmliframeelement.rs#L1062-L1085).

**Shapes.** [The pinned Stylo property definition](https://github.com/servo/stylo/blob/f8f9c17694db43ca9fa87c167ff2b0e482ddc846/style/properties/longhands.toml#L1939-L1961) limits `shape-outside` to Gecko. Start with Servo-side parsing and serialization against the 52 value files. The separate 242-URL source search for `shape-outside:` includes layout. Feed each line’s intersection with the float shape into [Blitz’s line slot](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/layout/inline/layout.rs#L126-L156). Compare [Chrome’s shape bounds](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/layout/shapes/shape_outside_info.cc#L196-L233) and [Firefox’s float manager](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/layout/generic/nsFloatManager.cpp#L156-L224).

### Two counts that can distort priorities

* The [anchor-size](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-anchor-position/anchor-size-parse-valid.html) and [anchor](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-anchor-position/anchor-parse-valid.html) parser files account for **6,664 failed assertions in two URLs**. [Blitz’s layout conversion](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/stylo_taffy/src/convert.rs#L126-L130) still marks those values unreachable. Check [#1997](https://github.com/DioxusLabs/blitz/pull/1997) and [#1998](https://github.com/DioxusLabs/blitz/pull/1998) before exposing the grammar.
* [One SVG pointer-events URL](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/svg/interact/scripted/pointer-events-fill-stroke-hittest.html) accounts for **4,608 failures** in 8,910 shared assertions. In [Blitz hit testing](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/node/node.rs#L1510-L1540), map the point to local SVG coordinates and evaluate fill, stroke, paint and visibility separately. Compare [Chrome’s shape hit test](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/layout/svg/layout_svg_shape.cc#L552-L592) and [Firefox’s geometry frame](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/layout/svg/SVGGeometryFrame.cpp#L207-L255).

## Reproduce the analysis

From the repository root, [the script](../../../scripts/interop.py) reads the checked-in index offline. `--paths` prints qualifying gaps. `--sample` adds the controls used for the experiment.

```sh
python3 scripts/interop.py
python3 scripts/interop.py --paths all
python3 scripts/interop.py --paths typed-om
python3 scripts/interop.py --sample letters
```

The index stores the original URL, both Blitz statuses, the passing products and counts of shared, failed and missing names. Tags use literal source matches, paths and recorded errors. They can miss external scripts and generated tests or match comments. For example, `--paths first-letter` is the narrow CSS2 punctuation family. `--sample letters` includes CSS2 selectors, CSS Pseudo and files containing `:first-letter`. The SVG trial used the union of `css` and `svg` samples. The relational selector trial used `css` and `selectors`. Overlapping results agreed and count once. The other trials used `css`.

To rebuild, fetch the [raw reports](runs.json) and the complete pinned WPT checkout. The script verifies SHA-256, product, version, revision and URL uniqueness. It reconstructs Blitz’s results through 0015 from [0002](../wpt/borders.json.gz) and the [candidate transitions](../candidates/changes.csv). I compared that reconstruction against the local 0015 run for every URL and named outcome.

```sh
mkdir -p .runs/interop
PYTHONPATH=scripts python3 - <<'PY'
import json
import subprocess
from setup import PINS, WPT, cached

cached("wpt-full", WPT, PINS["wpt"])
with open("blitz/results/interop/runs.json") as stream:
    for run in json.load(stream):
        subprocess.run(["curl", "-fsSL", "-H", "Accept-Encoding: gzip", run["raw_results_url"],
                        "-o", ".runs/interop/" + run["browser_name"] + ".raw.gz"], check=True)
PY
python3 scripts/interop.py --rebuild .runs/interop --index .runs/interop/check.csv.gz
```

To reproduce the first-letter trial in a fresh checkout, run the following after fetching WPT. This uses the [runner’s build settings](../../../scripts/run.py) and checks each [candidate tree](../candidates/stages.csv). Keep the images from each run because Blitz clears its output directory on startup.

```sh
python3 scripts/run.py --apply-only --out .runs/letter-trial
PYTHONPATH=scripts python3 - <<'PY'
import csv
import os
from pathlib import Path
import subprocess
import sys
from setup import CACHE, DATA, PINS, git

out = Path(".runs/letter-trial").resolve()
engine = out / "blitz"
with (DATA / "results/candidates/stages.csv").open() as stream:
    for row in list(csv.DictReader(stream))[3:16]:
        git(engine, "apply", "--index", "--whitespace=error-all", DATA / "patches" / row["patch"])
        assert git(engine, "write-tree") == row["tree"]
assert row["patch"] == "0015-srcset-descriptors.patch"
paths = subprocess.check_output([sys.executable, "scripts/interop.py", "--sample", "letters"],
                                text=True).splitlines()
env = dict(os.environ, WPT_DIR=str(CACHE / ("wpt-full-" + PINS["wpt"])),
           CARGO_TARGET_DIR=str(out / "target"), RAYON_NUM_THREADS="8", RUST_LOG="warn",
           CARGO_PROFILE_RELEASE_OPT_LEVEL="1", CARGO_PROFILE_RELEASE_CODEGEN_UNITS="64",
           CARGO_PROFILE_RELEASE_INCREMENTAL="true")
for stage in ("before", "after"):
    if stage == "after":
        git(engine, "apply", "--index", "--whitespace=error-all", DATA / "results/interop/first-letter.patch")
    subprocess.run(["cargo", "build", "--locked", "--release", "-p", "wpt",
                    "--no-default-features", "--features", "cpu"], cwd=engine, env=env, check=True)
    subprocess.run([out / "target/release/wpt", "--renderer", "vello-cpu", *paths],
                   cwd=engine, env=env, check=True)
    (engine / "wpt/output").rename(out / stage)
PY
```

The diagnostic changes are outside the default replay. Before adopting one, repeat the paired run on the new base, inspect every lost URL and named assertion, and run the broader qualifying selection. Reduce or drop local changes when upstream gains the same behavior.
