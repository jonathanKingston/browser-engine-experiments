# History and navigation pages that time out

27 pages under `/html/browsers/`, `opening-the-input-stream` and `/navigation-api/` hang in Servo but finish in other browsers. Each one also timed out when run alone on `opaqueorigins`, so none depends on load. The causes were grouped before any patch was written.

| Group | Cause | Pages | Patch |
|---|---|---|---|
| A | A frame, or a popup with an opener, kept its old document, so going back never loaded the page again. The pages wait for that load. | `003`, `004`, `window-open-popup-during-load`, `iframe-navigated-during-container-load`, `same-document-traversal-cross-document-traversal`, both `traverse_the_history_write` pages, `key-id-back-cross-document`, both `no-referrer` pages, both `back-cross-document-event-order` pages | `reloadedframes`, on `restoredentries` |
| A2 | `navigation.back()` rejected with `InvalidStateError` when the target document was gone or its URL was hidden | both `no-referrer` pages, both `back-cross-document-event-order` pages | `hiddenentryurls`, `restoredentries` |
| B | A window, link, form or location could not navigate a window whose document is in another event loop | three `*-samedocument-crosssite` pages, `sourceElement-opaque-origin` | `remotenavigation`; `remotelocation`, which has landed, does it for `Location` |
| C | `pageswap` is never fired | `reentrancy-on-serialize`, `pageswap-initial-navigation`, `pageswap-push-navigation-hidden-document` | `pageevents`, in another batch |
| D | `document.open()` always aborted the document's fetches, even with no navigation to stop | both `abort-refresh-multisecond` pages | `openkeepsfetches` |
| E | A traversal started by one frame fires no `navigate` event in the other frames it changes | `cross-origin-traversal-redirect`, `navigation-traverseTo-navigates-top-and-same-doc-child-and-cross-doc-child` | none |
| F | `embed` and `frame` elements did not load HTML documents | `addEmbed`, `addFrame` | none here; both pass at stage 1504 |
| G | One page each | `grandparent_session_aboutsrcdoc`, `defer-cross-origin` | none |

Only A2 comes from this series. The pinned Servo has no Navigation API, and the stages that add it could not name an entry whose document was discarded. The code behind A to D is the same in the pinned Servo. That comes from reading its source; the pages were not run on an unpatched build.

`historysandbox` is not a cause of any hang. It fixes a problem that `reloadedframes` would expose more often: a sandboxed frame got its real origin back when history loaded its document again. The pinned Servo has the same code.

## Pages that still do not pass

Seven pages still time out at stage 1504:

| Page | Finding |
|---|---|
| `iframe-navigated-during-container-load` | "Back traversal" goes back to a popup whose frame has history entries of its own. Closing that document would remove those entries and shorten `history.length`, so `reloadedframes` keeps it and no load follows. It needs entries for frames that outlive their document. |
| `cross-origin-traversal-redirect` | Group E. The parent calls `history.back()` and waits for `navigate` in the frame. Only the document that starts a traversal gets the event. |
| `reentrancy-on-serialize` | Group C. It passed with an earlier patch here that fired `pageswap`. That patch was dropped because `pageevents` adds the same event and more. |
| `pageswap-initial-navigation` | Group C. Even with `pageswap`, the page ends the test in `pagehide`, which Servo does not fire on the initial `about:blank` because the page was never shown. `blankpagehide` has landed and changes that. |
| `pageswap-push-navigation-hidden-document` | Group C. It also waits for the WebDriver command that minimizes a window. |
| `defer-cross-origin` | Needs `deferPageSwap()`, a tentative API. Without it the `navigate` listener stops at an assertion. |
| `grandparent_session_aboutsrcdoc` | The first message from the grandchild arrives before the child has finished loading. Changing the frame's `src` at that point replaces its history entry, so `history.back()` has no entry of the frame to return to. With a delay before the change, the frame goes back and loads its `srcdoc` again. |

Three finish and fail:

| Page | Finding |
|---|---|
| both `back-cross-document-event-order` pages | They expect the frame's `load` before `pageshow` in its window. Servo fires `pageshow` first, in the order of its numbered comments from the HTML specification (steps 9.11 and 9.12). |
| `navigation-traverseTo-navigates-top-and-same-doc-child-and-cross-doc-child` | Group E. It counts one `navigate` event where three are expected. |

## Checks

The six patches share one pair, `svgcsstransform` (stage 1504) against `remotenavigation`. It ran on Linux with four processes over 1,793 URLs: the 27 pages, plus history, navigation, iframe, link, form, text fragment, sandbox, `document.open()` and service worker pages as controls. 44 assertions newly pass and two newly fail. The WebTransport server was off for both runs because the machine has no IPv6.

Both losses also happen without the patches. `the-history-interface/001.html` failed in three of nine more runs without them and four of nine with them. `focus-reset/autofocus.html?delayed-checkpoint` failed in two of nine without them and none of nine with them.

The changed pages ran three more times on each build. 38 of the 44 gains passed in every run with the patches and in none without. The other six also pass at times without them. They are in `iframe-src-204`, `window-open-popup`, `same-document-traversal-cross-document-traversal`, `unload/004` and `iframe-loading-lazy-nav-location-replace-set-src`.

`fetch-event.https.html` gains its seven assertions about history navigation with these patches. The assertions that `client-navigate` and `windowclient-navigate` pass are the same with and without the patches.

Earlier drafts did lose passes, and each loss led to a fix in the patches:

- Popups opened with `noopener` were loaded again, which broke 18 back-forward cache pages. The constellation recorded an opener for them.
- A navigation in a frame could replace a traversal that was still loading.
- An `about:blank` frame lost its `history.state` and `Navigation` state when it was loaded again after a cross-origin page. Its origin was compared with that of its URL, which has none. The constellation now also keeps the `Navigation` key, ID and state of a discarded document.
- A sandboxed frame that is not allowed to navigate another window has to get a `SecurityError`, not a silent refusal.

## Limits

- A document that is loaded again gets its history state back, but not its form values. The scroll position of the entry that was current is not kept either.
- Platform objects in `history.state`, such as a `Blob`, are lost when the document is loaded again.
- After going back from a cross-origin document, `navigation.entries()` lists only the current entry of a document that is loaded again. That entry keeps its key, ID and state.
- After a response without a document (204, 205 or a download), `document.open()` still aborts fetches, as it did before.

## Patches that landed first

- `noopenergroup` and `frameunload` landed with the `noopener` field and an argument to `unload_document` that `reloadedframes` also needed. It now uses them.
- `replacedentry` keeps the older entries of a document whose current entry is replaced. With `restoredentries`, those entries also keep their history state, `Navigation` state and keys.
- `remotelocation` navigates a window in another event loop through its `Location`. `remotenavigation` sends its message for `window.open()`, links and forms too. Its preference, `compat_sandboxed_parent_navigation_enabled`, applies to all of them.

## Two more pages

`unload/006` was reported as a further history timeout. It passes with these patches.

`prompt/004` was reported too, and still times out. Both loads in its frame replace the entry, so the frame has nothing to go back to, and `history.go(-1)` takes the test page itself back to the page the WPT runner loaded first. A copy of the test passes when it is the first page in the window and hangs when another page came before it, with or without these patches.
