# Current web libraries in patched Servo

This trial asks whether current web libraries work in patched Servo, and whether they show gaps that the WPT lists miss. The dashboard has a [separate run of the production apps](#dashboard-run). None of these trials affects the WPT score.

The original trial ran the end of the series at `9d52e8c99d` (1,143 stages) and unpatched Servo at `875075355c`, both headless on Linux x86-64 with experimental features on. Chromium 159 ran the same steps. A failure counted only if Chromium passed and Servo failed all three tries.

## Result

All five libraries start, render, update, route and load modules on demand. The four that render on a server also hydrate. Nothing crashed or hung in the apps. With the libraries’ own test suites and Speedometer added, we found 19 browser causes and one WebDriver bug.

* For 8 of the 19, WPT pages that cover or touch the cause are on the list. For 3 more, WPT has pages that are not on the list. We found no WPT page for the other 8.
* Two of the 19 are regressions from our own series. Both have a waiting fix that works.

| Library | Patched | Unpatched | Chromium | What fails in patched Servo |
| --- | ---: | ---: | ---: | --- |
| React 19.3.1 | 33/41 | 32/41 | 41/41 | `adopted-stylesheet`, `number-arrow-keys`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `select-multiple`, `select-option`, `svg-geometry` |
| React 19.3.1, development | 33/41 | 32/41 | 41/41 | `adopted-stylesheet`, `number-arrow-keys`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `select-multiple`, `select-option`, `svg-geometry` |
| Vue 3.5.48 | 32/38 | 30/38 | 38/38 | `adopted-stylesheet`, `number-arrow-keys`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `svg-geometry` |
| Vue 3.5.48, development | 32/38 | 30/38 | 38/38 | `adopted-stylesheet`, `number-arrow-keys`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `svg-geometry` |
| Svelte 5.63.0 | 30/38 | 27/38 | 38/38 | `adopted-stylesheet`, `deep-link-reload`, `number-arrow-keys`, `own-custom-element`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `svg-geometry` |
| Svelte 5.63.0, development | 30/38 | 27/38 | 38/38 | `adopted-stylesheet`, `deep-link-reload`, `number-arrow-keys`, `own-custom-element`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `svg-geometry` |
| Angular 22.3.4 | 31/38 | 29/38 | 38/38 | `adopted-stylesheet`, `number-arrow-keys`, `radio-arrow-keys`, `range-input`, `relayout`, `select-keyboard`, `svg-geometry` |
| Angular 22.3.4, development | 32/38 | 30/38 | 38/38 | `adopted-stylesheet`, `number-arrow-keys`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `svg-geometry` |
| jQuery 4.1.0 | 25/34 | 25/34 | 34/34 | `adopted-stylesheet`, `deep-link-reload`, `number-arrow-keys`, `radio-arrow-keys`, `range-input`, `select-keyboard`, `select-multiple`, `select-option`, `svg-geometry` |

Steps passed in patched Servo by feature, for the production builds:

| Feature | React | Vue | Svelte | Angular | jQuery |
| --- | ---: | ---: | ---: | ---: | ---: |
| First render | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Keyed lists | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| Controlled inputs | 5/7 | 5/7 | 5/7 | 5/7 | 5/7 |
| Selects and forms | 4/8 | 6/8 | 6/8 | 6/8 | 4/8 |
| Form actions | 1/1 | – | – | – | – |
| Event delegation | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Routing | 2/2 | 2/2 | 1/2 | 2/2 | 1/2 |
| Lazy-loaded modules | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Async loading | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| Portals and dialogs | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| Transitions | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 |
| View transitions | 1/1 | – | – | – | – |
| Deferred updates | 1/1 | – | – | – | – |
| Scoped styles | 1/1 | 1/1 | 1/1 | 1/1 | – |
| Custom elements | 1/2 | 2/3 | 1/3 | 2/3 | 1/2 |
| Layout and observers | 2/2 | 2/2 | 2/2 | 1/2 | 2/2 |
| Raw HTML and SVG | 1/2 | 1/2 | 1/2 | 1/2 | 1/2 |
| Hydration | 2/2 | 1/1 | 1/1 | 2/2 | – |
| Streamed HTML | 1/1 | – | – | – | – |
| Animated list moves | – | 1/1 | 1/1 | – | – |

Every failure in the first table happened in all three tries. The series fixes list animation and transitions in Svelte, transitions in React and Angular, going back in Vue Router, and clicking an option through WebDriver in Vue, Svelte and Angular.

## Library test suites

| Suite | Patched | Unpatched | Chromium |
| --- | ---: | ---: | ---: |
| jQuery 4.1.0 browser tests | 1,166 of 1,190 | 1,166 of 1,187 | 1,188 of 1,189 |
| Vue 3.5.48 `e2e-browser` | 80–82 of 88 | 80 of 88 | 84 of 88 |
| Speedometer 3.1 suites that finish without errors | 30 of 32 | 31 of 32 | 32 of 32 |

* **jQuery:** the same 24 tests failed in all three patched runs. The second and third runs covered only the modules with failures. Of the 24, 22 count. `trac-10080` also times out in Chromium, and jQuery skips the `unload` test there. The unpatched and Chromium runs were single runs.
* **Vue:** three tests need the DevTools protocol, which this setup lacks, so they were not tested. One more also fails in Chromium. Two others are not browser gaps. `dynamic name` compares the order of `class` and `style` in the HTML. `with scale` compares positions that differ by about a pixel because Servo keeps fractions in the default line height. Three tests failed in only some of the runs.
* **Speedometer:** the two failures repeated in three more runs. The other 30 suites passed in one run. No speeds were recorded.
* **Not run:** React’s own suite, because it uses jsdom instead of a browser.

## Causes

Each cause has a page without a library in `servo/libraries/reduced.py`. Every page fails three times out of three in patched Servo and passes three times out of three in Chromium. All except the two regressions also fail on the unpatched pin. “On the list” means the dashboard’s list of WPT work at `9d52e8c99d`.

### Regressions from the series

| Cause | Seen in | WPT | Fix |
| --- | --- | --- | --- |
| Hiding an element leaves its box behind if the page has a numbered list or a CSS counter. `offsetWidth` keeps the old size. The counter pass from stage `counters` stops at a hidden element before it marks the path to it. | jQuery `toggle()`, `:visible` and `:hidden` (4 tests) | None found | `counterhidden` in [#325](https://github.com/jonathanKingston/browser-engine-experiments/pull/325). It works. |
| `SVGSVGElement` has `createSVGPoint` since stage `svgfactory` but no `getScreenCTM`. Charting code checks for the first and then calls the second. | Speedometer `React-Stockcharts-SVG` | `svg/types/scripted/SVGGraphicsElement.getScreenCTM.html`, not on the list | `svgctm`, stage 1301. It works. |

### Gaps that affect all or most libraries

| Cause | Seen in | WPT | Claimed |
| --- | --- | --- | --- |
| Up and Down do nothing in `<input type=number>` | All five apps | `input-events/input-events-arrow-key-on-number-input*.html`, not on the list | No |
| Arrow keys do nothing in `<input type=range>` | All five apps | None found | No |
| Arrow keys do not move between radio buttons | All five apps | `radio-focused-and-scrolled-into-view.html`, on the list | `radioarrows` in [#311](https://github.com/jonathanKingston/browser-engine-experiments/pull/311) |
| Letters and arrow keys do nothing on a closed `<select>` | All five apps | Only pages for the customizable `<select>` | No |
| `adoptedStyleSheets` is missing. It works with `--pref=dom_adoptedstylesheet_enabled=true`, but the experimental set leaves it off. | All five apps | About ten `css/cssom/CSSStyleSheet-constructable*` and `adoptedstylesheets-*` pages, on the list | No |
| `getBoundingClientRect()` returns zeros for shapes inside `<svg>`, and `elementFromPoint()` finds only the `<svg>` | All five apps | `svg/interact/scripted/*hittest*` and `css/cssom-view/scrollIntoView-svg-*`, on the list. We did not check that this cause explains each page. | No |

### Gaps that one library or suite showed

| Cause | Seen in | WPT | Claimed |
| --- | --- | --- | --- |
| A stylesheet never applies if its `media` changes while it loads. Angular’s default production build loads its main stylesheet this way, with `media="print"` first. | Angular production build | None found | No |
| After a reload, going back to an entry with a null state fires no `popstate` | Svelte and jQuery `deep-link-reload` | None found. `popstate_event.html` does not reload. | No. `restoredentries` in [#360](https://github.com/jonathanKingston/browser-engine-experiments/pull/360) does not fix it. |
| A `<style>` added to a shadow tree that already has styles does not restyle it | Svelte custom element | None found | No |
| `Range.getClientRects()` returns nothing for a range inside one text node | Speedometer `Editor-CodeMirror`, which stops with an error | `css/cssom-view/range-bounding-client-rect-with-nested-text.html` and three others, on the list | No |
| `getComputedStyle()` gives the content width of a `box-sizing: border-box` element | 9 jQuery tests | `css/css-ui/box-sizing-027.html`, on the list | No |
| CSP blocks a script whose nonce was set only with `script.nonce` | 3 jQuery tests, which time out | `content-security-policy/nonce-hiding/script-nonces-hidden.html`, on the list | No |
| `getAllResponseHeaders()` joins repeated headers without `", "` | 1 jQuery test | `xhr/getallresponseheaders.htm`, on the list | No |
| `DOMParser` adds no `parsererror` to malformed XML | 2 jQuery tests | `domparsing/DOMParser-parseFromString-xml-parsererror.html`, not on the list | No |
| `<col span=2>` reports the width of one column | 1 jQuery test | None confirmed | No |
| `innerHTML` parses the contents of `<noscript>` as elements even though script is on. Text that a sanitizer saw as inert can run. | 1 jQuery test | None confirmed for `innerHTML`. `html/syntax/parsing/noscript-template-querySelector.html` checks templates and is on the list. | No |
| `<frame>` has no document | 1 jQuery test | `html/semantics/embedded-content/the-frame-element/*`, on the list | `framenavigable` in [#311](https://github.com/jonathanKingston/browser-engine-experiments/pull/311) |

### WebDriver only

Element Click on an `<option>` fires a `change` event that does not bubble. React and jQuery listen on an ancestor and miss it. Choosing an option in the real menu fires events that bubble, so sites are not affected. WPT’s `webdriver/tests/classic/element_click/select.py` does not check this.

## Work list, in order

All 20 causes are here. Each item is done when its pages in `reduced.py` pass, and the matching steps or suite tests with them. Items without a WPT page need one of our own, since the WPT score will not show the change.

First, land the four fixes that are waiting. They work, as [the check below](#check-of-the-waiting-fixes) shows:

1. **Hidden elements beside a counter.** `counterhidden` in #325. Our regression. Pages: `hide-block-beside-counter`, `hide-block-without-counter`. Needs a WPT page.
2. **`getScreenCTM`.** Fixed by `svgctm`. Our regression. Page: `svg-point-has-ctm`.
3. **Radio buttons and arrow keys.** `radioarrows` in #311. Page: `radio-arrow-key`.
4. **Documents in `<frame>`.** `framenavigable` in #311. Page: `frame-document`.

Then the gaps that nobody has claimed, starting with those that break navigation, whole pages or every library:

5. **`popstate` after a reload.** Patched by `popstate`. `History::activate_state` fires the event only if the state ID changed. After a reload both IDs are empty for an entry with a null state. #360 does not change this. Page: `popstate-after-reload`. Needs a WPT page.
6. **Stylesheets whose `media` changes while they load.** Patched by `linkmedia`. Angular’s default production build loses its main stylesheet. Page: `media-changed-while-loading`. Needs a WPT page.
7. **`Range.getClientRects()` inside one text node.** Patched by `rangetextrects`. CodeMirror stopped with an error. Stage 1321, `rangerects`, fixes that and `range-text-rect`. The entry adds partly selected text and text cursors. Pages: `range-text-rect`, `range-caret-rect`.
8. **`adoptedStyleSheets`.** Done by `adoptedstylesheets` (#432) in `servo/pending`. Page: `adopted-stylesheets`.
9. **Number and range inputs with the keyboard.** Patched by `numberkeys` and `rangekeys`. Pages: `number-arrow-key`, `range-arrow-key`. Range needs a WPT page.
10. **Closed `<select>` with the keyboard.** Patched by `selectkeys`. Pages: `select-type-letters`, `select-arrow-key`, `select-choice-is-valid`. Needs a WPT page.
11. **Positions and hit testing of shapes inside `<svg>`.** Patched by the [eight entries](#shapes-inside-svg) that end in `svgintersection`. Pages: `svg-shape-rect`, `svg-shape-hit`. Text is patched by [five more entries](#text-inside-svg) in `servo/pending`.

Then the gaps that one library or test suite showed:

12. **`innerHTML` and `<noscript>`.** First of these because it can defeat a sanitizer. Page: `noscript-in-inner-html`. Needs a WPT page.
13. **Nonces set with `script.nonce`.** Pages: `nonce-property`, `nonce-attribute`.
14. **Computed width of `border-box` elements.** Fixes 9 jQuery tests. Page: `border-box-computed-width`.
15. **A `<style>` added to a styled shadow tree.** Done by `shadowstylechange` (#432) in `servo/pending`. Page: `style-added-to-styled-shadow`. Needs a WPT page.
16. **Repeated headers in `getAllResponseHeaders()`.** Patched by `xhrheaders`. Page: `repeated-response-header`.
17. **`parsererror` from `DOMParser`.** Page: `xml-parse-error`.
18. **Width of `<col span>`.** Page: `col-span-width`. Needs a WPT page.
19. **`change` from a WebDriver click on an `<option>`.** Patched by `optionevents`. Affects tests, not sites. Page: `webdriver-option-click-bubbles`.

The patches showed one more gap:

20. **`history.state` after a reload.** A page that reloads on an entry with a state gets `null`. Routers that keep a position or key there lose it. #360 changes how a document finds its own entry, so do this after it lands. Page: `history-state-after-reload`.

After items 1 to 11, run the whole trial again on the current series.

### Check of the waiting fixes

The control is `main` at `ec6c57b` (1,210 stages). It fails the same steps and pages as the trial did, so the newer stages closed none of these gaps. The other build adds the first four fixes and the pending entries they build on, 43 in all. Every row was the same in three runs.

| Check | Control | With the fixes |
| --- | --- | --- |
| `hide-block-beside-counter`, and the 4 jQuery tests that hide elements | Fail | Pass |
| `svg-point-has-ctm`, and Speedometer’s `React-Stockcharts-SVG` | Fail | Pass |
| `radio-arrow-key`, and the `radio-arrow-keys` step in all five libraries | Fail | Pass |
| `frame-document`, and jQuery’s `<frame>` test | Fail | Pass |

No page, app step or test in jQuery’s `css`, `effects` and `traversing` modules passed in the control and failed with the fixes. The other jQuery modules, Vue’s tests and WPT were not run on these builds.

`restoredentries` does not compile on that series, because the stage `replacedentry` changed the same history code. We ran it with the two entries before it on the trial’s 1,143 stages, where every page and app step gave the same result as without it.

## First patches

Five entries in `servo/pending` cover items 5, 6, 7, 16 and 19. They are one batch, built on `dropwdframepaint` (1,290 stages).

| Check | Before | After |
| --- | ---: | ---: |
| WPT pages passed, of 2,649 for history, ranges, style sheets, selection and headers | 1,934 | 1,950 |
| React steps, of 41 | 33 | 35 |
| Vue steps, of 38 | 32 | 32 |
| Svelte steps, of 38 | 30 | 31 |
| Angular steps, of 38 | 31 | 32 |
| jQuery steps, of 34 | 25 | 28 |
| Speedometer `Editor-CodeMirror` | Fail | Pass |

A step fails if it fails three times in a row. The reduced pages, the two Speedometer suites and jQuery’s `css`, `effects` and `traversing` modules gave the same result each time. The WPT pages ran once on each build. No library step or jQuery test that passed before fails now. Two WPT pages lost a pass:

* `the-history-interface/001.html` has a race. We ran it 348 times on each of two builds that differ only in `popstate`, in turn. It failed 112 times without the patch and 125 with it, always at the same one or four assertions. The difference is within chance (p about 0.3). A `hashchange` event from an earlier step can reach the listener of a later one.
* `link-error-handler-triggers-abort-crash.html` timed out once, then passed three times.

`xhr/getallresponseheaders.htm` still fails. Its requests for `.asis` files end in a network error on both builds, so it never reaches the headers.

* **`popstate`:** the constellation only tells a document about a traversal that changes its entry, so the event now fires each time. We compared 18 sequences of loading, pushing, replacing, reloading and moving through history with Chromium, three of them in a frame. A first load or a plain reload fires no event. Only `history.state` right after a reload differs (item 20).
* **`linkmedia`:** the sheet takes the current `media` attribute when it finishes loading. Twenty-three cases match Chromium. They change, remove or empty the attribute during and after the load, change `href` too, move or remove the link, or fail to load. This gap and the `popstate` one are also in the unpatched pin.
* **`rangetextrects`:** ranges now have rectangles for selected text, and for selected elements whose parent is not selected. Ranges over elements used to include everything after the range. Three differences from Chromium remain:
    * Text in `::first-letter` is left out.
    * A range that holds only a line break, or text that has no box at all, has no rectangle.
    * Each text node searches the fragments of its container. A range over 3,000 lines in one element took 460 ms, and 27 ms in Chromium.

## Keyboard patches

`numberkeys`, `rangekeys` and `selectkeys` cover items 9 and 10. They are one batch, built on stage 1504. The last column of the first table also has the five entries above and the seven of #432 that end in `adoptedstylesheets`.

| Steps passed | Stage 1504 | With all 15 pending entries |
| --- | ---: | ---: |
| React, of 41 | 34 | 40 |
| Vue, of 38 | 33 | 37 |
| Svelte, of 38 | 31 | 37 |
| Angular, of 38 | 32 | 37 |
| jQuery, of 34 | 26 | 33 |
| Reduced pages, of 27 | 7 | 20 |

A step fails if it fails three times in a row. The one step that still fails in every app is `svg-geometry` (item 11). The two Speedometer suites, `Editor-CodeMirror` and `React-Stockcharts-SVG`, pass on both builds. jQuery’s `css`, `effects` and `traversing` modules have the same four failures on both, all in computed widths (item 14).

The keyboard batch ran 5,873 WPT pages on each build. The saved comparison has the 4,384 of them for forms, focus, input events, editing, selection and widgets. There, 3,469 pages passed before and 3,473 after, with six more assertions and no losses. The other pages are for navigation, style sheets and layout. Those with a loss failed now and then without the patches too, in eight more runs of each build.

We compared 95 cases with Chromium. 80 match exactly, up from 16. Some of the others only differ in how a number is written or in which steps fire `beforeinput`. These differ in what the keys do:

* Ctrl, Alt and Meta with an arrow key do not change a number or range input. Chromium ignores those keys and steps.
* Down in an empty number input with a positive minimum does nothing, as `stepDown()` does. Chromium goes to the minimum.
* If the minimum of a number input is above its maximum, the value does not change.
* Typing `e` in a `<select>` does not find `Élan`.
* Typing skips options with `display: none`. Chromium selects them.
* The arrow keys do nothing in date inputs, which are plain text fields in Servo.
* With `appearance: base-select`, the arrow keys change the selection. Chromium opens the menu.

List boxes, with `multiple` or a `size` above one, do not take keys yet. The embedder handles the keys of an open menu.

`rangetextrects` was refitted to stage 1504. Its first rebase did not compile. A text cursor after the last box of its text now has a rectangle, for example after white space that has collapsed. On a blank line in `<pre>` that is the end of the line before, where Chromium returns nothing. On 614 pages for ranges, selection and CSSOM View, 472 passed before and 475 after. The gains are `getBoundingClientRect-newline.html`, `range-bounding-client-rect-with-nested-text.html` and `anchor-scroll-js-expose.html`. The last one also passed in eight later runs without the patch, so do not count it. One assertion is lost, in `getBoundingClientRect-shy.html`. It passed because the old rectangle covered the whole word, which happened to have the expected width. Servo’s text fragments leave out the hyphen.

## Shapes inside SVG

Eight entries cover item 11. They are one batch, built on `mediarecorder` (1,522 stages): `svgclientrects`, `svgoverflow`, `svgpointerevents`, `svghit`, `svgcliphit`, `svgpointin`, `svgusecontents` and `svgintersection`.

Servo draws an inline SVG as one picture, so the elements inside it have styles but no boxes. Script now works out a shape’s position, and which shape is under a point, when something asks for it. Nothing is stored, so there is nothing to clear when the page changes.

| Check | Before | After |
| --- | ---: | ---: |
| WPT pages passed, of 5,801 for SVG, transforms, CSSOM View, masking, pointer events and intersection observers | 4,502 | 4,537 |
| React steps, of 41 | 35 | 36 |
| Vue steps, of 38 | 34 | 35 |
| Svelte steps, of 38 | 33 | 34 |
| Angular steps, of 38 | 33 | 34 |
| jQuery steps, of 34 | 27 | 28 |
| Reduced pages, of 27 | 9 | 11 |

`svg-geometry` now passes in every app. In WPT, 819 more assertions pass and none are lost. `a.target-dynamic-update.html` failed before and now times out: it gets as far as clicking a link drawn by `<use>`.

The entries were refitted to stage 1756 and measured there again, on the same 5,801 WPT pages: 4,657 pass before and 4,692 after, with 818 more assertions and none lost. The link page still times out. The other rows are from stage 1522.

We also compared 11 pages with Chromium at 5,929 points each. Six match at every point. The other five differ at 499 points in all: 388 for `clip-path: circle()`, and the rest along edges. In 300 random SVGs that a script then changed, no position or hit differed from a fresh copy of the page.

`Charts-observable-plot`, `React-Stockcharts-SVG` and `TodoMVC-JavaScript-ES5-Complex-DOM` in Speedometer took the same time before and after, within the spread of five runs. A hit test looks at every element of the SVG under the point. With 10,000 circles it takes about 4 ms in a quick build, and with 10,000 stroked rectangles about 7 ms.

These still differ from Chromium:

* The content of `foreignObject` isn’t laid out, so only its own box can be hit.
* A shape drawn by `<use>` keeps the paint of the original element. A `fill` or `stroke` that it should inherit from the `<use>` doesn’t change where it can be hit.
* A click on a link that is drawn by `<use>` doesn’t follow it. Links outside `<use>` work.
* A `clip-path` with a basic shape, such as `circle()`, isn’t drawn on elements inside an SVG and doesn’t clip hits either.
* `vector-effect: non-scaling-stroke` isn’t drawn, so hits use the scaled stroke.
* A shape without a width, height or radius has an empty rectangle at the origin of its coordinates. `getBBox()` returns zeros for it, which is what WPT expects. Chromium keeps its position.
* A shape can’t be hit in the padding of the outer `<svg>`, where Servo doesn’t draw it.
* Chromium limits enormous coordinates to about 33 million pixels. Servo doesn’t.
* WebDriver refuses to click an `<a>` or `<g>` inside an SVG. It can click the shapes in them.

## Text inside SVG

Five entries in `servo/pending` cover the part of item 11 that was left: `svgtextanchor`, `svgpagefont`, `svgtextlength`, `svgtextbounds` and `svgtexthit`. They are one batch, built on `svgpagestyle`.

SVG text was drawn at 16px in the default font whatever the page’s CSS said, and script couldn’t measure it. The first two entries draw it with the page’s fonts and `text-anchor`. The others ask the renderer that draws the text where each character is, and use the answer for the methods that measure text, for rectangles and for hit testing. Each `<text>` keeps its last layout, with everything it was made from, so a change to any of it measures again.

| Check | Before | After |
| --- | ---: | ---: |
| WPT pages passed, of 3,106 with SVG | 2,205 | 2,246 |
| WPT assertions passed on those pages | 19,923 | 24,178 |

Of the new assertions, 3,996 are in one page, `pointer-events-fill-stroke-hittest.html`. Four pages are lost. All of them passed because something was missing on both sides of a comparison:

* `use-element-animations.html` and `use-element-web-animations.html` need a separate animation in the copy that a `<use>` draws.
* `text-font-face-load-image.html` needs `@font-face` inside an SVG image.
* `getBoundingClientRect-svg.html` needs rectangles for a `Range` in SVG text.

In 720 random changes to SVG text from script, no measurement or hit differed from new elements with the same content. Fourteen changes of style were drawn the same as a fresh page. `servo_fuzz.py --relayout` found the same two failures before and after, on 240 pages. We didn’t run the library apps again. Speedometer’s `React-Stockcharts-SVG` and `Charts-observable-plot` stay within the spread of ten runs.

Two more entries follow. With `svgpagefont`, text whose page CSS names only fonts that are missing or still loading disappeared. That was our regression, and `svgfontfallback` fixes it. `svginheritstyle` leaves font properties that an element inherits out of the copy that is drawn. Drawing is still slower than before the text entries. With 1,000 labels and the `font` shorthand, a draw takes 75 ms of CPU without them, 95 ms with them, and 89 ms with `svginheritstyle`.

In a quick build, measuring 1,000 labels takes about 0.2 seconds the first time. A hit test over them takes about 6 ms, from about 1 ms.

These still differ from Chromium:

* `text-transform`, `direction`, `text-orientation` and the sideways writing modes have no effect on SVG text. The renderer doesn’t support them.
* `selectSubString()`, and `textLength` and `lengthAdjust` in script, are missing.
* An animation of `startOffset` or `path` on a `<textPath>` has no effect.
* With `textLength`, each chunk of text gets the length, not the whole element.

## Dashboard run

On 26 December 2026 the [saved run](../libraries/series.json) at [stage 3054](https://github.com/jonathanKingston/browser-engine-experiments/tree/2030baf472897980b8bccf15f9bc8ac7de22c1fc), `quietprocessexit`, passed every step on the first try in React (41/41), Vue (38/38), Svelte (38/38), Angular (38/38) and jQuery (34/34). A second run on the same binary produced an identical step log. Chromium 156 passed each step in a separate run.

The eight [SVG patches](#shapes-inside-svg) are stages 1867–1874 in this series. The harness checks the width of the circle with `getBBox()` and `getBoundingClientRect()`. Separately, we measured the painted circle in WebDriver screenshots at one device pixel per CSS pixel. Clicking `#more-cols` grew both diameters from 20 to 30 pixels in every app. At 12 pixels to the right of centre, white turned black and `elementFromPoint()` now found `#circle`. These checks add no steps to the totals.

```sh
python3 scripts/servo_libraries.py --out .runs/library-series --jobs 4 --save
python3 scripts/servo_dashboard.py --out .runs/servo-dashboard
```

Use a dedicated output directory. The first command builds the five production apps from their lockfiles, verifies the pinned trees, builds Servo and calls `servo/libraries/run.py` once. The apps use a loopback server. Servo runs headless with experimental features, the default process mode, the RTC backend and dummy media.

The detailed log stays in `library-steps.json` in the output directory. Without `--save`, the summary stays there too. With it, the command replaces `servo/libraries/series.json` for the dashboard. Each row gives the app, step, tries and failures. A step that passes immediately runs once. An initial failure gets two retries in fresh browsers. Three failures count as failed, one or two as flaky. Missing steps stay unmeasured. If the pinned trees differ from the saved run, the dashboard shows the measured stage and marks the checked-out series unmeasured. The original trial and the SVG patch comparisons contribute no steps to this run.

## Run it again

```sh
node servo/libraries/build.mjs --install
python3 servo/libraries/run.py --browser servo=PATH --browser chromium=PATH
python3 servo/libraries/reduced.py --browser servo=PATH --browser chromium=PATH
```

The built apps go to `.runs/libraries`. The results of this trial are in `servo/libraries/results.json`. No library code is in this repository. The libraries are under the MIT licence, except RxJS and TypeScript, which are under Apache 2.0.

`suites.py` needs a checkout of each project:

* **jQuery:** tag `4.1.0`, then `npm ci`, `npm run pretest` and `npm run build:main`.
* **Vue:** tag `v3.5.48`, then `pnpm install --ignore-scripts`, `pnpm add -Dw @vitest/browser-preview@4.1.12` and `PATH=$PWD/node_modules/.bin:$PATH node scripts/build.js vue -f global -d`.
* **Speedometer:** branch `release/3.1`. It needs no build.
