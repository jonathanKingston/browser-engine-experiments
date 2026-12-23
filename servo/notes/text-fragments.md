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

The middle row differs. The draft also asks for user activation and a top-level page there. WPT does not: `iframes.sub.html` expects a same-origin page to start a search in a frame without activation. A script of the same origin can already read the text, so it learns nothing new. Other origins never get a search in a document that is already loaded.

`scrolliframeorigin` closes a related gap. A match in a cross-origin frame used to move the page around it too, as did `scrollIntoView()`.

## Finding the text

The text of the page is flattened once, in flat tree order, with white space collapsed and case folded. Each directive then searches that text. Contents of closed `details` and `hidden=until-found` take part, and a match opens them. Closed `details` contents have no style, so their style is resolved for the search.

On a page with 60,000 paragraphs a search took about 0.17 seconds in a build with `opt-level=1`. Each further directive that does not match adds about 0.09 seconds, and there is no limit on their number.

Two details differ from the draft:

- It rejects a term that contains an unescaped `-`. `scroll-to-text-fragment.html` expects `text=inline-horizontal-target` to match, so only a `-` at the end of a prefix or the start of a suffix is special.
- It reveals the hidden ancestors of the target element, which can be above the hidden content, and lists that as an open issue. Here the ancestors of the start of the match are revealed.

## What is missing

- There is no `::target-text` styling. It needs the same painting as custom highlights, which another branch is adding.
- Matching ignores case but not accents.
- A navigation that a `navigate` listener intercepts only scrolls to the ordinary fragment.
- A match across several blocks does not open the hidden ancestors of its end.
- After a reload the matching text is not the `:target` either. The draft only stops the scroll.
- `visualViewport` is not implemented, and five pages in `/scroll-to-text-fragment/` need it.

## Borrowed entries

`hiddenuntilfound` and `skippedfocus` come from the content visibility branch, `revealancestors` from the focus branch and `noopenergroup` from the opener policy branch. They are here so this set can be measured alone. When one of those lands first, drop the copy here and measure again.
