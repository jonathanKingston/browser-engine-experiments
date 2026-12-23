# Coverage opportunities outside CSS and SVG

**Build one Canvas 2D implementation for HTML and offscreen canvases.** In Blitz’s broader WPT selection, 2,167 qualifying Canvas URLs fail and 1,840 of those pass in all four comparison engines. A useful first test set has 296 files. For DOM work, start with frame documents and script execution. A local `currentScript` change made 4,501 previously absent assertions run, revealing the next dependencies.

[Browser criteria and CSS/SVG experiments](README.md) · [URL index](other.csv.gz) · [Canvas rerun](canvas.json.gz) · [Script experiment](current-script.csv)

## Scope and evidence

The same two-browser rule applies here. All four [pinned products](runs.json) reported all 30,023 selected URLs outside CSS and SVG. **21,471 qualify.** At the 0015 tree, 2,483 passed, 15,187 failed, 2,762 timed out, 1,033 skipped and five crashed. One URL has no result. Exactly two browsers pass 2,311 failures, three pass 4,108 and four pass 8,768.

These are URL results from 0015 alone. [Blitz’s full selection](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/wpt/runner/src/main.rs#L170-L191) excludes encoding and certain blocked tests. The full run stopped in [a WebIDL test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webidl/ecmascript-binding/es-exceptions/exceptions.html) before writing JSON. I used the 21,443 completed qualifying results in its verbose log and reran the other 27 reachable URLs on the same tree. All four comparison browsers pass the stalled URL. It remains `UNREPORTED` and contributes no failure. A useful follow-up is a shared DOM pre-insertion validity check. The test tries to insert a document under its own root. [Blitz’s append path](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/dom/node.rs#L292-L310) should check node types and ancestry before detaching anything.

The rows below overlap. Browser columns show whole-URL passes. Directory names, literal source matches and helper calls identify leads. Named outcomes are available here only for focused reruns.

| Qualifying failures | URLs | Chrome | Firefox | Servo | Ladybird | All four |
|---|---:|---:|---:|---:|---:|---:|
| Canvas directory | 2,167 | 2,137 | 2,113 | 1,903 | 2,118 | 1,840 |
| Frame document or window | 741 | 682 | 694 | 306 | 650 | 241 |
| Shadow attachment | 362 | 346 | 341 | 236 | 320 | 198 |
| Selection or range calls | 319 | 291 | 301 | 198 | 242 | 146 |
| Canvas pixel subset | 296 | 294 | 296 | 296 | 292 | 290 |
| MathML | 269 | 257 | 217 | 29 | 258 | 26 |
| Editing commands | 256 | 228 | 197 | 135 | 234 | 106 |
| html5lib runner variants | 163 | 153 | 154 | 151 | 163 | 143 |
| Custom element registry | 152 | 141 | 140 | 96 | 142 | 83 |

## Canvas 2D

I reran **296** URLs whose sources call `_assertPixel` and `ctx.fillRect` and directly use only `fillStyle`, `fillRect`, `clearRect`, `save`, `restore` or `globalAlpha` on `ctx`. Every file failed one named assertion that at least two peers passed. Of those files, 267 cover fill and stroke styles. Other objects, aliases and helpers can require additional APIs.

* All 154 offscreen cases report a missing `OffscreenCanvas`. All 142 HTML cases report a non-callable function. [The shared harness](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/canvas/resources/canvas-tests.js#L82-L98) requests a 2D context before executing the drawing code. [Blitz reflects dimensions](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/dom/element/attributes.rs#L282-L302) and stores [a custom paint source ID](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/node/element.rs#L985-L987). Its script layer lacks the 2D context.
* Use [HTML](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/canvas/element/drawing-rectangles-to-the-canvas/2d.fillRect.basic.html) and [offscreen](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/canvas/offscreen/drawing-rectangles-to-the-canvas/2d.fillRect.basic.html) versions of the same rectangle as the first pair. Identity of repeated context requests, bitmap sizing and reset, CSS color parsing, clipping, alpha and [one-pixel readback](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/canvas/resources/canvas-tests.js#L30-L49) come before paths and text. Use a shared bitmap and drawing-state stack. Connect the HTML host to paint invalidation.
* Compare [Chrome’s context factory](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/html/canvas/html_canvas_element.cc#L515-L567), [Ladybird’s context reset](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Bindings/Rust/src/canvas_2d/context.rs#L481-L533) and [drawing state](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Bindings/Rust/src/canvas_2d/drawing_state.rs#L94), and [Firefox’s save and restore](https://github.com/mozilla-firefox/firefox/blob/FIREFOX_163_0b3_RELEASE/dom/canvas/CanvasRenderingContext2D.cpp#L2443-L2498). The 296 URLs are a regression set. No Canvas implementation was tested.

## What the parser tests need before they reach the parser

[The html5lib helper](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/syntax/parsing/resources/test.js#L227-L245) reads the active script’s dataset to choose a runner. Blitz already implements [dataset](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/runtime/bootstrap/interfaces.js#L119-L134). The [diagnostic patch](current-script.patch) carries the script node through [classic script evaluation](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/document.rs#L173-L220), restores the previous value before microtasks and leaves modules alone. Compare [Ladybird’s save and restore](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Rust/src/html/script.rs#L1649-L1665). Review shadow roots, nested evaluation, node removal and exception handling before adoption.

I ran the same **172 URLs** before and after. The [module case](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/scripting-1/the-script-element/module/currentScript-null.html) gained a pass. Four assertions improved in [Document.currentScript](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/dom/documents/dom-tree-accessors/Document.currentScript.html), which still timed out. Five timeouts stayed timeouts. No passing URL or assertion regressed. Seven previously absent popover assertions ran and failed.

All 163 parser variants went from zero subtests to reporting all **4,501** matching names. Every one still failed. [The three code paths](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/syntax/parsing/resources/test.js#L94-L134) explain where to look next.

| Newly failing checks | Observed result | Next dependency to verify |
|---:|---|---|
| 2,948 | Null or undefined object, 1,474 in each write mode | Same-origin `iframe.contentDocument`, then `open/write/close` with an incremental parser |
| 1,351 | `Blob is not defined` | Blob storage, object URL lifetime and iframe loading |
| 202 | Non-callable function in URL variants | Fragment parsing and [tree normalization](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/syntax/parsing/resources/test.js#L28-L35). [Blitz’s Node methods](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/dom/node.rs#L17-L68) omit `normalize()`. The error lacks a stack. |

The frame dependency appears in [the shared helper](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/syntax/parsing/resources/test.js#L317-L336), so a literal source search for `.contentDocument` misses these wrapper pages. Start with a same-origin blank document and its own global, then navigation and event ordering. [Servo’s frame accessors](https://github.com/servo/servo/blob/4f6d8c08f/components/script/dom/html/embedded_content/htmliframeelement.rs#L1062-L1085) are a useful reference.

## Two more shared building blocks

* **Live ranges.** Selection or range calls overlap with 90 of the 256 editing-command failures. The union is 485 URLs. [Blitz tracks selection endpoints and rendered offsets](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/dom/selection.rs#L13-L51). Store DOM boundary points separately from rendering and update them on insertion, removal, text edits and splits. Then expose range methods and selection direction. Compare [Ladybird’s live ranges](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Rust/src/dom/range.rs#L398-L449) and [Chrome’s text and subtree updates](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/dom/range.cc#L1448-L1555). This also gives the first-letter work a way to test original text offsets.
* **Element identity and tree traversal.** [Blitz gives elements a common script prototype](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-vibey-script/src/runtime/bootstrap/interfaces.js#L23-L56) and [returns false for MathML](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/packages/blitz-dom/src/stylo/dom.rs#L460-L475). Preserve namespace and local name through wrapper creation, use genuine per-interface prototypes and distinguish DOM children from the flattened tree. Compare [Servo’s HTML element construction](https://github.com/servo/servo/blob/4f6d8c08f/components/script/dom/html/htmlelement.rs#L138-L177) and [Ladybird’s slot invalidation](https://github.com/LadybirdBrowser/ladybird/blob/37be42b5a8c40e1dffe23eda79fed5962f90fabf/Libraries/LibWeb/Rust/src/css/style/slot_assignment.rs#L21-L62). Math layout needs its own row and baseline algorithm, as in [Chrome’s MathML rows](https://github.com/chromium/chromium/blob/160.0.8195.19/third_party/blink/renderer/core/layout/mathml/math_row_layout_algorithm.cc#L190-L230).

Treat server-dependent and automated input tests separately. [The runner reads local files](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/wpt/runner/src/net_provider.rs#L46-L94), uses [dummy navigation](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/wpt/runner/src/main.rs#L431-L435) and [intercepts testdriver calls](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/wpt/runner/src/test_runners/harness_test.rs#L60-L110). More JavaScript methods alone cannot supply server behavior or trusted user input.

## Replay

```sh
python3 scripts/interop.py --other
python3 scripts/interop.py --other --paths canvas-pixels
python3 scripts/interop.py --sample scripts
```

For a paired script run use the [first-letter replay recipe](README.md#reproduce-the-analysis) with `scripts` in place of `letters` and `current-script.patch` in place of `first-letter.patch`. For the Canvas check, run the unmodified 0015 tree on the `canvas-pixels` paths.

To rebuild the supplementary index, put the four [raw browser reports](runs.json), 0015’s `full --list` output as `selection.txt`, its `full --verbose` log as `0015.log` and the verbose log of the 27 additional URLs as `remaining.log` in the same folder. The latter paths are the qualifying WebIDL URLs lexically after the stalled test. For a completed run use an empty `remaining.log`. Run `python3 scripts/interop.py --other --rebuild .runs/interop --index .runs/interop/other-check.csv.gz`. A different run can have different outcomes. The stored [index](other.csv.gz) preserves all observed URL statuses, including the unreported case.
