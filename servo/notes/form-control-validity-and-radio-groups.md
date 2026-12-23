# Form control validity and radio groups

The [issue review](../upstream.md#what-to-speed-up) found that adding controls to a form or radio group took quadratic time. The `formvalidity`, `radiogroups`, `siblingorder`, `defaultbutton` and `firstlegend` patches each remove one cause.

* A form and the nearest fieldset rechecked every control whenever one was added, removed or changed. Forms and fieldsets now keep a set of their invalid controls.
* Each radio button walked the whole tree to find its group. Groups are now indexed by form owner, or tree root without one, and by name.
* A form keeps its controls in tree order. Comparing two siblings could walk past every earlier control. The walk now starts at both siblings and moves outwards.
* A form refreshed the `:default` state of every control on each insertion. It now remembers its default button and refreshes only the controls that can change.
* A fieldset looked through all its children for the first legend on each insertion. An append now looks only at the new children.

## Earlier Linux comparison

The original measurements below compare `iteratorremoval` with `firstlegend`. The [benchmark](../bench/dom-scaling.html) runs each case at n, 2n and 4n in its own process. The table gives medians of three samples in milliseconds at 4n on a 4-vCPU Linux x86_64 machine. The two Servo builds alternated and use the pinned release settings at optimization level 1, so compare the Servo columns with each other.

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

These changes also correct stale states. The [state check](../bench/form-state.html) makes random changes to controls in forms, fieldsets, shadow trees and detached trees. After each step it compares `:valid`, `:invalid`, `:indeterminate` and `valueMissing` with values worked out from the DOM. Across 80 sequences of 150 steps, `iteratorremoval` differed after 6,085 of 12,000 steps and `firstlegend` after none. Chrome differed after 1,476. A third mode adds submit buttons and legends and checks `:default` and `:disabled`. Across 40 sequences, `iteratorremoval` differed after 3,162 of 6,000 steps, `firstlegend` after 453 and Chrome after 343. The remaining mismatches at `firstlegend` were all in `:default`. A form outside a document could pick the wrong default button because it appended controls to its list. The later `formorder` change addresses this case.

The [matched pair](../results/batches/iteratorremoval-firstlegend.json.gz) compares `iteratorremoval` and `firstlegend` on 1,876 pages of form, fieldset, constraint validation, custom element, selector and `moveBefore` tests on Linux x86_64. Four assertions gained a pass: a form-associated custom element case in `ElementInternals-validation.html` and three in `moveBefore-radio-groups.html`. Both pages now pass in full. Two pages lost a pass, and neither loss comes from these stages.

* `multiple-pickers-crash.html` crashed in the WebDriver server. That version panicked when a page reused an action source ID with another type, so the result depends on which page ran before it in the same process. Run after each of six other crash tests, both builds panicked twice after the same four and never after the other two.
* One `iframe-document-preserve.window.html` assertion failed with `firstlegend`. It also fails intermittently without these stages.

The five patches were also measured one at a time on the same pages after `mapcontext`, before the rebase. The custom element case passes from the validity stage and the three `moveBefore` cases from the radio group stage. The other changes were intermittent. Among them, `show-picker-disabled-readonly.html` and `show-picker-does-not-focus.html` can error on either build when WebDriver sees the file picker before its next command. Servo’s own suite gave identical results at both ends on all 1,257 pages.

## Form ordering and the macOS comparison

The five insertion changes follow `toggleattribute`. The additional `formorder` change compares controls that share a tree root outside a document. Prepending a row to a detached form places its submit button first and preserves the order of values returned by `FormData`. A parser can still register a control before inserting it into the tree.

The [40 ordering checks](../bench/form-order.html) cover five contexts, including detached fragments and shadow trees. The builds from `toggleattribute` through `firstlegend` passed the same 28 checks. The `formorder` build passed all 40.

Each [benchmark](../bench/dom-scaling.html) case ran in a separate process on macOS arm64. The table gives median times in milliseconds at 500, 1,000 and 2,000 controls or rows. Other tests ran on the same Mac, so small differences can reflect machine load.

| Case | `toggleattribute` before | `firstlegend` after five changes | `formorder` with form ordering |
| --- | ---: | ---: | ---: |
| `form-radio` | 78.7 / 330.8 / 1513.8 | 3.2 / 5.4 / 13.3 | 3.1 / 6.5 / 12.7 |
| `form-buttons` | 54.9 / 217.1 / 937.0 | 5.2 / 9.5 / 19.5 | 4.5 / 10.6 / 19.0 |
| `radio` | 33.5 / 134.3 / 582.8 | 2.8 / 5.3 / 9.4 | 3.1 / 4.5 / 10.7 |
| `fieldset` | 22.0 / 87.2 / 359.4 | 2.6 / 5.7 / 12.1 | 2.4 / 5.3 / 12.7 |
| `form-text` | 21.7 / 81.4 / 315.9 | 2.9 / 6.3 / 13.0 | 2.7 / 5.9 / 12.6 |
| `text` | 3.0 / 5.8 / 11.4 | 2.4 / 6.3 / 12.5 | 3.5 / 6.7 / 11.0 |

In five additional runs per build, the two builds alternated which ran first. At 2,000 controls or rows the medians for stages `firstlegend` and `formorder` were 11.1 and 11.3 ms for `form-text`, 21.1 and 20.3 ms for `form-buttons`, 10.8 and 12.0 ms for `form-radio`, 9.8 and 12.0 ms for `text`.

The following table compares builds on the same 1,876 WPT URLs. The last two rows compare the five insertion changes and all six changes with the same starting build.

| Comparison | Passing URLs | URL gains / losses | Assertion gains / losses |
| --- | ---: | ---: | ---: |
| [`toggleattribute` to `formvalidity`](../results/batches/toggleattribute-formvalidity.json.gz) | 1,189 to 1,189 | +2 / −2 | +23 / −0 |
| [`formvalidity` to `radiogroups`](../results/batches/formvalidity-radiogroups.json.gz) | 1,189 to 1,190 | +3 / −2 | +3 / −22 |
| [`radiogroups` to `siblingorder`](../results/batches/radiogroups-siblingorder.json.gz) | 1,190 to 1,191 | +1 / −0 | +22 / −0 |
| [`siblingorder` to `defaultbutton`](../results/batches/siblingorder-defaultbutton.json.gz) | 1,191 to 1,191 | +1 / −1 | +0 / −22 |
| [`defaultbutton` to `firstlegend`](../results/batches/defaultbutton-firstlegend.json.gz) | 1,191 to 1,189 | +1 / −3 | +22 / −0 |
| [`firstlegend` to `formorder`](../results/batches/firstlegend-formorder.json.gz) | 1,189 to 1,192 | +3 / −0 | +0 / −0 |
| [`toggleattribute` to `firstlegend`](../results/batches/toggleattribute-firstlegend.json.gz) | 1,189 to 1,189 | +3 / −3 | +26 / −0 |
| [`toggleattribute` to `formorder`](../results/batches/toggleattribute-formorder.json.gz) | 1,189 to 1,192 | +3 / −0 | +26 / −0 |

The peer counts compare `toggleattribute` with `formorder` on this selection. Both and either refer to Firefox and Safari.

| Peer passes | Before | After | Gains / losses |
| --- | ---: | ---: | ---: |
| Firefox | 1,130 / 1,376 | 1,133 / 1,376 | +3 / −0 |
| Safari | 1,023 / 1,230 | 1,025 / 1,230 | +2 / −0 |
| Both | 998 / 1,151 | 1,000 / 1,151 | +2 / −0 |
| Either | 1,155 / 1,455 | 1,158 / 1,455 | +3 / −0 |
| Chrome and Safari | 984 / 1,174 | 986 / 1,174 | +2 / −0 |

The complete comparison gained three passing pages and 26 passing assertions. Two changes account for four assertions that stayed green on every later build. The `formvalidity` change corrected the validity of the form and fieldset containing a custom control. The `radiogroups` change corrected three cases where moving a radio button changes group validity.

The other 22 assertions came from `show-picker-does-not-focus.html`. WebDriver saw an unexpected open alert on `toggleattribute`, `radiogroups` and `defaultbutton`. The page passed on the other four builds.

The range page, picker page and shadow hover page all timed out on `firstlegend`. All three passed on both `toggleattribute` and `formorder`. WebDriver returned HTTP 400 before the picker and shadow hover timeouts. The range timeout also appeared on `radiogroups` and `siblingorder`. Its cause remains unclear.

Two select appearance tests changed from a reference mismatch to a timeout after a WebDriver HTTP 400 response. The filterable select test timed out on `radiogroups` and the button after an option timed out on `siblingorder`. Both returned to their original mismatches on the next build.

The nine-page controls ran three times per build. Every run confirmed the validity change on `formvalidity` and the three radio assertions on `radiogroups`. The picker passed all 21 runs. An unexpected open alert interrupted six runs of `show-picker-does-not-focus.html` and 16 runs of `show-picker-disabled-readonly.html`.

The cross-origin iframe preservation page passed 19 of 21 times. A removal check observed zero load events instead of one on one run each of `radiogroups` and `defaultbutton`. Pointer selection passed 18 of 21 times in the same set. One run each on `toggleattribute`, `defaultbutton` and `firstlegend` reported the span as the selection anchor instead of its text node.

In the separate two-page repeats, the range and shadow hover pages each passed all 21 runs. Pointer selection passed 20 of 21, with the same anchor mismatch once on `formorder`. Across the two selections that included pointer selection, both `toggleattribute` and `formorder` passed five times out of six. The reference for a select button after text differed in every run.

The button after an option differed from its reference on all 21 repeats. The filterable select differed 16 times. The remaining five runs timed out after WebDriver returned HTTP 400, twice on `formvalidity` and once each on `defaultbutton`, `firstlegend` and `formorder`.

On each of the four builds in the single-worker comparison, the picker passed alone. When the range page ran first on the same worker, the range page passed and the picker timed out after WebDriver rejected an action sequence with HTTP 400. Neither test crashed.

### Nine form, iframe and picker pages

| Stages | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| `toggleattribute` to `formvalidity` | [1](../results/batches/toggleattribute-formvalidity-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formvalidity-repeat-2.json.gz) | [3](../results/batches/toggleattribute-formvalidity-repeat-3.json.gz) |
| `formvalidity` to `radiogroups` | [1](../results/batches/formvalidity-radiogroups-repeat-1.json.gz) | [2](../results/batches/formvalidity-radiogroups-repeat-2.json.gz) | [3](../results/batches/formvalidity-radiogroups-repeat-3.json.gz) |
| `radiogroups` to `siblingorder` | [1](../results/batches/radiogroups-siblingorder-repeat-1.json.gz) | [2](../results/batches/radiogroups-siblingorder-repeat-2.json.gz) | [3](../results/batches/radiogroups-siblingorder-repeat-3.json.gz) |
| `siblingorder` to `defaultbutton` | [1](../results/batches/siblingorder-defaultbutton-repeat-1.json.gz) | [2](../results/batches/siblingorder-defaultbutton-repeat-2.json.gz) | [3](../results/batches/siblingorder-defaultbutton-repeat-3.json.gz) |
| `defaultbutton` to `firstlegend` | [1](../results/batches/defaultbutton-firstlegend-repeat-1.json.gz) | [2](../results/batches/defaultbutton-firstlegend-repeat-2.json.gz) | [3](../results/batches/defaultbutton-firstlegend-repeat-3.json.gz) |
| `firstlegend` to `formorder` | [1](../results/batches/firstlegend-formorder-repeat-1.json.gz) | [2](../results/batches/firstlegend-formorder-repeat-2.json.gz) | [3](../results/batches/firstlegend-formorder-repeat-3.json.gz) |
| `toggleattribute` to `formorder` | [1](../results/batches/toggleattribute-formorder-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formorder-repeat-2.json.gz) | [3](../results/batches/toggleattribute-formorder-repeat-3.json.gz) |

### The range and shadow hover pages

| Stages | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| `toggleattribute` to `formvalidity` | [1](../results/batches/toggleattribute-formvalidity-formextra-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formvalidity-formextra-repeat-1.json.gz) | [3](../results/batches/toggleattribute-formvalidity-formextra-repeat-1.json.gz) |
| `formvalidity` to `radiogroups` | [1](../results/batches/formvalidity-radiogroups-formextra-repeat-1.json.gz) | [2](../results/batches/formvalidity-radiogroups-formextra-repeat-1.json.gz) | [3](../results/batches/formvalidity-radiogroups-formextra-repeat-1.json.gz) |
| `radiogroups` to `siblingorder` | [1](../results/batches/radiogroups-siblingorder-formextra-repeat-1.json.gz) | [2](../results/batches/radiogroups-siblingorder-formextra-repeat-1.json.gz) | [3](../results/batches/radiogroups-siblingorder-formextra-repeat-1.json.gz) |
| `siblingorder` to `defaultbutton` | [1](../results/batches/siblingorder-defaultbutton-formextra-repeat-1.json.gz) | [2](../results/batches/siblingorder-defaultbutton-formextra-repeat-1.json.gz) | [3](../results/batches/siblingorder-defaultbutton-formextra-repeat-1.json.gz) |
| `defaultbutton` to `firstlegend` | [1](../results/batches/defaultbutton-firstlegend-formextra-repeat-1.json.gz) | [2](../results/batches/defaultbutton-firstlegend-formextra-repeat-1.json.gz) | [3](../results/batches/defaultbutton-firstlegend-formextra-repeat-1.json.gz) |
| `firstlegend` to `formorder` | [1](../results/batches/firstlegend-formorder-formextra-repeat-1.json.gz) | [2](../results/batches/firstlegend-formorder-formextra-repeat-1.json.gz) | [3](../results/batches/firstlegend-formorder-formextra-repeat-1.json.gz) |
| `toggleattribute` to `formorder` | [1](../results/batches/toggleattribute-formorder-formextra-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formorder-formextra-repeat-1.json.gz) | [3](../results/batches/toggleattribute-formorder-formextra-repeat-1.json.gz) |

### Pointer selection and the appearance of a select button after text

| Stages | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| `toggleattribute` to `formvalidity` | [1](../results/batches/toggleattribute-formvalidity-appearance-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formvalidity-appearance-repeat-1.json.gz) | [3](../results/batches/toggleattribute-formvalidity-appearance-repeat-1.json.gz) |
| `formvalidity` to `radiogroups` | [1](../results/batches/formvalidity-radiogroups-appearance-repeat-1.json.gz) | [2](../results/batches/formvalidity-radiogroups-appearance-repeat-1.json.gz) | [3](../results/batches/formvalidity-radiogroups-appearance-repeat-1.json.gz) |
| `radiogroups` to `siblingorder` | [1](../results/batches/radiogroups-siblingorder-appearance-repeat-1.json.gz) | [2](../results/batches/radiogroups-siblingorder-appearance-repeat-1.json.gz) | [3](../results/batches/radiogroups-siblingorder-appearance-repeat-1.json.gz) |
| `siblingorder` to `defaultbutton` | [1](../results/batches/siblingorder-defaultbutton-appearance-repeat-1.json.gz) | [2](../results/batches/siblingorder-defaultbutton-appearance-repeat-1.json.gz) | [3](../results/batches/siblingorder-defaultbutton-appearance-repeat-1.json.gz) |
| `defaultbutton` to `firstlegend` | [1](../results/batches/defaultbutton-firstlegend-appearance-repeat-1.json.gz) | [2](../results/batches/defaultbutton-firstlegend-appearance-repeat-1.json.gz) | [3](../results/batches/defaultbutton-firstlegend-appearance-repeat-1.json.gz) |
| `firstlegend` to `formorder` | [1](../results/batches/firstlegend-formorder-appearance-repeat-1.json.gz) | [2](../results/batches/firstlegend-formorder-appearance-repeat-2.json.gz) | [3](../results/batches/firstlegend-formorder-appearance-repeat-1.json.gz) |
| `toggleattribute` to `formorder` | [1](../results/batches/toggleattribute-formorder-appearance-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formorder-appearance-repeat-2.json.gz) | [3](../results/batches/toggleattribute-formorder-appearance-repeat-1.json.gz) |

### Additional comparisons for `select-appearance-button-after-option.html`, `filterable-select-appearance.tentative.html`

| Stages | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| `toggleattribute` to `formvalidity` | [1](../results/batches/toggleattribute-formvalidity-extra-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formvalidity-extra-repeat-1.json.gz) | [3](../results/batches/toggleattribute-formvalidity-extra-repeat-3.json.gz) |
| `formvalidity` to `radiogroups` | [1](../results/batches/formvalidity-radiogroups-extra-repeat-1.json.gz) | [2](../results/batches/formvalidity-radiogroups-extra-repeat-1.json.gz) | [3](../results/batches/formvalidity-radiogroups-extra-repeat-3.json.gz) |
| `radiogroups` to `siblingorder` | [1](../results/batches/radiogroups-siblingorder-extra-repeat-1.json.gz) | [2](../results/batches/radiogroups-siblingorder-extra-repeat-1.json.gz) | [3](../results/batches/radiogroups-siblingorder-extra-repeat-1.json.gz) |
| `siblingorder` to `defaultbutton` | [1](../results/batches/siblingorder-defaultbutton-extra-repeat-1.json.gz) | [2](../results/batches/siblingorder-defaultbutton-extra-repeat-2.json.gz) | [3](../results/batches/siblingorder-defaultbutton-extra-repeat-2.json.gz) |
| `defaultbutton` to `firstlegend` | [1](../results/batches/defaultbutton-firstlegend-extra-repeat-1.json.gz) | [2](../results/batches/defaultbutton-firstlegend-extra-repeat-2.json.gz) | [3](../results/batches/defaultbutton-firstlegend-extra-repeat-2.json.gz) |
| `firstlegend` to `formorder` | [1](../results/batches/firstlegend-formorder-extra-repeat-1.json.gz) | [2](../results/batches/firstlegend-formorder-extra-repeat-2.json.gz) | [3](../results/batches/firstlegend-formorder-extra-repeat-3.json.gz) |
| `toggleattribute` to `formorder` | [1](../results/batches/toggleattribute-formorder-extra-repeat-1.json.gz) | [2](../results/batches/toggleattribute-formorder-extra-repeat-1.json.gz) | [3](../results/batches/toggleattribute-formorder-extra-repeat-3.json.gz) |

### Picker on one worker

Each entry gives the picker result on the earlier build and then the later build.

| Stages | Picker alone | Picker after the range page |
| --- | --- | --- |
| `toggleattribute` to `formvalidity` | [PASS to PASS](../results/batches/toggleattribute-formvalidity-picker-alone.json.gz) | [TIMEOUT to TIMEOUT](../results/batches/toggleattribute-formvalidity-picker-after-range.json.gz) |
| `formvalidity` to `radiogroups` | [PASS to PASS](../results/batches/formvalidity-radiogroups-picker-alone.json.gz) | [TIMEOUT to TIMEOUT](../results/batches/formvalidity-radiogroups-picker-after-range.json.gz) |
| `toggleattribute` to `formorder` | [PASS to PASS](../results/batches/toggleattribute-formorder-picker-alone.json.gz) | [TIMEOUT to TIMEOUT](../results/batches/toggleattribute-formorder-picker-after-range.json.gz) |
