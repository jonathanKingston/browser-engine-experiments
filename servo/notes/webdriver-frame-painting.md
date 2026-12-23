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
