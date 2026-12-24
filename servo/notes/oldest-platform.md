# Oldest shared tests outside CSS

These are the pages outside `css/` that Chrome and Safari both pass and Servo is still expected to fail, ordered by when WPT first had each test. On 23 December 2026 the dashboard's list held 3,881 of them. [The full ranking](oldest-platform.tsv) has one row per page.

```sh
python3 scripts/servo_age.py --wpt .runs/wpt > servo/notes/oldest-platform.tsv
```

## Method

- The date is the earliest author or commit date found by following the file back through WPT's history at the pin. The script follows exact renames. It also follows a move that edited the file, if one deleted file in the same commit had the same distinctive name. A page made by a script, such as `.any.worker.html`, takes the date of the script.
- Within a year, pages that Firefox also passes come first.
- "Claimed" means that a pending entry in an open pull request measured or listed the page as a gain. That covers 1,067 pages at the time of writing. Entries without a comparison or a `urls.txt` claim nothing, so this is a lower bound.

Some dates need care, and the last column of the ranking marks them:

- The 232 test262 pages carry the date of their import into WPT, April 2026. They cover features of very different ages, from basic expressions and `switch` to `Atomics`.
- Large commits brought in whole suites, such as WebVTT in October 2012. The tests are at least that old.
- A test that was rewritten under a new name looks younger than it is.

## Age and area

| First added | Pages | Not claimed by an open PR | Largest unclaimed areas |
| --- | ---: | ---: | --- |
| 2010–12 | 170 | 114 | webvtt 56, html/semantics 20, html/dom 13, dom 7 |
| 2013–14 | 159 | 115 | media-source 30, html/semantics 20, websockets 13, html/browsers 6 |
| 2015–16 | 172 | 142 | encrypted-media 24, html/dom 18, IndexedDB 12, fetch 10 |
| 2017–18 | 575 | 420 | webrtc 51, svg 49, webaudio 40, html/semantics 34, fetch 32, html/rendering 27 |
| 2019–21 | 1,093 | 745 | html/canvas 65, svg 57, html/syntax 54, mediacapture-record 52 |
| 2022–24 | 777 | 579 | speculation-rules 57, svg 54, webcodecs 45, html/canvas 32 |
| 2025–26 | 935 | 699 | test262 124, svg 99, mixed-content 39, html/semantics 34 |

## Discounted as likely to be dropped

Seven pages are left out. I read each source below on 24 December 2026.

| Feature | Pages | Reason | Source |
| --- | ---: | --- | --- |
| Handlers for `unload` | 4 | Chrome 155, from October 2026, no longer fires the event by default. A page has to opt back in. | [Deprecating the unload event](https://developer.chrome.com/docs/web-platform/deprecating-unload) |
| Setting `document.domain` | 2 | Deprecated in Chrome. Its page gives version 106 as a tentative date for turning it off by default, and doesn't say if that happened. This is the weakest case of the three. | [document.domain Setting is Deprecated](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/document-domain.md) |
| Synchronous `XMLHttpRequest` in documents | 1 | The specification says it is being removed from the platform, over many years. The page tests a tentative policy for blocking it. | [XMLHttpRequest, synchronous flag](https://xhr.spec.whatwg.org/#sync-warning) |
| XSLT | 0 | [Chrome planned to turn it off in version 158](https://developer.chrome.com/docs/web-platform/deprecating-xslt), in November 2026, and says Firefox and WebKit plan to remove it as well. No page on the list uses it. The two that mention `xml-stylesheet` load CSS. | |
| Mutation events | 0 | No page on the list uses them. | |

The seven pages:

- `html/browsers/browsing-the-web/navigating-across-documents/navigation-unload-cross-origin.sub.window.html`
- `html/browsers/browsing-the-web/navigating-across-documents/navigation-unload-same-origin.window.html`
- `html/browsers/browsing-the-web/navigating-across-documents/navigation-unload-same-origin-fragment.html`
- `html/browsers/browsing-the-web/unloading-documents/unload/003.html`
- `html/browsers/browsing-the-web/navigating-across-documents/javascript-url-security-check-multi-globals.sub.html`
- `html/browsers/browsing-the-web/navigating-across-documents/javascript-url-security-check-same-origin-domain.sub.html`
- `xhr/xmlhttprequest-sync-default-permissions-policy.tentative.sub.html`

Checked and kept:

- **Pages that only use one of these to test something else.** Six use synchronous requests as a helper, for example.
- **`ScriptProcessorNode`, 5 pages.** It is deprecated, but [a Mozilla engineer wrote](https://lists.w3.org/Archives/Public/public-audio/2023JanMar/0003.html) that it won't be removed because too many pages use it.
- **`marquee`, 4 pages.** It is obsolete, but I found no plan to remove it.
- **`performance.timing`, 10 pages.** It has a replacement, but I found no plan to remove it.
- **Tentative tests, 190 pages, 158 of them unclaimed.** Both browsers pass them, and a tentative name isn't a plan to remove a feature. All but two are from 2018 or later, so they don't affect the oldest groups.

## Outcomes

The patches from `webkitgradientline` to `navigationconnection` in `servo/pending` work through the oldest unclaimed pages, in order of age. The last one, `navigationconnection`, ends the batch.

These numbers were measured on 24 December 2026 at stage 1756, `topanchormode`, and at the last entry of the batch, `navigationconnection`. Both builds use the same Linux setup. Some of the WebSocket pages over HTTP/2 vary between runs.

| Pages | Clean series | With the patches | Still failing |
| --- | ---: | ---: | ---: |
| Oldest 200 | 35 | 93 | 107 |
| Oldest 350 | 69 | 158 | 192 |

Some pages already pass on the clean series because later stages fixed them after the scored run.

Every page that still fails, by cause:

| Cause | Oldest 200 | Oldest 350 | Why it stopped here |
| --- | ---: | ---: | --- |
| Needs media playback | 63 | 100 | The scored build has no media backend. |
| Header names and bytes | 3 | 15 | The `http` library rejects control characters and lowercases names. Needs a change there. |
| Lone surrogates | 6 | 14 | Servo strings are UTF-8, so half a surrogate pair is lost. |
| Needs cross-origin isolation | 1 | 10 | `SharedArrayBuffer` waits for opener policy, #335 and #319. |
| Navigation and history | 5 | 8 | Needs changes to how navigations start, stop or are replayed. #360 and #343 cover this area. |
| WebSockets over HTTP/2 | 6 | 6 | These work since `websocketh2`, but WPT’s HTTP/2 server never lets a client send more than 65 KB on a connection. Pages that run after that hang, and which ones do changes between runs. See `websocket-http2.md`. |
| XML parser gaps | 3 | 4 | Needs internal DTD subsets, stricter doctype system identifiers, or character decoding from entities. |
| WebRTC | 2 | 4 | Covered by the WebRTC pull requests. |
| Selection inside text fields | 3 | 3 | Expects the page selection to follow a text field. No specification says so. |
| MathML | 0 | 3 | Axis height scaling, and HTML inside `annotation-xml`. |
| Test font | 2 | 2 | The text is now in the right order. The font seems to draw `@` differently next to digits, so the screenshots differ. |
| `border-image-source` in UTF-16 style sheets | 2 | 2 | The computed value never changes. Not traced further. |
| Web Audio | 1 | 2 | Not looked at in detail. Needs a nodes and rendering pass of its own. |
| Images from another document | 2 | 2 | The page expects an image loaded in one document to be ready at once in another. The specification allows this but does not ask for it. |
| SVG links | 0 | 2 | A changed `href` on a filter or link does not repaint. |
| Window size features | 0 | 2 | `window.open()` sizes are left to the embedder. |
| Old event interfaces | 1 | 1 | Needs `CompositionEvent` and `DragEvent` from `createEvent()`. #356 covers the second. |
| Bidi across inline boxes | 1 | 1 | A line break inside an isolated inline box. Belongs with the inline bidi patches in #325 and #311. |
| Frame scripts can miss the load event | 1 | 1 | Varies on both builds, and did at stages 1299 and 1504 too. The `load` event of the page sometimes comes before the script that the page wrote into its frame has run. |
| Reflected attributes | 1 | 1 | #329 and #311. |
| Discounted above | 1 | 1 | A handler for `unload`. |
| Geolocation | 1 | 1 | Servo has no location provider. |
| Quirks mode table cells | 1 | 1 | Small. A `nowrap` cell with a set width should not get narrower. |
| `:read-write` for editable content | 1 | 1 | Servo does not set the state for `contenteditable`. #311 has the part for inputs. |
| Editing commands | 0 | 1 | `execCommand` in a frame does not remove the element. #362. |
| Policy reports for inline code | 0 | 1 | Needs the column of the script. #350. |
| Workers and service workers | 0 | 1 | Needs shared worker clients, preloads or cookie clearing. #331 covers part of it. |
| Contradicts the MIME specification | 0 | 1 | Expects parameters in an order the specification does not give. |
| Browsers differ from the specification | 0 | 1 | Browsers round and offset in a way the specification does not describe. |

<details>
<summary>The pages in each group</summary>

**Needs media playback**

- `html/semantics/embedded-content/media-elements/event_canplay.html`
- `html/semantics/embedded-content/media-elements/event_canplaythrough.html`
- `html/semantics/embedded-content/media-elements/event_loadeddata.html`
- `html/semantics/embedded-content/media-elements/event_loadedmetadata.html`
- `html/semantics/embedded-content/media-elements/event_order_canplay_canplaythrough.html`
- `html/semantics/embedded-content/media-elements/event_order_loadedmetadata_loadeddata.html`
- `html/semantics/embedded-content/media-elements/event_order_loadstart_progress.html`
- `html/semantics/embedded-content/media-elements/event_progress.html`
- `html/semantics/embedded-content/media-elements/readyState_during_canplay.html`
- `html/semantics/embedded-content/media-elements/readyState_during_canplaythrough.html`
- `html/semantics/embedded-content/media-elements/readyState_during_loadeddata.html`
- `html/semantics/embedded-content/media-elements/readyState_during_loadedmetadata.html`
- `html/semantics/embedded-content/media-elements/audio_loop_base.html`
- `html/semantics/embedded-content/media-elements/event_canplay_noautoplay.html`
- `html/semantics/embedded-content/media-elements/event_canplaythrough_noautoplay.html`
- `html/semantics/embedded-content/media-elements/event_loadeddata_noautoplay.html`
- `html/semantics/embedded-content/media-elements/event_loadedmetadata_noautoplay.html`
- `html/semantics/embedded-content/media-elements/event_playing_noautoplay.html`
- `html/semantics/embedded-content/media-elements/event_progress_noautoplay.html`
- `html/semantics/embedded-content/media-elements/event_timeupdate_noautoplay.html`
- `html/semantics/embedded-content/media-elements/loading-the-media-resource/load-events-networkState.html`
- `html/semantics/embedded-content/media-elements/error-codes/error.html`
- `html/semantics/embedded-content/media-elements/loading-the-media-resource/load-removes-queued-error-event.html`
- `html/semantics/embedded-content/media-elements/offsets-into-the-media-resource/currentTime.html`
- `html/semantics/embedded-content/media-elements/playing-the-media-resource/pause-move-to-other-document.html`
- `html/semantics/embedded-content/media-elements/playing-the-media-resource/pause-move-within-document.html`
- `html/semantics/embedded-content/media-elements/playing-the-media-resource/pause-remove-from-document.html`
- `html/semantics/embedded-content/media-elements/seeking/seek-to-currentTime.html`
- `html/semantics/embedded-content/media-elements/seeking/seek-to-negative-time.htm`
- `media-source/mediasource-addsourcebuffer.html`
- `media-source/mediasource-appendwindow.html`
- `media-source/mediasource-closed.html`
- `media-source/mediasource-config-change-mp4-a-bitrate.html`
- `media-source/mediasource-config-change-mp4-av-audio-bitrate.html`
- `media-source/mediasource-config-change-mp4-av-framesize.html`
- `media-source/mediasource-config-change-mp4-av-video-bitrate.html`
- `media-source/mediasource-config-change-mp4-v-bitrate.html`
- `media-source/mediasource-config-change-mp4-v-framerate.html`
- `media-source/mediasource-config-change-mp4-v-framesize.html`
- `media-source/mediasource-config-change-webm-a-bitrate.html`
- `media-source/mediasource-config-change-webm-av-audio-bitrate.html`
- `media-source/mediasource-config-change-webm-av-framesize.html`
- `media-source/mediasource-config-change-webm-av-video-bitrate.html`
- `media-source/mediasource-config-change-webm-v-bitrate.html`
- `media-source/mediasource-config-change-webm-v-framerate.html`
- `media-source/mediasource-config-change-webm-v-framesize.html`
- `media-source/mediasource-endofstream-invaliderror.html`
- `media-source/mediasource-multiple-attach.html`
- `media-source/mediasource-play-then-seek-back.html`
- `media-source/mediasource-play.html`
- `media-source/mediasource-redundant-seek.html`
- `media-source/mediasource-seek-beyond-duration.html`
- `media-source/mediasource-seek-during-pending-seek.html`
- `media-source/URL-createObjectURL.html`
- `media-source/mediasource-duration-boundaryconditions.html`
- `media-source/mediasource-removesourcebuffer.html`
- `media-source/mediasource-timestamp-offset.html`
- `content-security-policy/media-src/media-src-7_1.html`
- `content-security-policy/media-src/media-src-7_1_2.sub.html`
- `content-security-policy/media-src/media-src-7_2.html`
- `content-security-policy/media-src/media-src-7_2_2.sub.html`
- `media-source/mediasource-duration.html`
- `media-source/mediasource-getvideoplaybackquality.html`
- `content-security-policy/media-src/media-src-redir-bug.sub.html`
- `service-workers/service-worker/fetch-request-redirect.https.html`
- `media-source/mediasource-attach-stops-delaying-load-event.html`
- `mediacapture-streams/MediaStreamTrack-MediaElement-disabled-audio-is-silence.https.html`
- `media-source/mediasource-liveseekable.html`
- `media-source/mediasource-seekable.html`
- `encrypted-media/clearkey-check-initdata-type.https.html`
- `encrypted-media/clearkey-events.https.html`
- `encrypted-media/clearkey-keystatuses-multiple-sessions.https.html`
- `encrypted-media/clearkey-not-callable-after-createsession.https.html`
- `encrypted-media/drm-check-initdata-type.https.html`
- `encrypted-media/clearkey-keystatuses.https.html`
- `encrypted-media/drm-mp4-playback-destroy-persistent-license.https.html`
- `encrypted-media/drm-mp4-playback-persistent-license-events.https.html`
- `encrypted-media/drm-mp4-playback-persistent-license.https.html`
- `encrypted-media/drm-mp4-playback-retrieve-destroy-persistent-license.https.html`
- `encrypted-media/drm-mp4-playback-retrieve-persistent-license.https.html`
- `encrypted-media/clearkey-invalid-license.https.html`
- `encrypted-media/clearkey-update-non-ascii-input.https.html`
- `encrypted-media/clearkey-mp4-reset-src-after-setmediakeys.https.html`
- `encrypted-media/clearkey-mp4-playback-temporary-clear-encrypted.https.html`
- `encrypted-media/clearkey-mp4-playback-temporary-encrypted-clear.https.html`
- `encrypted-media/clearkey-mp4-setmediakeys-at-same-time.https.html`
- `encrypted-media/clearkey-mp4-setmediakeys-multiple-times-with-different-mediakeys.https.html`
- `encrypted-media/clearkey-mp4-setmediakeys-multiple-times-with-the-same-mediakeys.https.html`
- `encrypted-media/clearkey-mp4-setmediakeys.https.html`
- `encrypted-media/drm-mp4-setmediakeys-again-after-playback.https.html`
- `encrypted-media/clearkey-mp4-syntax-mediakeysession.https.html`
- `encrypted-media/clearkey-mp4-syntax-mediakeysystemaccess.https.html`
- `media-source/mediasource-sourcebuffer-mode-timestamps.html`
- `media-source/mediasource-addsourcebuffer-mode.html`
- `media-source/mediasource-detach.html`
- `encrypted-media/clearkey-mp4-setmediakeys-to-multiple-video-elements.https.html`
- `media-capabilities/idlharness.any.html`
- `media-capabilities/idlharness.any.worker.html`
- `content-security-policy/media-src/media-src-7_3.sub.html`
- `content-security-policy/media-src/media-src-blocked.sub.html`

**Header names and bytes**

- `xhr/setrequestheader-header-forbidden.htm`
- `xhr/setrequestheader-open-setrequestheader.htm`
- `fetch/nosniff/parsing-nosniff.window.html`
- `fetch/api/headers/headers-normalize.any.html`
- `fetch/api/headers/headers-normalize.any.serviceworker.html`
- `fetch/api/headers/headers-normalize.any.sharedworker.html`
- `fetch/api/headers/headers-normalize.any.worker.html`
- `fetch/api/headers/header-values-normalize.any.html`
- `fetch/api/headers/header-values-normalize.any.serviceworker.html`
- `fetch/api/headers/header-values-normalize.any.sharedworker.html`
- `fetch/api/headers/header-values-normalize.any.worker.html`
- `fetch/api/headers/header-values.any.html`
- `fetch/api/headers/header-values.any.serviceworker.html`
- `fetch/api/headers/header-values.any.sharedworker.html`
- `fetch/api/headers/header-values.any.worker.html`

**Lone surrogates**

- `webstorage/storage_setitem.window.html`
- `dom/nodes/CharacterData-surrogates.html`
- `IndexedDB/idbtransaction_objectStoreNames.any.html`
- `IndexedDB/idbtransaction_objectStoreNames.any.serviceworker.html`
- `IndexedDB/idbtransaction_objectStoreNames.any.sharedworker.html`
- `IndexedDB/idbtransaction_objectStoreNames.any.worker.html`
- `IndexedDB/idbindex-rename.any.html`
- `IndexedDB/idbindex-rename.any.serviceworker.html`
- `IndexedDB/idbindex-rename.any.sharedworker.html`
- `IndexedDB/idbindex-rename.any.worker.html`
- `IndexedDB/idbobjectstore-rename-store.any.html`
- `IndexedDB/idbobjectstore-rename-store.any.serviceworker.html`
- `IndexedDB/idbobjectstore-rename-store.any.sharedworker.html`
- `IndexedDB/idbobjectstore-rename-store.any.worker.html`

**Needs cross-origin isolation**

- `workers/semantics/structured-clone/dedicated.html`
- `hr-time/timing-attack.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/identity-not-preserved.https.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/nested-worker-success.https.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/no-transferring.https.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/serialization-via-history.https.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/serialization-via-notifications-api.any.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/serialization-via-notifications-api.any.worker.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/window-messagechannel-success.https.html`
- `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/window-simple-success.https.html`

**Navigation and history**

- `xhr/abort-after-stop.window.html`
- `html/browsers/browsing-the-web/navigating-across-documents/007.html`
- `html/browsers/browsing-the-web/unloading-documents/beforeunload-on-history-back.html`
- `html/browsers/browsing-the-web/unloading-documents/beforeunload-on-navigation-of-parent.html`
- `html/browsers/windows/targeting-cross-origin-nested-browsing-contexts.html`
- `html/browsers/browsing-the-web/history-traversal/persisted-user-state-restoration/scroll-restoration-fragment-scrolling-cross-origin.html`
- `html/semantics/links/links-created-by-a-and-area-elements/htmlanchorelement_noopener.html`
- `html/browsers/browsing-the-web/navigating-across-documents/source/navigate-child-src-about-blank.html`

**WebSockets over HTTP/2**

- `websockets/binary/002.html?wpt_flags=h2`
- `websockets/binary/004.html?wpt_flags=h2`
- `websockets/closing-handshake/003.html?wpt_flags=h2`
- `websockets/interfaces/WebSocket/bufferedAmount/bufferedAmount-unicode.html?wpt_flags=h2`
- `websockets/unload-a-document/005.html?wpt_flags=h2`
- `websockets/extended-payload-length.html?wpt_flags=h2`

**XML parser gaps**

- `xhr/responsetext-decoding.htm`
- `dom/nodes/Element-firstElementChild-entity-xhtml.xhtml`
- `dom/nodes/Element-firstElementChild-entity.svg`
- `domparsing/DOMParser-parseFromString-xml-doctype.html`

**WebRTC**

- `webrtc/simplecall.https.html`
- `webrtc/no-media-call.html`
- `webrtc/RTCPeerConnection-iceGatheringState.html?interop-2026`
- `webrtc/RTCPeerConnection-createDataChannel.html?rest`

**Selection inside text fields**

- `old-tests/submission/Microsoft/selection/select.htm`
- `old-tests/submission/Microsoft/selection/selectionStartEnd.htm`
- `old-tests/submission/Microsoft/selection/setSelectionRange.htm`

**MathML**

- `mathml/relations/html5-tree/required-extensions-2.html`
- `mathml/presentation-markup/tables/table-axis-height.html`
- `mathml/relations/html5-tree/integration-point-1.html`

**Test font**

- `html/dom/elements/global-attributes/dir_auto-textarea-mixed.html`
- `html/dom/elements/global-attributes/dir_auto-textarea-script-mixed.html`

**`border-image-source` in UTF-16 style sheets**

- `html/infrastructure/urls/resolving-urls/query-encoding/utf-16be.html?include=css`
- `html/infrastructure/urls/resolving-urls/query-encoding/utf-16le.html?include=css`

**Web Audio**

- `webaudio/the-audio-api/the-waveshapernode-interface/curve-tests.html`
- `webaudio/the-audio-api/the-iirfilternode-interface/test-iirfilternode.html`

**Images from another document**

- `quirks/line-height-calculation.html`
- `quirks/table-cell-width-calculation.html`

**SVG links**

- `svg/linking/reftests/href-a-element-attr-change.html`
- `svg/linking/reftests/href-filter-element.html`

**Window size features**

- `html/browsers/the-window-object/open-close/open-features-non-integer-innerwidth.html`
- `html/browsers/the-window-object/open-close/open-features-non-integer-width.html`

**Old event interfaces**

- `dom/events/EventTarget-dispatchEvent.html`

**Bidi across inline boxes**

- `html/semantics/text-level-semantics/the-br-element/br-bidi-in-inline-ancestors.html`

**Frame scripts can miss the load event**

- `html/webappapis/dynamic-markup-insertion/document-write/iframe_005.html`

**Reflected attributes**

- `html/obsolete/requirements-for-implementations/the-marquee-element-0/marquee-loop.html`

**Discounted above**

- `html/browsers/browsing-the-web/unloading-documents/unload/003.html`

**Geolocation**

- `geolocation/clearWatch_TypeError.https.html`

**Quirks mode table cells**

- `quirks/table-cell-nowrap-minimum-width-calculation.html`

**`:read-write` for editable content**

- `html/semantics/selectors/pseudo-classes/readwrite-readonly.html`

**Editing commands**

- `custom-elements/reactions/Document.html`

**Policy reports for inline code**

- `content-security-policy/securitypolicyviolation/blockeduri-inline.html`

**Workers and service workers**

- `clear-site-data/navigation.https.html`

**Contradicts the MIME specification**

- `fetch/api/response/response-consume.html`

**Browsers differ from the specification**

- `shadow-dom/MouseEvent-prototype-offsetX-offsetY.html`

</details>

### Pages next to the changes

The other lists cover the modules that the patches touch. Of their 13,159 pages, 10,280 pass on the clean build and 10,376 with the patches. These got worse:

| Page | What changed | Cause |
| --- | --- | --- |
| `svg/text/reftests/xml-lang-attribute.svg` | Stops passing | It only passed because the clean build draws nothing. SVG text still ignores the language. |
| `uievents/mouse/offset_and_page_after_dispatch.tentative.html` | 2 checks | They only passed because `offsetX` was wrong in the same way before and after the event. The page asks for something that CSSOM View doesn't say. |
| `pointerevents/pointerlock/pointerevent_movementxy_with_pointerlock.html` | Fails later | It gets past its first check now, and then needs `requestPointerLock()`, which Servo doesn't have. |
| `svg/linking/reftests/href-use-element.html` | Stops passing | It only passed because the page and its reference were both blank. The page draws now. The reference uses `xlink:href`, which Servo doesn't follow for `<use>` in inline SVG. |

The other pages that got worse in one run gave the same results on both builds in at least five repeats, or varied on both. `html/browsers/browsing-the-web/history-traversal/pagereveal/order-in-new-document-navigation-iframe.html` depends on how busy the machine is, not on the patches. With every core busy it failed 50 of 60 runs with them and 53 of 60 without. On its own it failed 0 and 1 of 45. A frame sometimes renders before its `pageshow` event.

`test-navigation-type-reload.html` and `domxpath/fn-lang.html` only look worse because their checks get other names now. The WebSocket pages over HTTP/2 hang at random on both builds. On an earlier version, 29 of 56 runs timed out without the patches and 31 with them.

### What the page lists missed

Two of the patches were merged with faults that these lists didn't show, because I chose the pages by folder:

- `xmlserialization` stopped `<svg xmlns="http://www.w3.org/2000/svg">` from drawing in HTML pages. 538 files in WPT contain that markup, and only 30 of them were in the lists. 15 pages that passed on the clean build failed, and 2 others timed out. [inline-svg-paint.py](../bench/inline-svg-paint.py) now checks the pixels for ten ways to set the attribute.
- `xmldeclaration` rejected a string with a byte order mark before the XML declaration. `xml/xml-bom.html` lost 2 checks.

Both are fixed in their entries. These runs then chose pages by the markup or API that the patches touch:

| Pages | Clean series | With the patches |
| --- | ---: | ---: |
| 611 with this markup in the page or its reference, or in `xml/` and `domparsing/` | 321 | 331 |
| 12,221 others, 9,381 of them parsed as XML or compared with a page that is | 10,376 | 10,380 |
