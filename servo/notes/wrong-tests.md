# Wrong tests in the Safari gap

Safari passes 558 pages that patched Servo fails at stage 2,978, `avifsignature`, with separate processes and without tentative tests. We compared the suspicious ones with their specifications.

- 34 pages have a mistake in the test or its reference. [`wrong-tests.patch`](wrong-tests.patch) has a fix for each. WPT has already corrected two of them, `update-recovery` and `response-consume`, after the revision that we use.
- 39 test262 pages fail because of WPT's wrapper. [`unhandledrejections.patch`](../harness/README.md#unhandled-rejections-in-test262) covers them.
- 15 pages test something that the specification leaves open, or where we have no fix.
- 8 more pages have a mistake but aren't among the 558. The patch covers them too. See [Outside the 558](#outside-the-558).

Nothing here has been sent to WPT. The scores use the unmodified tests.

## Draft fixes

The patch applies to the pinned WPT revision, `c154e12b61df783fb65da501f1b414c4a35db3bb`. WPT's [BSD license](../harness/LICENSE.wpt) applies.

```sh
git -C <WPT checkout> apply <this repository>/servo/notes/wrong-tests.patch
```

| Page | What is wrong | Rule | Draft fix |
| --- | --- | --- | --- |
| `custom-property-animation-length-percentage-comma-list` and `-space-list` | In the third repeat, the end value is added twice. The second item becomes `calc(25% + 250px)`, and the test expects `calc(25% + 50px)`. | [Web Animations 2](https://drafts.csswg.org/web-animations-2/#effect-accumulation-section) | Correct the number |
| `shape-image-threshold` | It wants percentages rejected. The property accepts them. | [CSS Shapes](https://drafts.csswg.org/css-shapes-1/#shape-image-threshold-property) | Test percentages, as `opacity.html` does |
| `column-count`, `orphans`, `widows` | They want `calc(2 + 3)` back unchanged. Typed OM now simplifies it to `calc(5)`, and the shared helper already allows both. | [Typed OM](https://drafts.css-houdini.org/css-typed-om-1/#create-an-internal-representation) | Use the shared helper |
| `cssStyleValue-cssom` | It wants a computed `background: blue` written out in full. The general rule is to leave out what can be left out. | [CSSOM](https://drafts.csswg.org/cssom-1/#serialize-a-css-value) | Expect `rgb(0, 0, 255)` |
| `background-color-interpolation` | One expected color, `rgba(0, 208, 47, 0.69)`, only appears if opacity is rounded to 8 bits first. Exact arithmetic gives 209 and 46. | [CSS Color](https://drafts.csswg.org/css-color-4/#interpolation) | Sample at 0.85, where both agree |
| `currententrychange-before-popstate-intercept` | It wants `popstate` before the `finished` promise. `intercept-popstate-no-handler.html` wants the opposite, as HTML does. | [HTML](https://html.spec.whatwg.org/multipage/nav-history-apis.html#navigate-event-firing) | Wait for both |
| `starting-style-adjustment` | It uses a `<legend>` outside a `<fieldset>` as an element that always becomes a block. Only a fieldset's own legend does. | [HTML](https://html.spec.whatwg.org/multipage/rendering.html#the-fieldset-and-legend-elements) | Use a float |
| `HTMLLinkElement-load-event` | It wants a style sheet from `document.write()` to be there on the next line. Style sheets load asynchronously and only hold up later scripts. | [HTML](https://html.spec.whatwg.org/multipage/links.html#link-type-stylesheet) | Check in the next script |
| `link-rel-attribute` | It reads a color right after inserting a style sheet link, before the sheet can have loaded. | [HTML](https://html.spec.whatwg.org/multipage/links.html#link-type-stylesheet) | Wait for `load` |
| `marker-005` | In the reference, one marker draws its rectangle twice, so its edges are darker. | [SVG 2](https://svgwg.org/svg2-draft/painting.html#Markers) | Remove the extra one |
| `details-toggle-source` | It clicks exactly on the top edge. With a height of 19px, that lands half a pixel outside. | [WebDriver](https://w3c.github.io/webdriver/#dfn-center-point) | Click 5px lower |
| `audioparam-nominal-range` | Its table lacks `makeupGain`, a newer compressor setting, so a browser that has it fails. | [Web Audio](https://webaudio.github.io/web-audio-api/#dom-dynamicscompressornode-makeupgain) | Add its limits |
| `RTCPeerConnection-generateCertificate` | It wants a 1,024-bit RSA key. Its own comment says that only 2,048 bits are required. | [WebRTC](https://w3c.github.io/webrtc-pc/#dom-rtcpeerconnection-generatecertificate) | Drop 1,024 |
| `hyphens-auto-004` | The references put wide spaces on a line of their own. Spaces at the end of a line hang there instead, as `hyphens-auto-003` expects. | [CSS Text](https://drafts.csswg.org/css-text-3/#white-space-phase-2) | Remove the blank line |
| `first-line-first-letter-pseudo-elements-002` | It wants `::first-line` and `::first-letter` on inline elements. They only work on blocks. | [CSS Pseudo-Elements](https://drafts.csswg.org/css-pseudo-4/#first-text-line) | Leave the inline ones plain |
| `percentage-sizing-of-table-cell-children` | One check wants an input with `height: 100%` to stay as tall as an ordinary input. The row is as tall as its line, 3px more, and the second pass resolves the percentage against that. | [CSS Tables](https://drafts.csswg.org/css-tables-3/#table-cell-content-relayout) | Make the input a block, so that both heights agree |
| `sideways-inline-002` | Its picture, `4color.png`, isn't in WPT, so the page compares broken-image icons. | none needed | Add a picture |
| `text-overflow-with-selection` | The text says that everything is selected, but the reference leaves out the ellipsis. | [CSS Overflow](https://drafts.csswg.org/css-overflow-3/#text-overflow) | Select the ellipsis too |
| `appearance-invalidate-author-styling-001-ref` | It fails if a plain text field looks the same with and without `appearance: none`. No rule says that they must differ. | [CSS UI](https://drafts.csswg.org/css-ui-4/#appearance-switching) | Remove the check |
| `15.9.5.43-0-8`, `-9` and `-10` (test262) | They apply the time zone offset of 1970 to the year -271821. London was on summer time in January 1970, so they fail on a computer set to London time. | [ECMAScript](https://tc39.es/ecma262/#sec-time-zone-offset-strings) | Take the offset near the tested date |
| `controlled-dedicatedworker-postMessage` (service workers) | Its service worker waits for `clients.get()` before it answers the request for a worker's script. That call waits until the worker is ready, which needs the script. | [Service Workers](https://w3c.github.io/ServiceWorker/#clients-get) | Answer first |
| `update-recovery` (service workers) | It wants no `load` event from an `iframe` whose request failed. HTML shows an error page there, and that page loads. | [HTML](https://html.spec.whatwg.org/multipage/document-lifecycle.html#read-ua-inline) | WPT's own: wait for `load` |
| `static-router-mutiple-conditions` | It waits for `load` on a style sheet sent as `text/plain`. In a page with a doctype, that is an `error`. | [HTML](https://html.spec.whatwg.org/multipage/links.html#link-type-stylesheet) | Accept either event |
| `response-consume` | It wants a blob's type in lower case, with `charset=utf-8`. The value of a parameter keeps its case. | [Fetch](https://fetch.spec.whatwg.org/#dom-body-blob) | WPT's own: expect `UTF-8` |
| `client-url-creation-url` | The `iframe` sends its message while it loads, and the page only starts to listen after the load. | [HTML](https://html.spec.whatwg.org/multipage/web-messaging.html#window-post-message-steps) | Send it on `load` |
| `sandbox-empty` (CSP) | The file with the `sandbox` header has the wrong name, so the server never sends it. The frame runs its script, and the test passes only if the `load` event beats the message. | [CSP](https://w3c.github.io/webappsec-csp/#directive-sandbox) | Rename the file |
| `javascript-url-security-check-same-origin-domain` | It looks at the new document when the script's message arrives. The document replaces the old one some time later. | [HTML](https://html.spec.whatwg.org/multipage/browsing-the-web.html#navigate-to-a-javascript:-url) | Wait for `load` too |
| `roles-dynamic-switch` | One check asks for the role of an element that is no longer in the document. WPT's `testdriver` can't point to it and asks for the role of `html` instead. | none needed | Remove that check |
| `pointerevent_touch-action-svg-none-test_touch` | It touches the center of the part of an SVG that is inside the window. The box around the SVG is smaller, so in an 800x600 window the touch lands on that box's scrollbar, which may scroll. | [Pointer Events](https://w3c.github.io/pointerevents/#the-touch-action-css-property) | Touch the center of the box, which the SVG covers |

The rules for `cssStyleValue-cssom`, `text-overflow-with-selection` and `appearance-invalidate-author-styling-001-ref` are less strict than the others, so those fixes are more a matter of judgment.

## Results

Before the patch, a Linux build of the stage failed 30 of the 34 pages. The three test262 pages pass there, because the container uses UTC. They pass with the patch in Node.js under UTC and the time zones of London, Berlin, New York and Tokyo. The original ones fail under London time. The runner didn't pick up `appearance-invalidate-author-styling-001-ref`, and with the patch it is no longer a test.

With the patch, Servo passes 28 of the 30. The other two then fail because of Servo:

- `controlled-dedicatedworker-postMessage`: judging from its code, `clients.get()` answers with `undefined` while the script of a new worker loads. It should wait.
- `response-consume`: the type of a blob made from form data has a space before `boundary`. [Serializing a MIME type](https://mimesniff.spec.whatwg.org/#serialize-a-mime-type) leaves it out.

We ran the same pages in Chrome 159.0.8154.112 and Firefox 164.0a1. For `update-recovery` and `response-consume`, the results of the original test come from WPT's published runs. Changes there:

| Page | Starts to pass | Stops passing |
| --- | --- | --- |
| `custom-property-animation-length-percentage-comma-list` and `-space-list` | Chrome, Firefox | none |
| `shape-image-threshold` | none | Chrome |
| `cssStyleValue-cssom` | Firefox | Chrome |
| `background-color-interpolation` | Firefox | none |
| `currententrychange-before-popstate-intercept` | Chrome, Firefox | none |
| `hyphens-auto-004` | Firefox | Chrome |
| `first-line-first-letter-pseudo-elements-002` | Chrome | Firefox |
| `sideways-inline-002` | Chrome, Firefox | none |
| `text-overflow-with-selection` | none | Firefox |
| `update-recovery` | Chrome, Firefox | none |
| `response-consume` | none | Chrome |
| `client-url-creation-url` | Firefox | none |
| `roles-dynamic-switch` | Chrome | none |

`stroke-color-interpolation` has the same wrong color, and the patch corrects it. Servo fails it for another reason: it doesn't support the property yet.

`controlled-iframe-postMessage` shares its service worker with `controlled-dedicatedworker-postMessage`. Chrome passes it with the patch and fails it without. `sandbox-last-directive-csp` also has a header file with the wrong name. We left it alone, because every browser passes it.

## Outside the 558

Other threads came across these. Some are tentative tests, which the 558 leave out. Safari fails the others.

| Page | What is wrong | Rule | Draft fix |
| --- | --- | --- | --- |
| `RTCEncodedAudioFrame-constructor` and `RTCEncodedVideoFrame-constructor` (tentative) | They edit the text of an offer before `setLocalDescription()`, which has to reject an edited offer. | [WebRTC](https://w3c.github.io/webrtc-pc/#dom-peerconnection-setlocaldescription) | Ask for the header extension with `setHeaderExtensionsToNegotiate()` |
| `SpeechSynthesis-pause-resume` (tentative) | It wants `paused` to change some time after `pause()` returns. Its own comment says that the timing isn't defined. | [Web Speech](https://webaudio.github.io/web-speech-api/#dom-speechsynthesis-pause) | Remove the two checks |
| `pointerevent_touch-action-inherit_parent-none_touch` (Safari fails) | It touches a button that is below an 800x600 window. | none needed | Scroll to the button |
| `embedded_style_media_queries`, `_media_queries_resized`, `_selectors` and `_urls` (WebVTT, Safari fails) | Their caption files have no blank lines. The `STYLE` block is then part of the file's header and must be skipped, but the references show its styles. | [WebVTT](https://w3c.github.io/webvtt/#collect-a-webvtt-block) | Add the blank lines |

Results in the same builds:

- Servo starts to pass `pointerevent_touch-action-inherit_parent-none_touch`.
- We couldn't judge the other seven in Servo on Linux. That build lacks encoded transforms, voices and video playback.
- Chrome still passes all but `SpeechSynthesis-pause-resume`, which needs a voice. Nothing changes in Firefox.

`portrait.tentative` (WebVTT) isn't a mistake. It sizes cues by the shorter side of a video, as [a proposal](https://github.com/w3c/webvtt/issues/529) asks. The specification still says 5% of the height.

## Unclear, or without a fix

| Page | What is unclear |
| --- | --- |
| `anchor-name-in-shadow` | The [rules](https://drafts.csswg.org/css-anchor-position-1/#determining) let a shadow tree find an anchor name on its host. The test forbids it, and so does a note in the same draft. |
| `grid-start-end` | The test wants every number rejected. The properties accept whole numbers, but [Typed OM](https://drafts.css-houdini.org/css-typed-om-1/#create-an-internal-representation) doesn't say how those match. Firefox accepts `calc(2 + 3)` too. |
| `ruby-justification-001` | [CSS Ruby](https://drafts.csswg.org/css-ruby-1/#interlinear-inline) divides the extra width of a long annotation over its bases. The reference shows no annotation at all. All three browsers pass. |
| `white-space_pre-line_wrapped` (2 pages) | [WebVTT](https://w3c.github.io/webvtt/#applying-css-properties) balances the lines of a cue. The reference doesn't. |
| `svg-intersection-with-fractional-bounds-2` | It needs positions finer than a sixtieth of a pixel. The specification sets no precision. |
| `002`, WebSockets (3 pages) | It fails unless the browser keeps the old page in memory, which is optional. |
| `open-url-multi-window-4` | Its own comment says that the right result is unclear. |
| `adjoining-float-nested-forced-clearance-002` | CSS 2 doesn't say which margins count for a box placed below a float. |
| `delete-at-*-hidden-select` (2), `merge-span-*` (2) | They expect the markup that Chrome and Safari produce when editing. No finished standard covers it. |

The last two rows come from other notes. We didn't check them again.

## The test is right

These looked wrong at first, but the specification supports them. Servo needs the fix.

- `custom-element-reparenting`: HTML stops an insertion if the element already has a parent.
- `text-decoration-inset-marked-text-gap`: the inset belongs to the element that draws the line, so a nested `span` or a selection doesn't restart it.
- `margin-collapse-038`: `max-height` doesn't stop margins from collapsing in CSS 2. Two fragmentation tests ask for the opposite.
- `list-style-type-string-007`: the reference overflows by 70px, and so does the test.
- `margin-trim/computed-margin-values/block-container-style-change-triggers-layout-block`: its checks agree with each other.
