# Events on elements in inactive documents

`eventactive` follows [the DOM standard](https://dom.spec.whatwg.org/#concept-event-listener-inner-invoke). It skips a listener when the document of the current target, or of the listener's callback, is not fully active. That is so once a frame is removed or has navigated away. Listeners from the page around the frame are skipped too.

`html/semantics/popovers/popover-hide-inactive-document.html` expects the opposite, so four of its eight assertions fail. The page shows a popover in a frame, removes or navigates the frame, and calls `hidePopover()`. It then waits for its own `beforetoggle` listener on the popover to have run. The popover does hide, and the four assertions that call `togglePopover()` pass.

No implementation can pass both this page and the DOM pages. "Element of a removed iframe" in `event-listener-not-fully-active-target.html` has the same setup, and expects the listener not to run. Measured at `hyphensproperty`, on Linux x86_64:

| Page | Unpatched pin | With `eventactive` |
|---|---|---|
| `popover-hide-inactive-document.html` | 8 of 8 | 4 of 8 |
| `event-listener-not-fully-active-target.html` | 4 of 16 | 16 of 16 |
| `event-listener-not-fully-active-navigated.html` | 0 of 3 | 3 of 3 |
| `event-listener-not-fully-active-adopted-node.html` | 3 of 5 | 5 of 5 |

The [saved results](../results/reference.tsv.gz) of the other browsers show the same split. Chrome and Safari pass the last two pages and fail the popover page. Firefox passes the popover page and fails the other three. Ladybird passes the three DOM pages, and its [own copy](https://github.com/LadybirdBrowser/ladybird/blob/55b30e674/Tests/LibWeb/Text/expected/wpt-import/html/semantics/popovers/popover-hide-inactive-document.txt) of the popover page fails the same four assertions as ours.

Leave the popover page failing until WPT or the standard changes. The mismatch has not been reported to WPT.
