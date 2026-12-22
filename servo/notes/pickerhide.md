# WebDriver clicks, frames and file pickers

Stages 912–918 apply the seven changes from [#242](https://github.com/jonathanKingston/browser-engine-experiments/pull/242) together after `columnedges`. The macOS arm64 release builds at stages 911 and 918 ran the same 1,152 Web Platform Tests as the earlier Linux comparison. These are focused results. The full score stays at its last measured stage.

| Selection | Before | After | URLs gained | URLs lost | Assertions gained | Assertions lost | Crashes | Timeouts | Errors |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| [All 1,152 pages](../results/focused/wdparentframe.json.gz) | 581 | 620 | 41 | 2 | 321 | 1 | 0 to 0 | 38 to 35 | 34 to 32 |
| [Repeat 1](../results/batches/columnedges-wdparentframe-control-1.json.gz) | 3 | 8 | 5 | 0 | 81 | 0 | 0 to 0 | 0 to 0 | 1 to 0 |
| [Repeat 2](../results/batches/columnedges-wdparentframe-control-2.json.gz) | 2 | 8 | 6 | 0 | 61 | 0 | 0 to 0 | 0 to 0 | 1 to 0 |

The 21 repeat pages include picker, hover and frame controls and every page that lost a pass or acquired a new severe status. They also cover losses and new severe statuses in the Mac baseline relative to the earlier Linux baseline. The two baselines differ by platform and source revision. The first repeat ran stage 918 first. The second ran stage 911 first.

Both repeat pairs gained pages and assertions without losing any. The broad run retains both page losses and the one lost assertion in the table. Four additional comparisons used one worker to control which test ran first.

* `multiple-pickers-crash.html` timed out at stage 918 in the broad run and passed on both builds in both repeats. Both builds timed out after [`disabled-file-input-click-crash.html`](../results/batches/columnedges-wdparentframe-picker-after-click.json.gz) and passed after [`type-change-file-to-text-crash.html`](../results/batches/columnedges-wdparentframe-picker-after-type-change.json.gz). The timeout followed an invalid argument error. Stage 890 already rejected switching the same WebDriver input ID from a pointer to a keyboard.
* `mousemove-between.html` lost its event order assertion in the broad run. Both builds failed it in each repeat. Both builds also failed it after [`mouseevents-mousemove.htm`](../results/batches/columnedges-wdparentframe-mouse-after-mousemove.json.gz) and after [`mousemove-across.html`](../results/batches/columnedges-wdparentframe-mouse-after-across.json.gz). These checks did not explain the single baseline pass.
* The touch variant of `pointerevent_pointercapture_in_frame.html` timed out on both builds. The timeout moved from the first to the fifth assertion. Both builds finished the file with three of six assertions passing in both repeats.
* Five variants of `pointerevent_attributes.optional.html` reached 68 additional inner-frame checks for the optional `fromElement` and `toElement` properties. They reported `PRECONDITION_FAILED` in all three stage 918 runs. The earlier Linux pair shows the same 68 additional checks.
* `show-picker-disabled-readonly.html` and `show-picker-does-not-focus.html` each passed once in three runs before and three times after. `perform_actions/pointer_mouse.py` passed all 27 assertions in each stage 918 run. The two frame files still missed some clicks in scrolled frames. `element_click/iframe.py` passed 12 of 13 assertions in the broad run and all 13 in both repeats. `perform_actions/iframe.py` passed 12 of 13 in each run.

## Earlier Linux comparison

Replaying the [original seven patches](https://github.com/jonathanKingston/browser-engine-experiments/tree/bcd59ef7c8c95243a99e6d22ec4dc4d01076a5e8/servo/pending) reproduced the source IDs for the Linux pair. The author later [updated the patch context](https://github.com/jonathanKingston/browser-engine-experiments/commit/646fdb712b45091f6e8b33242caa96b8e6c7bd95) for `wdframepoint` without changing the added or removed lines. The earlier measurement compared `singleoption` (Servo tree `cee12db46b9443656392ef0163db63376474e889`) with `wdparentframe` (`74053596d7cf4e7a6f4e5e3c5f5d6e0367f86c71`). The stage numbers below refer to that earlier series.

These stages come from three pages that lost passes in the stage 846 full run. The [matched pair](../results/batches/singleoption-wdparentframe-linux.json.gz) compares stages 864 and 871 on 1,152 pages on Ubuntu 24.04 x86_64. They cover WebDriver clicks, actions and frames, pointer and mouse events, hover, pickers and popovers. It gained 40 page passes and 292 assertions and lost no page or assertion passes. Stage 864 crashed once.

* `show-picker-disabled-readonly.html` ended in an error in 8 of 10 runs at stage 853. A hide request could overtake the show request, so WebDriver found a picker open after the page had closed it.
* `element_click/iframe.py` failed 11 assertions in every run and a twelfth in 3 of 10. `pointer_mouse.py` failed 5 in every run and a sixth in 4 of 10. Both pages passed all 10 runs with those changes.
* The crash, in `multiple-pickers-crash.html`, depends on which tests ran before it. WebDriver then panicked when an input ID was reused with another type. These seven stages did not address that crash. The Linux page gain cannot be attributed to them.
* Many WebDriver files gain only `test_no_browsing_context`. Its fixture clicks a button in a nested frame to remove a frame, and that click used to miss.
