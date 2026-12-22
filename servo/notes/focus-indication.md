# Focus indication

Upstream leaves the `focusVisible` option of `focus()` unimplemented. Stage 825 adds it with the rule that [Ladybird adopted](https://github.com/LadybirdBrowser/ladybird/commit/0ccd70cf1e4ab7147e218e085041fa2a3752d573) from the current [HTML specification](https://html.spec.whatwg.org/multipage/interaction.html#dom-focus). The option applies only when the call moves focus. This is an independent implementation. Later script focus without the option still follows the last keyboard or pointer interaction.

The [focused comparison](../results/focused/focusvisible.json.gz) covers 587 URLs across focus, `:focus-visible`, `:focus-within`, shadow DOM focus, inert, dialog, popover and navigation focus tests on Linux x86_64. `focusVisible.html` and `focusVisible-already-focused.html` now pass, with five new passing assertions. Chrome, Safari and Firefox pass both.

The pair also records one lost page, `focus-event-after-switching-iframes.sub.html`, which ended in a WebDriver “No such window” error. That error is intermittent on both builds. When this change was first measured after stage 566, it hit 3 of 6 repeats without the change and 4 of 6 with it. In a second pair after stage 823 it hit only the build without the change. `activeelement-after-nested-loses-focus.html` was also intermittent after stage 566, failing 2 of 246 repeats without the change and 7 of 246 with it. Neither page uses the option.

The [extra page](../bench/focus-visible.html) checks delegates that already have focus, focus listeners, text inputs and iframes. It went from 5 to 10 of 10 checks. On this host wptrunner reads its revision from the Servo checkout, so both reports had that field replaced with the WPT pin the runner had verified.
