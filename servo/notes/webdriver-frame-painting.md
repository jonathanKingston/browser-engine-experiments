# WebDriver clicks in frames that are shown again

`wdframepaint` and `wdfileprompt` finish the work in stages 912–918. The [matched pair](../results/focused/wdfileprompt.json.gz) compares `wdparentframe` and `wdfileprompt` on 1,206 pages on Ubuntu 24.04 x86_64. Both builds passed 637 pages. The later build gained one assertion and lost three.

* `wdframepaint` covers a frame that is hidden and shown again. WebRender has already rendered that frame, so stage 918 does not wait. With a parent that is slow to paint, 76 of 80 clicks reached the parent instead of the frame. After the change, all 80 reached the frame.
* `wdfileprompt` covers `show-picker-disabled-readonly.html`. It ended in an error in 2 of 50 runs at stage 918 and passed all 50 after the change. WebDriver took a picker that was correctly open for a user prompt.
* The three lost assertions are in `pointerevent_pointercapture_in_frame.html?touch`, which timed out in the later build. It is a race that stage 918 has too. Run alone, the page timed out in 16 of 30 runs on each build. An earlier set of 12 runs had 4 timeouts before and 9 after. The page sends input only to the top document, where both builds wait for the same thing.
* The gained assertion, in `pointerevent_touch-action_two-finger_interaction.html`, was not repeated.

## Measured again before landing

Another [matched pair](../results/batches/rtcdatachannels-wdfileprompt.json.gz) compares `rtcdatachannels` (stage 1031) with and without the two patches, on the same 1,206 pages and platform. Passing pages went from 653 to 654, with 23 assertions gained and two lost. There were no new crashes, timeouts or errors.

* With a parent that is slow to paint, clicks lost in a frame that is hidden and shown again went from 72 of 80 to none of 80.
* `show-picker-disabled-readonly.html` ended in an error in 2 of 60 runs before and in none of 60 after. Repeats of `show-picker-does-not-focus.html` went from 4 errors in 15 runs to none in 15. It accounts for 22 of the 23 gains.
* The other gain, in `pointerevent_touch-action_two-finger_interaction.html`, did not hold up in repeats.
* Both lost assertions are in `pointerevent_pointercapture_in_frame.html?pen`, which is intermittent on both builds. Alone, it failed 30 of 30 runs on each. Among 30 neighbouring pages, both assertions passed in 11 of 20 runs before and 6 of 20 after. The same setup at stage 918 gave 8 of 12 and 11 of 12. The counts don't rule out a small effect.

One run of the same pages on stage 1058, with and without the two patches, passed 654 pages on both builds. It gained the same two-finger assertion and lost none.

Both comparisons ran without the WebTransport server, because the machines have no IPv6.

## The two failures in the macOS run

[The macOS comparison](pickerhide.md) for stages 912–918 reported two failures. These entries should fix neither.

* `multiple-pickers-crash.html` timed out in 10 of 10 runs on both Linux builds when it followed `disabled-file-input-click-crash.html`. WebDriver rejects the actions command with an invalid argument error, because the first page used the same input ID for another type of input. No picker or frame is involved.
* `mousemove-between.html` passed all 10 runs on both Linux builds, so the ordering failure did not reproduce there. The page has no frame or picker.

## Input just after a frame changed

`wdframepaint` waits only for the frame that the client has switched to. Input sent from the parent document was still hit tested against the last rendered display lists, so it reached the wrong document just after a frame was shown, hidden, moved, swapped or covered. `wdlatestframe` waits for every document in the WebView.

On a page with 6,000 shadowed boxes, stage `rtcdatachannels` sent 6 of 75 mouse presses, 1 of 30 touches and none of 60 wheel events to the right document. With the change, all of them arrived. It also fixed the case that `wdframepaint` covers: 20 of 40 clicks sent from inside a frame that was shown again were lost before, and none after.

The [matched pair](../results/focused/wdlatestframe.json.gz) covers 3,324 pages on Ubuntu 24.04 x86_64. Both builds passed 1,510.

* `pointerevent_pointercapture_in_frame.html` lost two assertions with `?pen` and two with `?touch`. They only passed because input arrived before the page was rendered. In a copy that keeps these two tests, the earlier build passed 9 of 24 runs. When the copy waited a second before starting, it passed none of 24. With this stage and `wdinputprompt` it passed none either way. Servo sends the end of a touch to the frame under it, and not the frame where the touch began, on both builds.
* The same page waits for 8.7 to 10 seconds against a limit of 10, so it can also time out on either build.
* `scroll-marker-in-display-none-column-crash.html` timed out once. It sends no input and passed all 43 repeats across the builds.

## `wdframepaint` is no longer needed

`wdlatestframe` (stage 1148) covers what `wdframepaint` (stage 1059) does. Both make input wait, and the later stage waits for the parent's latest display list as well as the frame's. Two builds at the end of the series, stage 1210, compare it with and without `wdframepaint`, on Ubuntu 24.04 x86_64.

* With a parent that is slow to paint, clicks sent from inside a frame that was shown again all arrived: 25 of 25 with the patch and 50 of 50 without it. Stage 1031, which has neither patch, lost 15 of 25.
* Ten clicks each in a frame that was shown again, inserted, nested, cross-origin or moved all arrived on both builds. So did ten uses of Element Click, and ten clicks in a cross-origin frame with `--multiprocess`.
* On the 1,206 pages that `wdframepaint` was measured on, neither of two comparisons lost a page or an assertion without it. The first passed 667 on both builds. The [second](../results/focused/dropwdframepaint.json.gz) passed 666 with the patch and 667 without. That page is `multiple-pickers-crash.html`, whose result depends on the page that ran before it, as described above.
* Input to a frame with `display: none` waits for five seconds on both builds.

Stage 1290, `dropwdframepaint`, backs the patch out. It was measured at stage 1210. On a build of stage 1290, all 25 clicks in a frame that was shown again arrived, and so did the mouse input sent from the parent. It is a new stage at the end, because deleting stage 1059 would change the recorded tree of every later one. If the series is rebuilt, drop both. One hunk was merged by hand, because stage 1099 (`zoomiframe`) edited the lines next to it.

Stages 1148 and 1149 were measured at stage 1031. At stage 1210, mouse and wheel input sent from the parent just after a frame changed all arrived, and `webdriver-hangs.py` passes its `dialog` case.

## Dialogs opened by input

`wdinputprompt` fixes a hang. Actions, Element Click, Element Clear and Element Send Keys waited for the page to handle the input, but a dialog blocks the page until a later command closes it. [webdriver-hangs.py](../bench/webdriver-hangs.py) reproduces this with `dialog`. A dialog that belongs to another window can still hang the session if it blocks the page that received the input.

The [matched pair](../results/focused/wdinputprompt.json.gz) covers the same pages. Passes went from 1,510 to 1,511, but none of the changes come from this stage.

* `nested-hover-pseudo-class-removal.html` and `select-appearance-active.html` timed out in all 22 repeats that ran straight after `customizable-combobox-appearance.html`, and in none of 53 others, whichever build ran them. That page uses the same input ID for another type of input, so the next actions command is rejected.
* `intercept-cross-origin-focus-without-user-activation.html` lost an assertion once. That did not happen again in 32 repeats, and the cause is not known. The page is intermittent at stage `rtcdatachannels` too, where the same assertion timed out in 5 of 40 runs. It did not time out in 73 runs with the new stages.

## Unpatched Servo

Both bugs are in the pinned Servo revision. On the page with 6,000 boxes, 21 of 24 mouse presses and 15 of 16 wheel events went to the wrong document or were lost just after a frame changed. `webdriver-hangs.py` hangs on its `dialog` case.
