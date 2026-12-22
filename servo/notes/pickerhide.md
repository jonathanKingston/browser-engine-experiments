# Pickers and WebDriver clicks

The batch from `pickerhide` to `wdfileprompt` comes from three pages that lost passes in the stage 846 full run. The [matched pair](../pending/wdfileprompt/focused.json.gz) compares `webcodecsaudiodecoder` and `wdfileprompt` on 1,206 pages on Ubuntu 24.04 x86_64. They cover WebDriver clicks, actions and frames, pointer and mouse events, hover, file inputs, pickers and popovers. It gained 42 page passes and 318 assertions. It lost one page pass and one assertion, both from the same test.

* The lost assertion is `test_default[beforeunload-None]` in `element_click/user_prompts.py`. It is a race that the earlier build has too. Under load, `test_ignore[beforeunload]` failed there with the same message in 1 of 19 runs. The later build passed the file in all 33 repeats.
* `show-picker-disabled-readonly.html` ended in an error in 6 of 10 runs before the batch and passed all 50 after it. A hide request could overtake the show request, which left the picker open. `pickerhide` fixes that, but the page still failed in 1 of 38 runs, because WebDriver also took a picker that was correctly open for a user prompt. `wdfileprompt` fixes that.
* `element_click/iframe.py` failed 11 assertions in every run and a twelfth in some. `pointer_mouse.py` failed 5 in every run and a sixth in some. Both pages now pass all 10 runs.
* `wdpaintwait` also waits for the parent to render the display list that first holds the frame. WebRender records an epoch for a frame before any parent shows it. Without that check, `pointer_mouse.py` failed in 1 of 10 runs.
* On a page that is slow to paint, 39 of 40 clicks in a new frame missed before the batch and none after it.
* Many WebDriver files gain only `test_no_browsing_context`. Its fixture clicks a button in a nested frame to remove a frame, and that click used to miss.
