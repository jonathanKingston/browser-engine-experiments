# Media capture

Stages 1280 to 1289 carry out the first three steps of the [media capture plan](webrtc-gap-capture.md). They give tracks and streams their state, put `navigator.mediaDevices` behind its own preference, and ask before opening a camera or microphone.

Ten pending entries, `overconstrainederror` to `playtimeupdate`, carry out steps 4 and 5. They add fake devices for tests, constraints and settings, and a fake player. See [their results](#steps-4-and-5).

Five more, `capturerevoked` to `captureprompts`, show when capture is running and let the user stop it. See [how](#showing-and-stopping-capture).

**Do not use this with real devices yet.** The permission check works with fake devices, but no real camera or microphone was tried. See [what is still unsafe](#still-unsafe-with-real-devices).

## Results

### Where the stages landed

The ten stages were rebased on stage 1279, `weblocksnames`, and measured again there.

| Build | Pages | Assertions | Timeouts | Errors | Crashes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `weblocksnames` | 763 / 2,161 | 36,252 / 49,244 | 106 | 243 | 0 |
| [`capturedeviceids`](../results/batches/weblocksnames-capturedeviceids.json.gz) | 780 / 2,161 | 36,403 / 49,302 | 110 | 126 | 0 |

This gained 20 pages and lost three. The gains are the 19 reliable ones [listed below](#pages-gained) and `GUM-permissions-query`. Each page that changed ran five more times on both builds.

* The two `not-allowed` pages were lost every time, for the reason [given below](#losses).
* `resource-selection-source-media-env-change` was lost once and is not caused by these stages. It failed in all five repeats on both builds, and passed only in the first run of `weblocksnames`. It does not use capture.
* The camera page of `permissions` lost one assertion and gained two every time.
* The four new timeouts are the same pages as below, and repeated every time.
* `enumerateDevices-with-navigation` timed out on both builds in the full runs. It then passed in all five repeats with the stages and in none without.

### Where they were developed

All these comparisons run the same 2,161 pages with the standard experimental options, the dummy media backend and four processes. They cover the capture directories from the plan, all of `webrtc*`, `mediacapture-record`, `mediacapture-insertable-streams`, `permissions`, `permissions-policy` and `html/semantics/embedded-content/media-elements`, every `idlharness` page, and other pages that use the changed interfaces. The base is `workerfetchbody`, stage 1058.

| Build | Pages | Assertions | Timeouts | Errors | Crashes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `workerfetchbody` | 724 / 2,161 | 34,816 / 49,065 | 126 | 244 | 0 |
| [`canvascapture`](../results/focused/canvascapture.json.gz), step 1 | 738 / 2,161 | 34,942 / 49,105 | 129 | 127 | 0 |
| [`mediadevicespref`](../results/focused/mediadevicespref.json.gz), step 2 | 739 / 2,161 | 34,943 / 49,105 | 129 | 127 | 0 |
| [`capturedeviceids`](../results/focused/capturedeviceids.json.gz), step 3 | 742 / 2,161 | 34,968 / 49,123 | 130 | 127 | 0 |

Every page that lost something, newly timed out or was in doubt ran five more times on all four builds. All of those results repeated except `enumerateDevices-with-navigation`, which is covered below. The sum of all test times stayed at about 75 minutes.

#### Pages gained

**Step 1 gained 14 pages, not the 11 in the plan.** Firefox or Safari passes all of them, and both pass ten. The plan had not measured this step without the permission check.

* **Tracks and streams:** `MediaStream-clone`, `MediaStream-finished-add`, `MediaStream-id`, `MediaStream-idl`, `MediaStreamTrack-init`, `MediaStreamTrackEvent-constructor` and `mediastreamaudiosourcenode-ctor`.
* **Canvas capture:** `HTMLCanvasElement-captureStream-settings.tentative`, `HTMLCanvasElement-getImageData-noframe`, `MediaStreamTrack-getSettings-fast`, `MediaStreamTrack-getCapabilities-fast` and `detached-HTMLCanvasElement`.
* **Device lists:** `MediaDevices-enumerateDevices` and `MediaDevices-enumerateDevices-persistent-permission`. They needed `stop()`. They check little here, because the dummy backend has no devices.

Another 113 pages no longer stop with an error, mostly because `stop()` exists. They now run to the end or fail for another reason.

**Step 2 gained `MediaDevices-SecureContext`.**

**Step 3 gained four pages:** `GUM-empty-option-param`, `GUM-unknownkey-option-param`, `MediaDevices-after-discard` and `GUM-deny`. No other browser passes the last one. It also gained `enumerateDevices-with-navigation`, but not reliably. That page passed in 8 of 12 runs on the last build and in none of 12 on `workerfetchbody`. It timed out in 3 of 12 with the patches and in 5 of 12 without, so the timeout is not new. It failed once because the old document had not become inactive yet.

#### Losses

| Page | What changed | Cause |
| --- | --- | --- |
| `MediaDevices-enumerateDevices-not-allowed-camera` | Lost the page | It passed because the list was always empty. It needs the `Permissions-Policy` header, and no other browser passes it. |
| `MediaDevices-enumerateDevices-not-allowed-mic` | Lost the page | The same |
| `permissions/camera-pan-tilt-zoom-permissions-policy.https.sub.window.html` | Lost one assertion of six, gained two | It expects `allow="camera"` to delegate to a frame from another site. Servo has no delegation, so those frames are denied. |
| `MediaDevices-enumerateDevices-per-origin-ids` | Times out in step 3, as it did before step 1 | A frame from another site is now denied and never answers. Step 1 let it finish with two passes. One of the two is left. Before step 1 it had none. |

Four pages newly time out in step 1. `MediaStream-MediaElement-firstframe`, `MediaStream-MediaElement-srcObject` and `MediaStream-removetrack` used to stop at the missing `stop()`, and `picture-in-picture/mediastream.html` at the missing canvas capture. All four now wait for a player that delivers frames, which the dummy backend lacks. Three of them add 10 seconds each. No page crashed on any build.

### Steps 4 and 5

The ten entries were measured together on stage 1504, `svgcsstransform`, followed by the pending WebRTC entries and `mediarecorder`. The 2,161 pages and options are the same as above. The entries conflict with those pending ones, so they land after them.

| Build | Pages | Assertions | Timeouts | Errors | Crashes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `mediarecorder` | 905 / 2,161 | 37,753 / 49,591 | 113 | 117 | 0 |
| [`playtimeupdate`](../pending/playtimeupdate/focused.json.gz) | 921 / 2,161 | 37,963 / 49,629 | 110 | 117 | 0 |

The entries gain 16 pages and 210 assertions, and lose no page. The 26 pages that changed ran five more times on both builds, and 24 of them gave the same results every time. The other two vary between runs:

* `webrtc/RTCDataChannel-worker-GC.html` lost one assertion, its control test. That passed in the first run without the entries and failed in the five repeats, so the loss is not theirs.
* One more assertion of `track-active-cues.html` passed in two of six runs with the entries and in none without. It is not counted above.

Every entry passes the rooting lint on its own.

* **Constraints and settings, 13 pages:** `GUM-echoCancellation-all`, `-boolean` and `-remote-only`, `GUM-impossible-constraint`, `GUM-invalid-facing-mode`, `GUM-required-constraint-with-ideal-value`, `MediaDevices-getSupportedConstraints`, `MediaDevices-getUserMedia`, `MediaStreamTrack-getCapabilities`, `MediaStreamTrack-getSettings`, `MediaStreamTrack-getSettings-ended`, `overconstrained_error` and `idlharness`. `GUM-required-constraint-with-ideal-value` needs the player too.
* **Player, three pages:** `MediaStream-MediaElement-firstframe`, `MediaStream-MediaElement-preload-none` and `MediaStream-removetrack`. They no longer time out.

`MediaStream-MediaElement-srcObject` went from 2 to 11 of 17 assertions, and `MediaStreamTrack-applyConstraints` from 1 to 16 of 17.

#### What still fails

These are the remaining failures in `mediacapture-streams`, `mediacapture-extensions` and `mediacapture-fromelement`, and the pages elsewhere that play a stream. Most of `mediacapture-image` still needs `ImageCapture` and the mock camera that only Chromium provides, and `audio-output` needs step 7.

| Cause | Pages |
| --- | --- |
| Permissions Policy, step 6 | `MediaStream-default-permissions-policy`, `MediaStream-supported-by-permissions-policy`, `MediaDevices-enumerateDevices-not-allowed-camera`, `-not-allowed-mic` and `-per-origin-ids`. The `permissions-policy-*` pages of `screen-capture` need it too. |
| Frames from canvas tracks, which [`capturedframes` adds](webrtc-gap-tracks.md#step-5-audio-and-video) | The last test that `MediaStream-MediaElement-srcObject` reaches, which keeps five others from running. Those five pass in a copy of the page without it. Also two of three tests in `MediaStreamTrack-MediaElement-disabled-video-is-black`, and `picture-in-picture/mediastream`. |
| `getDisplayMedia`, step 8 | `parallel-capture-requests`, both `BrowserCaptureMediaStreamTrack` pages and most of `screen-capture` |
| Track statistics | `MediaStreamTrack-audio-stats` and `-video-stats`. Only Chrome passes them. No backend counts frames, so the numbers would be made up. |
| Tracks in workers | `MediaStream-in-dedicated-worker`, `MediaStreamTrack-structured-clone` and the `transfer-to-worker` pages |
| `createScriptProcessor` | `MediaStreamTrack-MediaElement-disabled-audio-is-silence` |
| `contentWindow` on `<frame>` | `crashtests/enumerateDevices-after-discard-1` |
| Expects Chrome’s limit on the length of an ideal `groupId` | One of 17 tests in `MediaStreamTrack-applyConstraints` |
| Optional effects such as background blur, which no backend has | The three `GUM-*` pages of `mediacapture-extensions` |
| Captures from a media element | The `HTMLMediaElement-captureStream` pages |

#### How it works

* `dom_media_devices_testing_fake_devices` turns the fake devices on, and hides the real ones. Like the test grant, it is off by default and only `wpt-prefs.json` sets it. Permission is still needed.
* The fake camera has two modes, 640×480 and 1280×720 at 30 frames per second, and can scale both down. The fake microphone claims every echo cancellation mode, noise suppression and the rest, but produces nothing that these could change. **Passing those pages shows that the values are chosen correctly, not that Servo cancels echo.**
* Constraints are checked after permission, and the error names one that no device meets. A bare value is a wish. An empty list counts as no constraint.
* A real device does not report what it supports. Its size, frame rate and sample rate go to the backend. Any other required constraint fails, except the device and group ids. `getSettings()` then has only the ids, and `applyConstraints()` cannot change the device.
* `groupId` is random for each document.
* The dummy player only plays fake devices. `capturedframes` and `rtcreceivedmedia` [add the tracks of a canvas and remote ones](webrtc-gap-tracks.md#step-5-audio-and-video).
* A media element is told when a track of its stream is added, removed or ends. It ends in a later task, as the specification asks.
* With GStreamer, a player that is already running does not follow tracks that are added or removed. Only the element’s own state does.

## Showing and stopping capture

These entries come after steps 4 and 5 and fix part of [issue 475](https://github.com/jonathanKingston/browser-engine-experiments/issues/475).

* **`capturerevoked`.** When a document loses its permission for a camera or microphone, the device closes at once. Its tracks and their clones then get `ended`, in a later task as the specification asks. This covers `navigator.permissions.revoke()` and WebDriver. A permission that is revoked while the user is asked for the other one fails the request.
* **`captureindicator`.** Each document tells the embedder which kinds of devices it has open, and `WebView::media_capture_state()` adds them up over its frames. servoshell shows the result in the toolbar, for all tabs of the window, and marks the tabs that capture. A page in fullscreen hides the toolbar, so the text then lies over the page. A device counted as on while its tracks were disabled, because it stayed open. `capturerelinquish` changes that. The fake devices count too.
* **`capturestop`.** A click on the toolbar’s indicator stops capture in every tab of that window, with `WebView::stop_media_capture()`. It takes the permission away, so a page that wants to go on has to ask again. An earlier “no” stays.
* **`captureframerate`.** With GStreamer, an exact frame rate went to a field called `name`, so it had no effect. Exact sizes and sample rates were written as unsigned numbers, which no device matches.
* **`captureprompts`.** A prompt closes when its page navigates or goes away. Prompts for a location stay open as before.

What is left out:

* There is no indicator on Android and OpenHarmony, whose shells have their own interface, or in headless mode. An embedder other than servoshell has to show the state itself.
* If a script thread crashes, the indicator stays until the tab closes. In one process, the device can still be open then.
* The button is not available in fullscreen. Escape brings the toolbar back.

The five entries were measured together on `playtimeupdate`, with the same 2,161 pages. **They should change no page, and the lost one is not theirs.** WPT has no test that revokes a permission during a capture.

| Build | Pages | Assertions | Timeouts | Errors | Crashes |
| --- | ---: | ---: | ---: | ---: | ---: |
| `playtimeupdate` | 921 / 2,161 | 37,963 / 49,629 | 110 | 117 | 0 |
| [`captureprompts`](../results/focused/captureprompts.json.gz) | 920 / 2,161 | 37,963 / 49,629 | 111 | 117 | 0 |

* `enumerateDevices-with-navigation` timed out. It is [known to vary](#pages-gained) and captures nothing. A copy with logging ran 24 times on each build with three cores kept busy. It timed out in 3 runs with the entries and in 5 without, always because `history.back()` was not followed by `pagehide`. Without the logging it timed out in 10 of 22 runs with the entries and in 5 of 34 without. Part of the load had ended early in those, so they do not compare well.
* `RTCDataChannel-worker-GC` gained the control test that varies between runs, as above.

What was checked besides:

* A local page revokes permissions from script: with clones, a clone made just after, a playing video, a disabled track, a second revocation inside `ended`, and a frame that goes away before `ended`. Its six tests pass, as do the 25 from steps 4 and 5.
* Three new embedding tests cover the state that the embedder sees, stopping from the embedder, and a prompt whose page goes away. Each passed four times. All 41 tests of that file pass, each in its own process because Servo can only start once in one.
* servoshell was run in a window under Xvfb. The indicator showed in the toolbar, on the tab and in fullscreen, and a click on it ended both tracks. A prompt closed when its page navigated. Without the entries it stayed over the next page.
* A new unit test covers exact values for GStreamer. No real device was used.

## Privacy gaps

These entries fix what was left of the first list in [issue 475](https://github.com/jonathanKingston/browser-engine-experiments/issues/475). Everything was tried with fake devices and test signals only.

### Revoking and the indicator

* **`capturerevokeorigin`.** Revoking a permission now ends the capture in every document of the origin: frames, other tabs and other content processes. Before, only the document that called `permissions.revoke()`, or the one that WebDriver talks to, lost it. The others kept their own answer and went on. The specification [ends every live track](https://w3c.github.io/mediacapture-main/#track-ended) whose permission was revoked, and the [key of a permission](https://w3c.github.io/permissions/#dfn-permission-key) is the origin. Only a “yes” is taken back. A document in which the user said no keeps that answer.
* **`captureindicatorredraw`.** servoshell only drew its toolbar again when something else in the window changed. A tab in the background could turn the camera on while the active page was idle, and **no indicator appeared at all**. It also stayed after the capture had ended. Now each change repaints the window.
* **`captureindicatortime`.** The indicator stays for at least three seconds, also when the page stops the device at once or the tab closes. The specification [requires](https://w3c.github.io/mediacapture-main/#privacy-indicator-requirements) that the user can notice each time a device turns on, and suggests that time.

The same 2,161 WPT pages ran on `hyphensproperty` and after each entry: `mediacapture-streams`, `mediacapture-record`, `permissions`, `webrtc`, and every other page that uses `getUserMedia` or shares code with it. Seven pages differed between some two runs. Repeated five times on three of the builds, five give one result everywhere, and `permissions-policy-opaque-origin-history` and `RTCRtpSender-maxFramerate` vary from run to run. So no result changed because of an entry. Four runs lost a page or a few when the machine ran out of memory, in the pages that open many windows. Three were made again. The new run of `captureclonesource` lost one page too, `played-loop.html`, which its comparison lists as a crash. `hyphensproperty` alone reaches 4.7 GB on those pages. WPT does not cover what the entries fix: we found no page that looks at revocation in another document, and none can see the browser’s window. The 404 pages of the [multiprocess check](multiprocess.md) give the same results in one process and in several.

Checked besides, on `hyphensproperty` and with the entries, in one process and with `--multiprocess`:

* Two tabs and a frame of one origin and a tab of another all capture. Script in one tab revokes the camera. Without the entries, the frame and the second tab go on, and `permissions.query()` still says “granted” there. With them, all three stop, each track gets `ended` once, the microphones go on, and the other origin is not affected. WebDriver does the same.
* Navigating away, removing the frame and closing a tab leave the capture of the other tabs alone.
* servoshell ran in a window under Xvfb. A tab in the background turned the fake camera on, stopped it, and used the microphone for an instant. Without the entries, the toolbar showed nothing until the tabs were switched, and then stayed on “Camera on” to the end. With them, each change showed, and the short capture was visible for three seconds.
* A new embedding test covers revocation across tabs, and unit tests cover the minimum time.

### Disabled tracks

* **`captureclonesource`.** With GStreamer, a track and its clones shared one source, so a disabled track still carried sound or pictures while a clone was enabled. The device now has a pipeline of its own and hands each buffer to one source per track. Disabling a track silences only that one. A consumer that falls behind misses buffers, and does not hold up the others. `videobalance`, which makes the picture black, lets formats with more than eight bits through but cannot change them, so the picture is converted to another format first.
* **`capturerelinquish`.** Two seconds after the last enabled track of a device is disabled, the device closes. Consumers keep getting silence or black frames in the same format. Enabling a track opens it again at once. If that fails, the track ends. A tab in the background cannot open the device again: its track gets `mute`, and `unmute` once the tab is shown.

What the specification says, and what others do:

| | |
| --- | --- |
| [Specification](https://w3c.github.io/mediacapture-main/#life-cycle-and-media-flow) | A disabled track must give silence or black frames, and `enabled` belongs to one track, not to its clones. Once all tracks of a device are muted, disabled or stopped, the browser *should* close it within three seconds, but leave time to notice. It *should* open it again as soon as a track is enabled, if the document is in view, and otherwise mute the track until it is. If it cannot open the device again, it *must* end the track. |
| Firefox | Closes the camera three seconds after it is disabled, and opens it at once (`media.getusermedia.camera.off_while_disabled.enabled` and `.delay_ms`). The same setting for the microphone is off by default. On Android both are off. Read from its preferences and `MediaManager.cpp`. |
| Chromium | Gives black frames or silence for each disabled track. Nothing in the code we read closes the device then. We read the video and audio track classes and the video source, and did not test it. |

These entries follow the specification for both kinds, so nothing needs a preference to turn it off.

* This needed one item from the “Behaviour” list of the issue: **`muted` can now be true** and `mute` and `unmute` fire, but only for a track that waits for its tab. An unplugged device still changes nothing.
* The indicator tells the states apart. servoshell shows “○ Camera paused” while a page has a camera that is off, because the page can turn it on again without asking.
* In this Servo, `document.visibilityState` stays “visible” in a background tab. “In view” therefore also looks at whether the tab is throttled.
* A stream that nothing plays or records never opened the device with GStreamer. That has not changed, but the indicator counts it as on.

No WPT result changed on the [same 2,161 pages](#revoking-and-the-indicator), or in the multiprocess check. The fake devices of the WPT runs use the dummy backend, so they cover the timer and events, but not the sound and pictures.

Checked besides:

* Unit tests with GStreamer’s test sources look at every byte. A disabled track is silent or black while its clone is not, both ways round. The source element is really closed while both are off, opens again after 20 fast changes, and a source that cannot open again is reported.
* A page in a GStreamer build plays a camera and its clone in two videos and reads their pixels, with and without `--multiprocess`. Each goes black alone. Both are black after three seconds off while their time goes on, and the picture returns.
* An embedding test covers the delay, clones made while the device is off, a hidden tab, and stopping a track then.
* **No real device was opened.** Whether its light goes out, and how long a camera takes to start again, is not known.

### The prompt

* **`capturepromptredraw`.** The prompt of an idle page stayed invisible until something else repainted servoshell’s window. **Enter allowed it all the same.** The window is now repainted when a prompt opens. This helps every permission, not only capture.
* **`captureoneprompt`.** A request for both kinds asks once, and the answer counts for both. If the user has answered for one kind, the prompt is about the other. If they refused one, the request fails without a prompt. An embedder sees the new `PermissionFeature::CameraAndMicrophone`.
* **`capturedevicename`.** The devices are chosen before the user is asked, without opening them. The prompt names them, and exactly those open. If one was unplugged meanwhile, the request fails, rather than opening another. A constraint that no device meets is still only reported after the user has agreed, so a page cannot use it to learn about the devices. An embedder gets the names from `PermissionRequest::capture_device_names()`.

The specification encourages one prompt for both kinds. It requires the browser to say whether the answer counts for one device or for all of that kind. Here it counts for all until the page goes away, and the dialog says so:

> Do you want to let https://example.com use your camera and microphone?
>
> Camera: Fake camera<br>Microphone: Fake microphone
>
> Until the page closes, it can also use your other cameras and microphones without asking again.

No WPT result changed on the [same 2,161 pages](#revoking-and-the-indicator). WPT answers permissions without a prompt. The 306 pages about capture and permissions also give the same results with `--multiprocess` before and after all eight entries.

Checked besides, in a window under Xvfb, with and without `--multiprocess`:

* One Enter answers a request for both, where it took two before.
* The prompt appears on an idle page. It did not before.
* The camera is revoked while the prompt asks for the microphone. The request fails even though the user then allows it.
* The prompt goes away when its page navigates and when its frame is removed. This already worked. With `--webdriver` it stays, because servoshell then hands such messages to WebDriver instead of the window.
* An embedding test covers both, one, refused and remembered answers, and a unit test the text.

## How the permission check works

* `getUserMedia` [asks once](#the-prompt) for the microphone and camera that it needs, and opens nothing until the user agrees. It rejects with `NotAllowedError` when the answer is no, and with `NotFoundError` when a device is missing.
* A request for neither audio nor video rejects with a `TypeError`.
* A dismissed prompt, or an embedder that does not handle the request, counts as a denial. An embedder that keeps the request without answering leaves the promise pending and opens nothing.
* If the page navigates or its frame goes away while a prompt is open, a late answer is ignored. The answers for its camera and microphone go back to “prompt”, also in its workers.
* `enumerateDevices` shows names and ids of a kind only after that document has captured from that kind. Before the first capture it lists one unnamed microphone and one unnamed camera without looking for devices, so they may not exist.
* Each origin gets its own random ids.
* Frames from another site than the top-level page are always denied, even with `allow`. That stays until Permissions Policy works.
* The embedder receives the origin that asks, and servoshell’s dialog shows it.

`dom_media_devices_enabled` is off by default and on in the experimental configuration. `dom_media_devices_testing_grant_permission` is off by default, too, and is not in that configuration. Only `resources/wpt-prefs.json` turns it on, for tests whose permissions other browsers grant in their test profiles. With it on, an explicit denial from WebDriver still counts.

## Checked with fake devices

The dummy backend lists no devices, so a throwaway build added a fake microphone, camera and speaker, and logged when each opened and closed. It is not part of the stages. These all behaved as described above:

* Allowed, denied and dismissed prompts, and the microphone allowed but the camera denied. No device opened in the last case.
* A missing camera. The microphone that had already opened closed again.
* Navigation and removal of a frame, each with a prompt open and then answered with “allow”. Nothing opened.
* A track and its clone. The device stayed open until both had stopped. It also closed when the page navigated or its frame was removed.
* A frame from another site, with and without `allow`.
* Device names and ids before and after capture, in frames from the same and another origin.

The same pages also ran on a build with the GStreamer backend. It denied every request, because the headless window has no dialog. With the test grant on, requests ended with `NotFoundError`, because the machine has no devices. The dialog itself was checked once, before the last rebase, in a headed servoshell under Xvfb. It showed the origin and the device kind.

## Still unsafe with real devices

The preference `dom_media_devices_enabled` is what keeps pages away from real devices. It is still off by default with the entries for steps 4 and 5. **The experimental configuration turns it on**, and stays that way for now, so servoshell with `--enable-experimental-web-platform-features` can open a real camera or microphone once the user allows it. A crash used to stop captured video from playing with GStreamer. The pending entry `streamencoder` fixes it, so it no longer stands in the way. [Issue 475](https://github.com/jonathanKingston/browser-engine-experiments/issues/475) tracks the list below, and [later entries](#privacy-gaps) have shortened it.

* **Disabling a track was only tried with test signals.** [Two entries](#disabled-tracks) close the device then and keep clones apart. What was captured just before still arrives.
* **A device that is unplugged does not end its tracks**, and does not mute them either.
* **The user answers per kind, not per device.** The dialog [names the device](#the-prompt) that will open and says that the others can follow without another question.
* **GStreamer handles some constraints badly.** It compares `aspectRatio` with the shape of a pixel, not of the picture. Exact sizes and ranges reach the device but were not tried with one.
* **Device lookup and opening run on the script thread.** A slow device blocks the page.

## Left out

* **Remembered device ids.** Ids last as long as the process and are not cleared with site data. Two processes give one origin different ids. Devices with the same name and kind share an id. `groupId` is empty for real devices. Fixing this needs storage per site in the embedder.
* **Remembered decisions.** An answer lasts until the document goes.
* **Delegation to frames from other sites.** It needs Permissions Policy, step 6 of the plan.
* **Internal users of a stream.** Media elements are told when tracks change. A recorder is not yet.
* **Frames from canvas tracks.** They come with [step 5 of the WebRTC work](webrtc-gap-tracks.md#step-5-audio-and-video).
* **`devicechange` from the backends.** The event and its handler exist, but nothing fires it. [servo#48020](https://github.com/servo/servo/pull/48020) does so for GStreamer.
* The web tests of servo#49989.

## Source

The permission check, the missing device error and the way a source leaves the GStreamer pipeline are based on [servo#49989](https://github.com/servo/servo/pull/49989) by Mrinal Joshi. The files are under the Mozilla Public License 2.0, as is Servo, and keep their notices. The pull request is an open draft from 17 November. A maintainer asked whether it follows Servo’s policy on AI contributions, and no reply is visible. The licence allows the reuse here. Settle that question before sending any of it upstream. Shrink these stages if the draft lands.

The adapted check differs in what it exposes and when, in handling late answers, and in the frames it allows.

## What was tested where

* Everything ran on Ubuntu 24.04 x86_64. macOS, Windows, Android and OpenHarmony were not tested or compiled.
* The final stage builds with the GStreamer backend (GStreamer 1.24.2), and the unit tests of the `servo-media-gstreamer` crate pass. Two of them are new and cover removing a source. **No real camera or microphone was used.** The WPT runs all use the dummy backend.
* Each step was measured on stage 1058, and all ten together on stage 1279. Every stage passes the rooting lint on its own.
* The fake devices and the GStreamer backend were tried before the rebase only.
* For steps 4 and 5, the unit tests of the `servo-media-streams` and `servo-media-gstreamer` crates pass. One of them disables a microphone and a camera made of test signals and checks every byte.
* A local page changed streams from script: constraints on a playing video, disabled tracks and their clones, tracks added after the end, streams that start empty, another `srcObject`, a removed and adopted element, and huge, tiny and empty constraints. It found that a frame rate of 0 was accepted, which is fixed.
* Before the entries were rebased on the pending WebRTC ones, the browser was also built with GStreamer, and ran the same local pages with its test sources. **Playing captured video crashes the page there without the pending entry `streamencoder`.** The code that encodes video set `error-resilient` and `picture-id-mode` from text, which GStreamer 1.24.2 refuses. The unpatched pin has the same two lines.
* With the same two changes as `streamencoder` in a throwaway build, 14 of the 16 `srcObject` tests in the local copy pass. In the other two, time keeps moving while the element is paused. A disabled camera was black at the first sample, 0.12 seconds later, and stayed black for 2.5 seconds. Frames already on their way are still shown, which took longer than 0.15 seconds right after playback started. Six of nine tests in the local page of changes from script fail there, and all nine pass with the dummy backend. A second element could not play the same microphone, and a video whose stream first had no live track stayed without metadata after a camera track was added. Two fail because the test sources do not report their sizes, one because it samples before the picture turns black, and one because of the pause.
* The machine has no IPv6, which the runner’s HTTP/3 server needs, so the runs left that server out on all builds. No selected page passes or fails because of it.
* The runner read preferences from the unpatched checkout before. It now uses those of each stage, since Servo stops at a name it does not know.
* Comments in the patches cite specification steps that were not checked against the current text.
