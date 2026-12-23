# Focus indication

Upstream leaves the `focusVisible` option of `focus()` unimplemented. The `focusvisible` stage adds it with the rule that [Ladybird adopted](https://github.com/LadybirdBrowser/ladybird/commit/0ccd70cf1e4ab7147e218e085041fa2a3752d573) from the current [HTML specification](https://html.spec.whatwg.org/multipage/interaction.html#dom-focus). The option applies only when the call moves focus. This is an independent implementation. Later script focus without the option still follows the last keyboard or pointer interaction.

The [focused comparison](../results/focused/focusvisible.json.gz) covers 587 URLs across focus, `:focus-visible`, `:focus-within`, shadow DOM focus, inert, dialog, popover and navigation focus tests on Linux x86_64. `focusVisible.html` and `focusVisible-already-focused.html` now pass, with five new passing assertions. Chrome, Safari and Firefox pass both.

The pair also records one lost page, `focus-event-after-switching-iframes.sub.html`, which ended in a WebDriver “No such window” error. The page removes an iframe as soon as a click inside it moves focus, sometimes before the driver has switched back out of that frame. In 120 alternating repeats of each build the error occurred 70 times without the change and 62 times with it. The page does not use the option. `wdparentframe` stopped the error but did not fix the page. `exitpipelineinput` and `wdframefocus` do. See [WebDriver and removed frames](webdriver-removed-frames.md).

The [extra page](../bench/focus-visible.html) checks delegates that already have focus, focus listeners, text inputs, iframes and objects with a child document. It went from 6 to 11 of 11 checks.
