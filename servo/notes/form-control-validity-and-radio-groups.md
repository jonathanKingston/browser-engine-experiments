# Form control validity and radio groups

The [issue review](../upstream.md#what-to-speed-up) found that adding controls to a form or radio group took quadratic time. The `formvalidity`, `radiogroups`, `siblingorder`, `defaultbutton` and `firstlegend` patches each remove one cause.

* A form and the nearest fieldset rechecked every control whenever one was added, removed or changed. Forms and fieldsets now keep a set of their invalid controls.
* Each radio button walked the whole tree to find its group. Groups are now indexed by form owner, or tree root without one, and by name.
* A form keeps its controls in tree order. Comparing two siblings could walk past every earlier control. The walk now starts at both siblings and moves outwards.
* A form refreshed the `:default` state of every control on each insertion. It now remembers its default button and refreshes only the controls that can change.
* A fieldset looked through all its children for the first legend on each insertion. An append now looks only at the new children.

The [benchmark](../bench/dom-scaling.html) runs each case at n, 2n and 4n in its own process. The table gives medians of three samples in milliseconds at 4n on a 4-vCPU Linux x86_64 machine. The two Servo builds alternated and use the pinned release settings at optimization level 1, so compare the Servo columns with each other.

| Case | 4n | `iteratorremoval` | `firstlegend` | Chrome |
| --- | ---: | ---: | ---: | ---: |
| `form-radio`: same-name radios in a form | 2,000 | 7,442.7 | 42.1 | 1.8 |
| `form-buttons`: rows with an input and a button | 2,000 | 4,455.7 | 87.2 | 3.9 |
| `form-questions`: fieldsets of five required radios | 400 | 3,202.7 | 56.0 | 2.4 |
| `radio`: same-name radios without a form | 2,000 | 2,948.0 | 45.5 | 0.9 |
| `fieldset`: text inputs in a fieldset | 2,000 | 2,003.5 | 46.0 | 12.1 |
| `form-rows`: text inputs in separate rows | 2,000 | 1,595.5 | 59.4 | 2.1 |
| `form-checkbox`: checkboxes in a form | 2,000 | 1,384.5 | 36.5 | 1.6 |
| `radio-groups`: radios with different names | 2,000 | 1,343.5 | 47.1 | 1.8 |
| `form-text`: text inputs in a form | 2,000 | 1,327.1 | 46.4 | 1.5 |
| `form-append`: inputs appended one at a time | 2,000 | 797.4 | 40.6 | 27.3 |
| `form-required`: required inputs in a form | 2,000 | 86.9 | 45.6 | 1.4 |
| `form-clear`: remove required inputs | 2,000 | 43.8 | 5.0 | 0.4 |
| `text`: text inputs without a form | 2,000 | 42.7 | 44.8 | 0.8 |

With all five patches each case takes about as long per control as text inputs without a form. Before the rebase onto `iteratorremoval`, the same patches also stayed linear up to 8,000 controls. That longer run did not include `form-buttons` or `radio-groups`.

These changes also correct stale states. The [state check](../bench/form-state.html) makes random changes to controls in forms, fieldsets, shadow trees and detached trees. After each step it compares `:valid`, `:invalid`, `:indeterminate` and `valueMissing` with values worked out from the DOM. Across 80 sequences of 150 steps, `iteratorremoval` differed after 6,085 of 12,000 steps and `firstlegend` after none. Chrome differed after 1,476. A third mode adds submit buttons and legends and checks `:default` and `:disabled`. Across 40 sequences, `iteratorremoval` differed after 3,162 of 6,000 steps, `firstlegend` after 453 and Chrome after 343. The remaining mismatches are all in `:default`. A form appends controls to the end of its list while it is outside a document, so it can pick the wrong default button. That ordering is unchanged from upstream.

The [matched pair](../results/focused/firstlegend.json.gz) compares `iteratorremoval` and `firstlegend` on 1,876 pages of form, fieldset, constraint validation, custom element, selector and `moveBefore` tests on Linux x86_64. Four assertions gained a pass: a form-associated custom element case in `ElementInternals-validation.html` and three in `moveBefore-radio-groups.html`. Both pages now pass in full. Two pages lost a pass, and neither loss comes from these stages.

* `multiple-pickers-crash.html` crashed in the WebDriver server. It panics when a page reuses an action source ID with another type, so the result depends on which page ran before it in the same process. Run after each of six other crash tests, both builds panicked twice after the same four and never after the other two.
* One `iframe-document-preserve.window.html` assertion failed with `firstlegend`. It also fails intermittently without these stages.

The five patches were also measured one at a time on the same pages after `mapcontext`, before the rebase. The custom element case passes from the validity stage and the three `moveBefore` cases from the radio group stage. The other changes were intermittent. Among them, `show-picker-disabled-readonly.html` and `show-picker-does-not-focus.html` can error on either build when WebDriver sees the file picker before its next command. Servo’s own suite gave identical results at both ends on all 1,257 pages.
