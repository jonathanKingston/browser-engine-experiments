# Where Speedometer 3 spends its time

At stage 2961 Servo scores 6.1 in Speedometer 3 where Chrome 159 scores 19.7, on one 4-core Linux container without a GPU. With the first six entries below it scores 7.0. Five more came later, and take another 5% off the time. On a Mac at stage 2030 it scored 25.9 and Safari 59.6.

## Each suite

### The first six entries

Time in ms, lower is better. Medians of three rounds of four iterations each. The browsers took turns.

| Suite | Before | After | Ratio | Chrome |
|---|---:|---:|---:|---:|
| TodoMVC-JavaScript-ES5 | 227 | 160 | 0.70 | 50 |
| TodoMVC-JavaScript-ES6-Webpack-Complex-DOM | 375 | 252 | 0.67 | 44 |
| TodoMVC-WebComponents | 48 | 45 | 0.92 | 19 |
| TodoMVC-React-Complex-DOM | 140 | 134 | 0.96 | 53 |
| TodoMVC-React-Redux | 121 | 114 | 0.94 | 50 |
| TodoMVC-Backbone | 121 | 103 | 0.85 | 33 |
| TodoMVC-Angular-Complex-DOM | 158 | 157 | 0.99 | 47 |
| TodoMVC-Vue | 78 | 71 | 0.92 | 29 |
| TodoMVC-jQuery | 1207 | 696 | 0.58 | 152 |
| TodoMVC-Preact-Complex-DOM | 79 | 81 | 1.02 | 17 |
| TodoMVC-Svelte-Complex-DOM | 75 | 74 | 0.98 | 15 |
| TodoMVC-Lit-Complex-DOM | 87 | 87 | 1.01 | 22 |
| NewsSite-Next | 455 | 454 | 1.00 | 128 |
| NewsSite-Nuxt | 395 | 380 | 0.96 | 105 |
| Editor-CodeMirror | 65 | 63 | 0.98 | 38 |
| Editor-TipTap | 256 | 146 | 0.57 | 129 |
| Charts-observable-plot | 137 | 132 | 0.97 | 64 |
| Charts-chartjs | 136 | 126 | 0.93 | 97 |
| React-Stockcharts-SVG | 245 | 239 | 0.98 | 117 |
| Perf-Dashboard | 227 | 218 | 0.96 | 99 |
| Geometric mean | 165 | 143 | 0.87 | 51 |

Two runs of nearly the same build differ by up to 4% on the shorter suites, so only the ratios below about 0.95 say something.

### All eleven

A later run of three rounds of four iterations, without Chrome. The score goes from 6.0 to 6.9. The machine was slower than in the first run, so only compare the columns of one table.

| Suite | Before | After | Ratio |
|---|---:|---:|---:|
| TodoMVC-JavaScript-ES5 | 222 | 161 | 0.72 |
| TodoMVC-JavaScript-ES6-Webpack-Complex-DOM | 378 | 270 | 0.71 |
| TodoMVC-WebComponents | 48 | 46 | 0.96 |
| TodoMVC-React-Complex-DOM | 142 | 137 | 0.97 |
| TodoMVC-React-Redux | 123 | 126 | 1.03 |
| TodoMVC-Backbone | 126 | 102 | 0.81 |
| TodoMVC-Angular-Complex-DOM | 166 | 156 | 0.94 |
| TodoMVC-Vue | 78 | 77 | 0.99 |
| TodoMVC-jQuery | 1286 | 658 | 0.51 |
| TodoMVC-Preact-Complex-DOM | 81 | 80 | 0.99 |
| TodoMVC-Svelte-Complex-DOM | 76 | 70 | 0.92 |
| TodoMVC-Lit-Complex-DOM | 89 | 88 | 1.00 |
| NewsSite-Next | 466 | 417 | 0.89 |
| NewsSite-Nuxt | 405 | 339 | 0.84 |
| Editor-CodeMirror | 66 | 64 | 0.97 |
| Editor-TipTap | 271 | 146 | 0.54 |
| Charts-observable-plot | 139 | 134 | 0.96 |
| Charts-chartjs | 137 | 126 | 0.92 |
| React-Stockcharts-SVG | 249 | 255 | 1.02 |
| Perf-Dashboard | 244 | 224 | 0.92 |
| Geometric mean | 168 | 145 | 0.86 |

In a run with all three builds, two rounds of four iterations, the geometric mean was 169, 154 with the first six and 146 with all eleven.

## The causes

**`innerHTML` was a page load.** It took 90% of the time of the jQuery suite, which sets the markup of a whole list for each new item. Each call made a document, a window's worth of state, a tokenizer and a tree builder, and then moved the nodes out of that document. `simplemarkup` scans the markup once and creates the nodes directly if the markup is simple. ES5 uses `DOMParser` in the same way.

**An `input` made its inner elements at once.** Each item of a to-do list has two of them, and most were replaced before a layout. `lateinputtrees` waits for the layout.

These two take the jQuery suite from 1230 ms to 612 ms in a run of their own.

**Fonts were looked up for each character.** That was 22% of the TipTap suite, which lays out a long text. `letterfonts` keeps the answer for ASCII.

**Hidden parts were painted.** Six suites have a page of 6,600 elements around the list, and 4,900 of them are hidden. `hiddencontexts` leaves those out of the display list. The React, Preact, Svelte and Lit suites, in ten rounds of ten iterations, take 5% less time with this and `letterfonts` than without.

`inputconstraints` and `typeidtable` are small: each saves 1 to 3% of the jQuery suite in the profile, which is too little to see in the timings.

The five later ones:

**The whole stacking context tree was built again for each layout.** The news suites open and close a menu 50 times in each step, and ask for a position each time. `keptcontexts` keeps the [parts of the tree](stacking-context-reuse.md#boxes-that-are-not-plain) in which nothing changed.

**Transitions compared every property.** The news suites have `transition: all` on many elements. `unchangedtransitions` looks only at the properties that can have changed.

**Each option of a drop-down had its own style query.** `optionlabels` asks once for all of them. Perf-Dashboard has several long drop-downs.

**Elements were searched for attributes they lack.** `attributenames`, parked after those eleven, keeps a bit for each name that an element has had. In three rounds of six iterations the ES6 suite takes 0.96 of the time with it, jQuery 0.97 and Backbone 0.98. WebComponents took 1.02 and Nuxt 1.01, which is within the noise.

**`querySelector` looked at every element of the page.** The ES6 suite asks for `[data-id="…"]` in every step, 23% of its time. `subtreefilter`, parked after `attributenames`, gives each element a small filter with the names of the elements, classes and attributes in its subtree. The query skips a subtree whose filter lacks the name, as in Firefox. The ES6 suite takes 0.60 of the time with it, and all 20 suites together 0.98. The others are about level: over eight rounds of eight iterations ES5, Backbone and Lit take 0.98 to 0.99 of the time, Nuxt 1.03 and observable-plot 1.04. Those two are at the edge of the noise.

**A canvas read the same colors again and again.** chartjs sets one of a few colors for each circle, and the CSS parser took 13% of the suite. `canvascolors` remembers them, for 0.83 of the time.

**Drawing commands went to the canvas thread 16 at a time.** `canvasbatches` starts with 16 and doubles that with each batch, up to 256. With both entries chartjs takes 0.75 of the time, and Perf-Dashboard, the other suite with many canvases, stays level at 1.02. These are ten rounds of eight iterations.

`unfetchedparses` leaves out a log message for each `DOMParser` call, 2% of ES5. `asciiscripts` finds the script of ASCII characters at once, 3% of TipTap. Both shares are from the profile.

## Charts with direct SVG drawing (`svgdirectspeed`)

[Direct SVG drawing](svg-direct-drawing.md) (stage 3,210) makes the six suites with a to-do list and a sidebar of icons 5 to 19% faster on Linux. The two suites with SVG charts got slower. Medians in ms, 4 runs of 5 iterations:

| | Before direct drawing (3,192) | With it (3,211) | With `svgdirectspeed` |
|---|---:|---:|---:|
| observable-plot | 126 | 189 | 151 |
| React-Stockcharts | 220 | 269 | 252 |

Labels and shapes are now laid out and drawn on the page's own thread, inside the timed part. Three costs were avoidable:

* usvg parsed the font again for each text label. Its `FontData` now keeps the parsed font, and all labels share it.
* Each shape's path was written out as text to compare it with the last one. The shapes are now compared directly.
* Layers of clipped groups were blended with tiny-skia's general pipeline. Layers without opacity now use whole numbers. Layers with opacity still use tiny-skia: our own version rounded 184 edge pixels of `marker-009.svg` in another way, and the page failed.

A warning that usvg logged for each label took another 3 to 4%; [`svgkeptdrawings`](svg-direct-drawing.md#animated-opacity-and-transforms-svgkeptdrawings) fixes it. Most of what remains used to happen after the timed part. We did not move the drawing to another thread, because a scroll frame could then show a chart blank until its images arrive.

On top of `svgkeptdrawings`, the two entries of this change together take observable-plot from 171 to 128 ms and React-Stockcharts from 249 to 235 ms.

### Why unpatched Servo is faster here

Servo without our patches takes 98 ms for observable-plot and 171 ms for React-Stockcharts, against 135 and 235 ms with them in the same run. On the Mac, at stage 3,192, we take 1.21 and 1.32 times as long. That isn't a slowdown to fix: unpatched Servo draws no text in inline SVG and ignores the page's style sheets there, so the charts have no labels. In one step of observable-plot it spends 0.8 ms on layout, where we spend 12.7 ms, mostly on styling, laying out and drawing the labels and shapes. Firefox and Safari draw them too, so compare these two suites with those.

## Changes that only repaint (`paintonlystyles`)

Stylo asked for a new layout when a `border-*-color`, `box-shadow`, `transition-*` or `animation-*` value changed. None of them moves anything, so a repaint is enough. Borders of collapsed tables are the exception, and Stylo already handles those separately. Ticking a checkbox also threw its box away, although only its style changes.

Over ten suites, with 3 runs of 5 iterations, this takes 4% less time. Ticking the to-dos takes 10 to 22% less in most of them.

## Checks

* 12,006 WPT pages about markup, forms, the DOM, custom elements, fonts, text, painting, positions and transforms give the same results, apart from seven. All seven vary between runs without the entries too, or pass on both builds when repeated five times: `at-font-face-font-matching.html`, `hide-before-reveal.html` and `select-appearance-button-after-option.html` are the ones that lost something in the single run.
* [`simple-markup.html`](../bench/simple-markup.html) parses random markup with and without the short cut, through `innerHTML` on connected and disconnected elements and shadow roots, `outerHTML`, `insertAdjacentHTML` and `DOMParser`. It compares the nodes, their attributes and the state of inputs. 140,000 results have no difference.
* For the five later entries, 17,450 WPT pages were compared with the first six: the same directories, and also transitions, animations, scrolling, overflow, anchors, containment, backgrounds, masks, variables and values. Four pages differ. `at-font-face-font-matching.html`, `hide-before-reveal.html` and `select-appearance-button-after-option.html` are the ones from above. `select-appearance-button-after-text.html` failed once, and passes five times of five when repeated on both builds.
* For `attributenames`, 6,724 WPT pages about selectors, HTML, the DOM, custom elements, shadow trees, editing and security policies. Four differ, and none passed before and fails now.
* For `subtreefilter` and `treewalkerroot`, the same 6,724 pages. Four differ, and none passed before and fails now.
* [`subtree-filter.html`](../bench/subtree-filter.html) changes a tree at random, with moves, clones, markup, SVG elements and names in upper case. It compares `querySelectorAll` with a walk over all elements that asks `matches()`. 48,000 queries have no difference. At first it had some without the filter too: `nextNode()` of a `TreeWalker` left a root without children. `treewalkerroot` fixes that.
* For `canvascolors` and `canvasbatches`, 4,488 WPT pages about canvases and paint worklets. All have the same results. [`canvas-colors.html`](../bench/canvas-colors.html) sets 8,000 random colors, some of which depend on the element, and finds no difference from a new canvas.
* For `svgdirectspeed` and `paintonlystyles`, 11,450 WPT pages: 1,569 of SVG, and others about borders, shadows, tables, form controls, masks, images, transitions, animations and page breaks. All have the same results as with `svgkeptdrawings`.
* A build that checks `keptcontexts` against the full walk found [no difference](stacking-context-reuse.md#boxes-that-are-not-plain).
* 700 random pages of nested boxes with `visibility`, `z-index`, transforms, filters, opacity and scrolling have the same picture on both builds. In half of them a script changes `visibility` after the first frames. On two pages WebRender smooths some letters in another way.

## What is left

Shares of the time of the suites, on average, with all entries but `asciiscripts`:

| | |
|---|---:|
| Compiled and interpreted script | 37% |
| Style | 8% |
| Layout | 8% |
| Box tree | 7% |
| Display list | 5% |
| Garbage collection | 4% |
| `innerHTML` | 4% |
| Kernel | 4% |
| Stacking context tree | 4% |
| Canvas | 3% |
| Selector queries | 2% |

The rest is spread over other DOM calls, and no single function has more than 2%. Firefox 153, with the same script engine, scores 15.6 here. Its compiled script takes about as long as in Servo, so most of the difference is in the other rows and in the calls between them.

Time that is spread this thinly is what a compiler profile helps with. [A build with one](profiled-builds.md) takes 8 to 14% less time. The other browsers ship such builds, and the timings here don't use it.

Smaller ones that were found but not changed:

* SpiderMonkey makes compiled code writable and executable in turn, which takes 2.4% on Linux. Firefox turns that off in its content processes with `javascript.options.content_process_write_protect_code`. It is a defence against exploits, and Macs with Apple's processors don't pay for it.
* The drop-downs of Perf-Dashboard get a layout before their width is known, and another one after. The first is 3% of that suite.
* Moving nodes out of a fragment runs the removal steps for each of them, about 6% of the jQuery suite.
* The page's thread waits for other threads and processes in 3.6% of the scored time, and loses its core to them in another 0.9%. The largest single wait is for a message from another process, 1.1%.
* `canvascurves` splits curves into lines in a way that takes a quarter of the canvas thread in chartjs. A simpler formula with the same precision saves 30% of the thread's time, but the suite takes as long as before, because the page doesn't wait for that thread.
* Text labels in SVG are still copied, written out as markup and parsed again after each change.

Only the time inside the `-sync` and `-async` measures counts for the score. A profile of the whole run mostly shows the preparation of each suite. Use release settings with one codegen unit and without incremental compilation, or calls between units that are normally inlined take over the profile.
