# Text fragments

A link such as `page.html#:~:text=some%20words` scrolls to the words. The [draft specification](https://wicg.github.io/scroll-to-text-fragment/) calls the part after `:~:` the fragment directive. The `fragmentdirective`, `textfragments` and `forceloadattop` stages add this to Servo.

## Where the directive goes

`Document` keeps the directive apart from its URL. `location`, `document.URL`, `hashchange`, the Navigation API, performance entries, requests and service workers all see the URL without it. The session history entry has the whole URL, so a reload or a `replaceState()` that keeps the URL also keeps the directive.

`page.html#:~:text=a` becomes `page.html#`. Its fragment is empty rather than missing, so `hashchange` now also fires for a change between the two. Before, an ordinary link to `#` did not fire it either.

## Who can use a directive

The scroll position tells an observer whether the text is on the page. A match is therefore only looked for in `text/html` and `text/plain` documents, and only in these cases:

| Navigation | Allowed when |
|---|---|
| Address bar or WebDriver | Always |
| To the same document | The initiator has the same origin |
| To another document | The user activated it, it is in a top-level page, and either the initiator has the same origin or no other page shares the browsing context group |

A page that a script redirects from without using its activation passes it to the next page. Session history traversal and reload never look for text.

The third row follows the draft. It needs the `noopenergroup` stage, because a `noopener` popup otherwise shares a group with the page that opened it.

The middle row differs. The draft also asks for user activation and a top-level page there. A script of the same origin can already read the text, so it learns nothing new. Other origins never get a search in a document that is already loaded.

`scrolliframeorigin` closes a related gap. A match in a cross-origin frame used to move the page around it too, as did `scrollIntoView()`.

## Finding the text

The text of the page is flattened once, in flat tree order, with white space collapsed and case folded. Each directive then searches that text. Contents of closed `details` and `hidden=until-found` take part, and a match opens them. Closed `details` contents have no style, so their style is resolved for the search.

Only the first 16 different valid directives of a URL are looked for, because each one can take a search of the whole page. Chromium has the same limit behind a feature flag. No limit turned up in WebKit or in the part of Gecko that was checked. On a page with 60,000 paragraphs, one directive that does not match took about 0.09 seconds and 16 or more took 0.15, in a build with `opt-level=1`.

## Differences from the draft

The rule for the same document is one of three deliberate differences. The other two are that a term can contain a `-`, and that a match opens the hidden ancestors of its start. [The list of differences](specification-differences.md) has the reasons and the preference that turns each one off.

## What is missing

- There is no `::target-text` styling. It can use the painting of the `highlightpaint` stage.
- Matching ignores case but not accents.
- A navigation that a `navigate` listener intercepts only scrolls to the ordinary fragment.
- A match across several blocks does not open the hidden ancestors of its end.
- After a reload the matching text is not the `:target` either. The draft only stops the scroll.

## Borrowed entries

`hiddenuntilfound` and `skippedfocus` come from the content visibility branch, `revealancestors` from the focus branch and `noopenergroup` from the opener policy branch. They are here so this set can be measured alone. When one of those lands first, drop the copy here and measure again.
