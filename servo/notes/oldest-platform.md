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
