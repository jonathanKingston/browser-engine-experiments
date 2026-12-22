# Stages 865–871

These stages come from three pages that lost passes in the stage 846 full run. The [matched pair](../results/focused/wdparentframe.json.gz) compares stages 864 and 871 on 1,152 pages on Ubuntu 24.04 x86_64. They cover WebDriver clicks, actions and frames, pointer and mouse events, hover, pickers and popovers. It gained 40 page passes and 292 assertions and lost no page or assertion passes. Stage 864 crashed once.

* `show-picker-disabled-readonly.html` ended in an error in 8 of 10 runs at stage 853. A hide request could overtake the show request, so WebDriver found a picker open after the page had closed it.
* `element_click/iframe.py` failed 11 assertions in every run and a twelfth in 3 of 10. `pointer_mouse.py` failed 5 in every run and a sixth in 4 of 10. Both pages now pass all 10 runs.
* The crash, in `multiple-pickers-crash.html`, depends on which tests ran before it. WebDriver panics when an input id is reused with another type. These stages do not fix that, so its page gain is not credited to them.
* Many WebDriver files gain only `test_no_browsing_context`. Its fixture clicks a button in a nested frame to remove a frame, and that click used to miss.
