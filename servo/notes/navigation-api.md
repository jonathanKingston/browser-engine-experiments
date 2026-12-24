# Navigation API: the preference, a review, and what is still missing

Stages 431–439, 469–484, 493–500, 511–512 and 546–551 added the Navigation API. A code review of them listed eight problems and some smaller ones ([#110](https://github.com/jonathanKingston/browser-engine-experiments/issues/110)). This note records which of them later stages had already fixed, what nine pending entries change, and the limits that remain.

## The preference

`navigationpref` puts the whole API behind `dom_navigation_api_enabled`. It is off by default and on with `--enable-experimental-web-platform-features`.

* The WPT runner always passes that option, so WPT results do not change. The 1,189 pages below ran with it on both builds.
* A router that finds `window.navigation` stops using the History API. With the limits below, a page is safer on the History API until they are gone. Other unfinished features of this series, such as Web Animations, are set up the same way.
* To try it alone, pass `--pref dom_navigation_api_enabled=true`.

With the preference off, `window.navigation` and the eight interfaces are not defined. The history code under them still runs, but it only fires events once a page has read `window.navigation`, or once stage 1751 has read it for a document that a same-origin one replaces.

## What the review found

Each row was tried with a small page on a build of the series through stage 1522 and the history entries that became stages 1688 to 1696, and again with the entries. Round four then landed, so the entries were fitted to stage 1756 and the pages and WPT lists ran once more on that pair. The pinned Servo has no Navigation API, so none of this comes from upstream.

| Item | Before | With the entries |
|---|---|---|
| 1. `history.go(-2)` after a reload does nothing once the page has read `navigation` | Already fixed: goes to `#p1` and fires `popstate` (stage 966) | Same |
| 2. `entries()` shows entries that `back()` and `traverseTo()` cannot reach | Already fixed: from B, `canGoBack` is true and `back()` returns to A (stages 639–643) | Same |
| 3. An entry gets a different key in each document | Already fixed at stage 1756: after `location.replace()` from a page that never read `navigation`, `activation.from.key` equals `activation.entry.key`. Stage 1751 reads the entry of every document that a same-origin one replaces, for `pageswap`, and that fixes its key. At stage 1522 they differed | Same. An entry written for this was dropped |
| 4. Two `traverseTo()` calls in a row end on the first | Already fixed: both fulfil and the page ends on the second | Same |
| 5. `activation.from` after a traversal from outside `entries()` | A detached entry | `null`. `activationfrom` |
| 5. The activation is not refreshed when a kept document is shown again | Already fixed: after `history.back()` to a kept page, `navigationType` is `traverse` and `from` is the page left | Same |
| 6. No preference | `window.navigation` is always there | `navigationpref` |
| 7. `form.submit(); location.href = '/x'` depends on `history` having been read | Already fixed: ends on `/x` either way | Same |
| 8. A traversal deferred by a precommit handler frees the queue | Two `history.back()` calls from entry 3 end on entry 2 | End on entry 1. `deferredtraversal` |
| `state` of `navigate()` lost on a new document | `getState()` is `undefined` | The state. `navigatestate` |
| `content="0;"` and `content="0; url="` | `replace`, where `content="0"` gives `reload` | `reload`. `refreshreload` |
| Enter in a text field | `userInitiated` is false | True. `implicitsubmit` |
| Back in the browser, or from another frame | No `navigate` event, and an intercepted navigation stays in `navigation.transition` | The event fires and the older navigation is aborted. `observedtraversals` |
| `traverseTo()` past a discarded frame document | Already fixed: both promises fulfil | Same |
| `navigate('file:…')` refused, `location.href` not ([#117](https://github.com/jonathanKingston/browser-engine-experiments/issues/117)) | A web page opens the file through `location.href` or a link | Refused on every path. `filenavigation` |
| Fragment entries of a discarded top-level document in the embedder's history list | With `session_history_max_length=1`, a page that adds `#1` and `#2` and then loads two more documents is listed as `#2`, `#2`, `#2`, second, third | Listed as the page, `#1`, `#2`, second, third. `historylisturls`. A page cannot see the list, so both builds printed it from a temporary line in the constellation |
| Stage 498 is described as changing navigation errors only | `reportError(new TypeError('boom'))` reports `TypeError: boom` | Same. The README now says the change is shared |
| `stop_delaying_load_events_mode()` missed when a child navigation is aborted | Does not apply: nothing reads the flag. `WindowProxy` only sets it, as in the pinned Servo. The parent's `load` fired on a page that aborts a frame navigation from `beforeunload` | No change |

The pages are short. Two of them:

```html
<!-- Item 8. Add ?plain to leave out the handler. -->
<script>
onload = () => setTimeout(async () => {
  for (const h of ['#1', '#2', '#3']) await navigation.navigate(h).finished;
  navigation.onnavigate = e => {
    if (e.navigationType == 'traverse')
      e.intercept({precommitHandler: () => new Promise(r => setTimeout(r, 200))});
  };
  history.back(); history.back();
  setTimeout(() => console.log(navigation.currentEntry.index, location.hash), 2000);
}, 0);
</script>
```

```html
<!-- Item 3. The first page never reads `navigation` and calls location.replace() with this one. -->
<script>
onload = () => {
  const a = navigation.activation;
  console.log(a.from.key === a.entry.key, a.from.id !== a.entry.id);
};
</script>
```

Further pages cover a deferred traversal whose handler rejects or is replaced by another navigation, state that is empty, `null`, `0`, an empty string, a megabyte long or nested, a key that survives `replaceState()` in a document that never read `navigation`, a frame that the parent's `history.back()` moves, and both new `compat_*` preferences turned off.

## WPT

1,189 pages ran on both builds on Linux x86_64: `/navigation-api/`, `/html/browsers/history/`, `/html/browsers/browsing-the-web/`, `/navigation-timing/`, the `meta` element and form submission. At stage 1756 the build before passed 1,018 pages and the build with the nine entries passed 1,018.

* Gained: `navigation-api/navigation-activation/activation-traverse-not-in-entries.html`, from `activationfrom`.
* Seven pages vary on both builds, and the saved comparison leaves them out. It has 1,182 pages: 1,016 passed before and 1,017 after.
  * `html/browsers/history/the-history-interface/001.html` never reads `navigation`. At stage 1522, in 33 runs of the page alone, it passed all 40 assertions 20 times before and 17 times after, 39 of them 8 and 9 times, and 36 of them 5 and 7 times.
  * At stage 1522, in ten runs each, `navigation-unload-same-origin-fragment.html` passed 6 times before and 5 after, `unloading-documents/005.html` timed out 5 times before and 6 after, and `embedded-svg-document-fragment-does-not-scroll-parent.tentative.html` passed 1, 2 or 3 of its 3 assertions on both.
  * `location_replace_session_history.html` ends in an error or a timeout on both. `intercept-cross-origin-focus-without-user-activation.html` differed between two runs of the same build.
  * `initial-empty-document/iframe-src-204.html` failed one assertion in the full run of the build before, and passed all seven in eight runs alone on each build.
* The 404 pages of the process check gave the same results with one process and with several, and the tab test gave no wrong answer.

Most of the fixes have no WPT page, which is why the review found them.

## What is still missing

* **Documents dropped for length.** The session history discards a document that is more than `session_history_max_length` steps away, 20 by default. When a traversal loads it again it has one entry with a new key, and no entries after it. With the limit set to 1, going back two documents from the third showed this, before and after these entries. A document discarded for another reason keeps its entries (`restoredentries`).
* **Traversals the document did not start.** The session history has already moved when their `navigate` event fires. The event cannot be cancelled and takes no precommit handler. The specification lets a top-level page cancel a traversal within the document, unless it comes from the browser's buttons and the page has no history-action activation.
* **State with platform objects.** `navigation.navigate(url, {state})` keeps its state on a new document only if the state has no `Blob`, `File` or other object that is stored outside the serialized bytes. It is also dropped when the response comes from another origin than the URL that was asked for.
* **Refresh to the page's own address.** `content="0; url=same-page"` is a `replace`. Chromium reports `reload`.
* **`file:` URLs.** A document in another event loop can navigate a local file to another one, because its own URL is not known there.
* **Trusted clicks.** Implicit submission is user-initiated only for a key press that the embedder delivered. A page that calls `document.execCommand('insertLineBreak')` from such a key press gets the same result.
