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

Seven pages are left out. The sources below come from search results that summarized the linked pages. I couldn't open the pages from the build environment.

| Feature | Pages | Reason | Source |
| --- | ---: | --- | --- |
| Handlers for `unload` | 4 | Chrome has been turning the event off for all pages, and says it wants to remove it. | [Deprecating the unload event](https://developer.chrome.com/docs/web-platform/deprecating-unload) |
| Setting `document.domain` | 2 | Deprecated in Chrome, which planned to turn it off by default. I found no final removal notice. | [document.domain Setting is Deprecated](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/document-domain.md) |
| Synchronous `XMLHttpRequest` in documents | 1 | The specification says it is being removed from the platform. The page tests a tentative policy for blocking it. | [XMLHttpRequest, synchronous flag](https://xhr.spec.whatwg.org/#sync-warning) |
| XSLT | 0 | [Chrome is removing it](https://developer.chrome.com/docs/web-platform/deprecating-xslt), and says Firefox and WebKit plan to as well. No page on the list uses it. The two that mention `xml-stylesheet` load CSS. | |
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

**These numbers were measured on stage 1210.** The entries have since been rebased onto later stages and not measured again, so they have no saved comparison yet. Both builds here use the same Linux setup.

| Pages | Clean series | With the patches | Still failing |
| --- | ---: | ---: | ---: |
| Oldest 200 | 17 | 77 | 123 |
| Oldest 350 | 37 | 128 | 222 |

Some pages already pass on the clean series because later stages fixed them after the scored run.

Every page that still fails, by cause:

| Cause | Oldest 200 | Oldest 350 | Why it stopped here |
| --- | ---: | ---: | --- |
| Needs media playback | 63 | 100 | The scored build has no media backend. |
| Header names and bytes | 3 | 15 | The `http` library rejects control characters and lowercases names. Needs a change there. |
| WebSockets over HTTP/2 | 13 | 14 | #346. |
| Lone surrogates | 6 | 14 | Servo strings are UTF-8, so half a surrogate pair is lost. |
| Navigation and history | 7 | 13 | Needs changes to how navigations start, stop or are replayed. #360 and #343 cover this area. |
| Needs cross-origin isolation | 1 | 10 | `SharedArrayBuffer` waits for opener policy, #335 and #319. |
| Workers and service workers | 0 | 8 | Needs shared worker clients, preloads or cookie clearing. #331 covers part of it. |
| XML parser gaps | 3 | 4 | Needs internal DTD subsets, stricter doctype system identifiers, or character decoding from entities. |
| Reflected attributes | 4 | 4 | #329 and #311. |
| WebRTC | 2 | 4 | Covered by the WebRTC pull requests. |
| Selection inside text fields | 3 | 3 | Expects the page selection to follow a text field. No specification says so. |
| MathML | 0 | 3 | Axis height scaling, and HTML inside `annotation-xml`. |
| Test font | 2 | 2 | The text is now in the right order. The font seems to draw `@` differently next to digits, so the screenshots differ. |
| WebSocket closing on navigation | 2 | 2 | The page reaches a frame that Servo already treats as another origin. Not traced further. |
| `border-image-source` in UTF-16 style sheets | 2 | 2 | The computed value never changes. Not traced further. |
| Web Audio | 1 | 2 | Not looked at in detail. Needs a nodes and rendering pass of its own. |
| `:first-line` in selectors | 2 | 2 | #325. |
| Images from another document | 2 | 2 | The page expects an image loaded in one document to be ready at once in another. The specification allows this but does not ask for it. |
| html/semantics and drag and drop | 0 | 2 | #311 and #356. |
| SVG links | 0 | 2 | A changed `href` on a filter or link does not repaint. |
| Window size features | 0 | 2 | `window.open()` sizes are left to the embedder. |
| Text of a selection | 1 | 1 | `Selection.toString()` joins blocks without a line break. |
| Old event interfaces | 1 | 1 | Needs `CompositionEvent` and `DragEvent` from `createEvent()`. #356 covers the second. |
| Bidi across inline boxes | 1 | 1 | A line break inside an isolated inline box. Belongs with the inline bidi patches in #325 and #311. |
| Discounted above | 1 | 1 | A handler for `unload`. |
| Geolocation | 1 | 1 | Servo has no location provider. |
| Quirks mode table cells | 1 | 1 | Small. A `nowrap` cell with a set width should not get narrower. |
| `:read-write` for editable content | 1 | 1 | Servo does not set the state for `contenteditable`. #311 has the part for inputs. |
| Deleting an index | 0 | 1 | #311 `indexeddelete`. |
| Editing commands | 0 | 1 | `execCommand` in a frame does not remove the element. #362. |
| Policy reports for inline code | 0 | 1 | Needs the column of the script. #350. |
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

**WebSockets over HTTP/2**

- `websockets/Send-binary-blob.any.worker.html?wpt_flags=h2`
- `websockets/Send-paired-surrogates.any.worker.html?wpt_flags=h2`
- `websockets/binary/002.html?wpt_flags=h2`
- `websockets/binary/004.html?wpt_flags=h2`
- `websockets/binary/005.html?wpt_flags=h2`
- `websockets/closing-handshake/003.html?wpt_flags=h2`
- `websockets/constructor/006.html?wpt_flags=h2`
- `websockets/constructor/013.html?wpt_flags=h2`
- `websockets/interfaces/WebSocket/bufferedAmount/bufferedAmount-unicode.html?wpt_flags=h2`
- `websockets/interfaces/WebSocket/events/018.html?wpt_flags=h2`
- `websockets/interfaces/WebSocket/send/012.html?wpt_flags=h2`
- `websockets/unload-a-document/005.html?wpt_flags=h2`
- `websockets/extended-payload-length.html?wpt_flags=h2`
- `websockets/Send-data.worker.html?wpt_flags=h2`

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

**Navigation and history**

- `html/webappapis/dynamic-markup-insertion/document-write/iframe_005.html`
- `navigation-timing/test-navigation-type-backforward.html`
- `xhr/abort-after-stop.window.html`
- `html/browsers/browsing-the-web/navigating-across-documents/007.html`
- `html/browsers/browsing-the-web/unloading-documents/beforeunload-on-history-back.html`
- `html/browsers/browsing-the-web/unloading-documents/beforeunload-on-navigation-of-parent.html`
- `html/browsers/windows/targeting-cross-origin-nested-browsing-contexts.html`
- `html/browsers/browsing-the-web/history-traversal/persisted-user-state-restoration/scroll-restoration-fragment-scrolling-cross-origin.html`
- `html/browsers/browsing-the-web/history-traversal/persisted-user-state-restoration/scroll-restoration-navigation-cross-origin.html`
- `html/semantics/links/links-created-by-a-and-area-elements/htmlanchorelement_noopener.html`
- `navigation-timing/nav2-test-navigation-type-backforward.html`
- `html/browsers/browsing-the-web/navigating-across-documents/source/navigate-child-src-about-blank.html`
- `navigation-timing/nav2-test-document-replaced.html`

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

**Workers and service workers**

- `service-workers/service-worker/clients-matchall-client-types.https.html`
- `service-workers/service-worker/clients-matchall-include-uncontrolled.https.html`
- `service-workers/service-worker/fetch-request-css-images.https.html`
- `performance-timeline/case-sensitivity.any.worker.html`
- `clear-site-data/navigation.https.html`
- `service-workers/service-worker/fetch-csp.https.html`
- `service-workers/service-worker/clients-get-client-types.https.html`
- `service-workers/service-worker/navigation-preload/redirect.https.html`

**XML parser gaps**

- `xhr/responsetext-decoding.htm`
- `dom/nodes/Element-firstElementChild-entity-xhtml.xhtml`
- `dom/nodes/Element-firstElementChild-entity.svg`
- `domparsing/DOMParser-parseFromString-xml-doctype.html`

**Reflected attributes**

- `html/dom/reflection-grouping.html`
- `html/dom/reflection-obsolete.html`
- `html/dom/reflection-tabular.html`
- `html/obsolete/requirements-for-implementations/the-marquee-element-0/marquee-loop.html`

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

**WebSocket closing on navigation**

- `websockets/unload-a-document/005.html?default`
- `websockets/unload-a-document/005.html?wss`

**`border-image-source` in UTF-16 style sheets**

- `html/infrastructure/urls/resolving-urls/query-encoding/utf-16be.html?include=css`
- `html/infrastructure/urls/resolving-urls/query-encoding/utf-16le.html?include=css`

**Web Audio**

- `webaudio/the-audio-api/the-waveshapernode-interface/curve-tests.html`
- `webaudio/the-audio-api/the-iirfilternode-interface/test-iirfilternode.html`

**`:first-line` in selectors**

- `dom/nodes/ParentNode-querySelector-All-xht.xht`
- `dom/nodes/ParentNode-querySelector-All.html`

**Images from another document**

- `quirks/line-height-calculation.html`
- `quirks/table-cell-width-calculation.html`

**html/semantics and drag and drop**

- `fullscreen/api/document-fullscreen-enabled.html`
- `xhr/template-element.html`

**SVG links**

- `svg/linking/reftests/href-a-element-attr-change.html`
- `svg/linking/reftests/href-filter-element.html`

**Window size features**

- `html/browsers/the-window-object/open-close/open-features-non-integer-innerwidth.html`
- `html/browsers/the-window-object/open-close/open-features-non-integer-width.html`

**Text of a selection**

- `old-tests/submission/Microsoft/selection/insertNodeIntoSelection.htm`

**Old event interfaces**

- `dom/events/EventTarget-dispatchEvent.html`

**Bidi across inline boxes**

- `html/semantics/text-level-semantics/the-br-element/br-bidi-in-inline-ancestors.html`

**Discounted above**

- `html/browsers/browsing-the-web/unloading-documents/unload/003.html`

**Geolocation**

- `geolocation/clearWatch_TypeError.https.html`

**Quirks mode table cells**

- `quirks/table-cell-nowrap-minimum-width-calculation.html`

**`:read-write` for editable content**

- `html/semantics/selectors/pseudo-classes/readwrite-readonly.html`

**Deleting an index**

- `dom/collections/HTMLCollection-supported-property-indices.html`

**Editing commands**

- `custom-elements/reactions/Document.html`

**Policy reports for inline code**

- `content-security-policy/securitypolicyviolation/blockeduri-inline.html`

**Contradicts the MIME specification**

- `fetch/api/response/response-consume.html`

**Browsers differ from the specification**

- `shadow-dom/MouseEvent-prototype-offsetX-offsetY.html`

</details>

### Pages next to the changes

The other lists cover the modules that the patches touch. Of their 13,292 pages, 9,804 pass on the clean build and 9,967 with the patches. These got worse:

| Page | What changed | Cause |
| --- | --- | --- |
| `dom/collections/HTMLCollection-supported-property-indices.html` | 1 check | Deleting an index has to fail. `indexeddelete` in #311 does that. |
| `uievents/mouse/offset_and_page_after_dispatch.tentative.html` | 2 checks | They only passed because `offsetX` was wrong in the same way before and after the event. The page asks for something that CSSOM View doesn't say. |
| `uievents/interface/keyboard-accesskey-click-event.html` | 1 check | It only passed because `offsetX` was wrong. A click from the keyboard should have offsets of 0, and Servo gives it the position of the element. |
| `svg/text/reftests/xml-lang-attribute.svg` | Stops passing | It only passed because the clean build draws nothing. SVG text still ignores the language. |

Some other pages differed in one run. Pages with frames and history often vary on the clean build too. `moveBefore-range-iframe-crash.html`, `base-url-javascript-nav.https.window.html` and `print-during-unload.html` still have to be repeated.
