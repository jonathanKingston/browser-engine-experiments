# Media capture gaps

This is an investigation of the media capture pages that fail with WebRTC on. Nothing here is in the series. Counts are measured unless marked as estimates.

`getUserMedia` never asks for permission. Servo already has what a check needs, and an open upstream draft, [servo#49989](https://github.com/servo/servo/pull/49989), adds one. Do not use this configuration with real devices until a check lands.

Steps 1 to 3 of the plan are now in the series, and steps 4 and 5 are pending entries. See [Media capture](media-capture.md) for their results.

## What was measured

The baseline is `rtcenable` on Ubuntu 24.04 x86_64 with the dummy media backend. A new build gave exactly the saved outcomes for all 118 failing pages in `mediacapture-streams`, `mediacapture-fromelement`, `mediacapture-image`, `mediacapture-extensions`, `mediacapture-handle`, `mediacapture-region`, `screen-capture` and `audio-output`.

Firefox or Safari passes 57 of the 118, and both pass 18. Counts of 54 and 16 come from `servo_peers.py --missing`, which reads the last full run. That run still passed the three pages that `rtcenable` lost, and both browsers pass two of them.

Three throwaway prototypes ran on all 137 pages of these directories. Each includes the one before. The last row also grants every permission request and sets `dom_canvas_capture_enabled`.

| Build | Passing pages gained | Lost | Passing assertions |
| --- | ---: | ---: | ---: |
| `rtcenable` | | | 235 |
| A: servo#49989 applied to `rtcenable` | 6 | 3 | 266 |
| B: A, track and stream state, basic settings, two fake devices | 12 | 3 | 320 |
| C: B, no load event delay for streams, with the two settings above | 17 | 2 | 377 |

Of the 17 pages, Firefox or Safari passes 16 and both pass 11. B lost one page that A gained, `MediaDevices-enumerateDevices.https.html`, because it now has devices to check. It needs `InputDeviceInfo`. On another 18 WebRTC, recording and insertable stream pages that use streams, A and B lost no assertions.

## Causes

Each page is counted once, under the first large piece of work it needs. Some need more than one. “Assertions” counts those that do not pass now.

| Cause | Pages | Firefox or Safari passes | Both pass | Assertions |
| --- | ---: | ---: | ---: | ---: |
| Entry checks and permission | 9 | 6 | 4 | 13 |
| Track and stream state | 7 | 6 | 5 | 85 |
| Settings and constraints | 17 | 5 | 1 | 136 |
| Canvas capture | 6 | 5 | 3 | 8 |
| Playing a stream in a media element | 5 | 3 | 1 | 25 |
| `HTMLMediaElement.captureStream` | 9 | 6 | 0 | 36 |
| Screen capture | 14 | 6 | 1 | 172 |
| Audio output | 8 | 8 | 0 | 26 |
| Permissions policy | 2 | 1 | 1 | 17 |
| Track transfer, workers and statistics | 16 | 6 | 0 | 111 |
| `ImageCapture` | 19 | 3 | 0 | 105 |
| Chromium proposals | 4 | 0 | 0 | 17 |
| Unrelated features | 2 | 2 | 2 | 1 |
| Total | 118 | 57 | 18 | 752 |

Chrome alone passes 36 of the pages and no browser passes 25.

The pages below are those that Firefox or Safari passes. Names are shortened, without `.https` and `.html`.

* **Entry checks and permission:** `GUM-empty-option-param`, `GUM-unknownkey-option-param`, `MediaDevices-SecureContext`, `MediaDevices-after-discard`, `MediaDevices-enumerateDevices-persistent-permission`, `enumerateDevices-with-navigation`.
* **Track and stream state:** `MediaStream-clone`, `MediaStream-finished-add`, `MediaStream-id`, `MediaStream-idl`, `MediaStreamTrack-init`, `MediaStreamTrackEvent-constructor`. Missing are `stop()`, `readyState`, `enabled`, `muted`, `label`, the track events, `MediaStream.id`, `active` and `MediaStreamTrackEvent`. `clone()` exists, but a cloned track keeps its id and a cloned stream shares its tracks.
* **Settings and constraints:** `GUM-echoCancellation-boolean`, `GUM-invalid-facing-mode`, `GUM-required-constraint-with-ideal-value`, `MediaDevices-enumerateDevices`, `MediaDevices-getUserMedia`. Missing are `getSettings`, `getCapabilities`, `getConstraints`, `applyConstraints`, `getSupportedConstraints`, `OverconstrainedError`, `InputDeviceInfo` and most constraint names.
* **Canvas capture:** `HTMLCanvasElement-captureStream-settings.tentative`, `HTMLCanvasElement-getImageData-noframe`, `MediaStreamTrack-getSettings-fast`, `MediaStreamTrack-getCapabilities-fast`, `detached-HTMLCanvasElement`. `captureStream` exists, but `dom_canvas_capture_enabled` is off in the experimental configuration. It returns a track without frames.
* **Playing a stream:** `MediaStream-MediaElement-firstframe`, `MediaStream-MediaElement-srcObject`, `MediaStream-removetrack`.
* **`HTMLMediaElement.captureStream`:** six pages that Firefox passes. All need decoded media, which the dummy backend lacks, and two also need `MediaRecorder`.
* **Screen capture:** `getdisplaymedia-after-discard`, `getdisplaymedia-framerate`, three `permissions-policy-*` pages and `parallel-capture-requests`. `getDisplayMedia` is missing.
* **Audio output:** all eight failing pages, all passed by Firefox and none by Safari. `selectAudioOutput` and `setSinkId` are missing.
* **Permissions policy:** `MediaStream-default-permissions-policy`. Pages under other causes need it too.
* **Transfer:** six pages, all passed by Safari and none by Firefox.
* **`ImageCapture`:** `ImageCapture-grabFrame`, `ImageCapture-track` and `idlharness`, all passed by Safari and none by Firefox. Another 12 pages depend on a mock camera that only Chromium provides.
* **Unrelated:** `MediaStreamTrack-MediaElement-disabled-audio-is-silence` needs `createScriptProcessor`. `crashtests/enumerateDevices-after-discard-1` needs `contentWindow` on `<frame>`.

## Permission

`MediaDevices::GetUserMedia` calls the backend at once and always resolves. If there is no device, the stream is empty. `EnumerateDevices` returns every device with its label. The GStreamer backend uses the display name of the device as its id, so every site sees the same id. This comes from reading the code. No real device was used.

Servo has the rest:

* `PermissionName` and the embedder’s `PermissionFeature` have camera and microphone entries.
* `request_permission_to_use_async` asks without blocking the script thread, and `record_permission_request_result` stores the answer. Geolocation uses both.
* The headed desktop servoshell shows a dialog. An embedder that ignores a request denies it. The headless window and the other servoshell ports do that today.
* WebDriver’s Set Permission works, and `permission-helper.js` uses it.

servo#49989 joins these parts. It asks before opening a device and requires every requested permission. It also rejects with `NotFoundError` if a device is missing, adds `stop()` and `readyState`, and stops devices with their last track or document. It has been a draft since 17 November, and its description says that it was not built. Here the browser built with the dummy backend after one conflicting file was merged by hand. The GStreamer crate also built, and its new unit test passed. Its new web tests were not run.

Fix these before using it with devices:

* **It exposes devices too early.** Labels and ids appear once permission is granted. `MediaDevices-enumerateDevices.https.html` expects them only after `getUserMedia` has succeeded for that kind.
* **Device ids are still display names.** They need to be random for each origin.
* **The request does not name the site.** The dialog asks “Do you want to grant permission for Camera?”, and a request for both devices asks twice. The draft therefore allows only the top-level origin and its same-origin frames. The embedder API needs an origin.
* **`enumerateDevices` settles in an inactive document.** It should wait until the document is active again. Prototype B left the promise pending for good, which fixed `MediaDevices-after-discard` but not `enumerateDevices-with-navigation`.
* **Anonymous entries can be in the wrong order.** With only the camera granted, the camera comes before the microphone.
* **No sign shows that capture is running.** This is a decision for servoshell.

### Preference

`navigator.mediaDevices` should have its own preference, for example `dom_media_devices_enabled`, covering `MediaDevices` and `MediaDeviceInfo`. Data channels need no camera, and the split keeps one feature from exposing the other. It should be off by default. The focused runs can turn on both, and a build for real devices can leave this one off. A preference does not replace the permission check.

### Granting permission in tests

Some pages call `getUserMedia` without setting a permission, because the other browsers’ test profiles grant it. With A, `enumerateDevices-permissions-policy.https.html` lost its pass for this reason. Granting requests brought it back. Chrome’s runner passes `--use-fake-ui-for-media-stream`. The equivalent here is a test-only preference in `resources/wpt-prefs.json`, which the runner already loads.

The other two losses with A are `MediaDevices-enumerateDevices-not-allowed-camera` and `-not-allowed-mic`. They passed because the list was always empty, and need the `Permissions-Policy` header. No other browser passes them.

## The three lost pages

The suspected causes are right. Prototype A passes all three.

| Page | Cause | Estimated fix |
| --- | --- | --- |
| `MediaDevices-SecureContext.html` | `Navigator.mediaDevices` lacks `[SecureContext]` | One line of WebIDL |
| `GUM-empty-option-param.https.html` | A request for neither device resolves | About five lines, shared with the next page |
| `GUM-unknownkey-option-param.https.html` | Unknown names are ignored, so the request is empty too | The same check |

## Fake devices and timeouts

The dummy backend can provide them. It already returns a track for `getUserMedia`, but lists no devices, ignores constraints and sends no frames. It needs:

1. One fake microphone and one fake camera in `enumerate_devices`. Prototype B did this in about 15 lines.
2. Sizes, frame rates and other capabilities, so that constraints can fail.
3. A player that reports metadata, sends generated frames and silence, and ends with the stream. No prototype covers this.

GStreamer has a similar `set_capture_mocking`, but nothing calls it.

Setting `srcObject` to a stream delays the load event until the player reports data. The dummy player never does, so the load event never fires. `HTMLCanvasElement-getImageData-noframe.html` then hangs, and the runner reports a crash. Prototype C ended the delay when the stream is attached, which fixed the page. A stream can go without frames in other backends too.

Five pages time out now, for 55 seconds in total:

| Page | Seconds | Can it finish sooner? |
| --- | ---: | --- |
| `crashtests/enumerateDevices-after-discard-1` | 15 | Only with `contentWindow` on `<frame>`. The script throws first |
| `MediaStream-MediaElement-preload-none` | 10 | With a fake player |
| `MediaStreamTrack-MediaElement-disabled-video-is-black` | 10 | With a fake player |
| `MediaDevices-enumerateDevices-per-origin-ids` | 10 | Not found. It timed out with every prototype |
| `enumerateDevices-with-navigation` | 10 | Intermittent. With A it ran to the end and failed because the inactive promise had resolved |

The cause of the last page’s intermittent timeout was not found. A copy of its steps without WebDriver finished four times out of four.

Until there is a fake player, track state makes the runs slower. With `stop()`, `firstframe`, `srcObject` and `removetrack` get far enough to wait for the player, which adds 30 seconds.

## Upstream

On 22 December, the capture script code and WebIDL on Servo’s main branch were the same as in our series.

* [servo#49989](https://github.com/servo/servo/pull/49989), the draft above. A maintainer asked whether it follows Servo’s AI policy. No reply or review is visible.
* [servo#48020](https://github.com/servo/servo/pull/48020) adds `devicechange` for GStreamer. It awaits review, and has an open question about a leak. No page here needs it.
* [servo#48014](https://github.com/servo/servo/issues/48014) asks for `MediaStreamTrack.stop()`. Nobody is assigned.
* [servo#50945](https://github.com/servo/servo/issues/50945) proposes a Rust WebRTC backend, with audio and video in a later phase.

`codex/servo-screen-media` does not overlap. It adds CSS media queries for screen colour, and is already in the series as `screenmedia`.

## Plan

Pages are those that Firefox or Safari passes. “Measured” steps come from the prototypes. Line counts are estimates of added code without tests.

| Step | Pages | Lines | Depends on |
| --- | ---: | ---: | --- |
| 1. Shared tracks and streams | 11, measured | 550 | |
| 2. Separate preference and `[SecureContext]` | 1, measured | 20 | |
| 3. Permission check, entry checks and a test grant, based on servo#49989 | 4, measured | 350 | 1, 2 |
| 4. Fake devices, constraints and settings | 3–4, estimated | 600–900 | 1 |
| 5. Fake player for streams | 3–4, estimated | 400–700 | 4 |
| 6. Permissions policy | 1–3, estimated | 800–1,500 | 3 |
| 7. Audio output with a fake speaker | 5–6, estimated | 400–600 | 4, 6 |
| 8. `getDisplayMedia` with a fake screen | 2–6, estimated | 400–700 | 4–6 |

Steps 1 to 3 gain 16 pages. They also gain `GUM-deny.https.html`, which no other browser passes. They lose the two `not-allowed` pages until step 6. The prototypes made the permission check before the track changes, so step 1 has not been run alone. Its 11 pages should not need the check, because `getUserMedia` always resolves now. With real devices, step 3 also needs the fixes listed under Permission.

### Shared step

The [track](https://github.com/jonathanKingston/browser-engine-experiments/pull/304) and [recorder](https://github.com/jonathanKingston/browser-engine-experiments/pull/305) investigations need the same work, so propose it once, here:

* `MediaStreamTrack`: `stop()`, `readyState`, `enabled`, `muted`, `label`, the `ended`, `mute` and `unmute` events, basic `getSettings` and `getCapabilities`, and clones with their own id. Take `stop()` and the release of devices from servo#49989.
* `MediaStream`: `id`, `active`, the track events and `MediaStreamTrackEvent`, and clones with their own tracks. Also tell internal users, such as a recorder, when the tracks change.
* `canvas.captureStream`: turn on `dom_canvas_capture_enabled` for the experimental configuration, together with the load event fix above. Without the fix, `HTMLCanvasElement-getImageData-noframe.html` hangs in every run.

| Work | Pages here |
| --- | ---: |
| Track and stream state | 6 |
| Canvas capture and basic settings | 5 |

`stop()` also restores the assertion that two pages lose with WebRTC on. They are `MediaStreamTrack-transfer-to-shared-and-service-workers.https.html` and the `MediaStreamTrackHandle` page of the same name in `mediacapture-insertable-streams`. With A, their cleanup works and each passes two assertions of four. The rest need track transfer.

Canvas tracks still have no frames after this step. Recording and sending video need them, and that work is not included in the estimate.

Step 6 also covers 121 failing pages in `permissions-policy`. Firefox or Safari passes 12 of them, but eight also need payment requests or picture-in-picture. `allow` is not reflected on `<iframe>`, and `allowed_to_use_feature` accepts every feature. Treat this as its own project.

Leave these for later:

* **`HTMLMediaElement.captureStream`** needs GStreamer and partly `MediaRecorder`.
* **Track transfer** gains six pages that only Safari passes.
* **`ImageCapture`** gains up to three, also only in Safari.
* **Chromium proposals** gain none.

## Risks and gaps

* servo#49989 may change or be closed. Shrink our copy if it lands.
* `MediaStreamTrack` is shared with the WebRTC track and recorder work. Do step 1 before adding `addTrack` or `MediaRecorder`.
* The prototypes ran once each on one Linux machine, except for the hang, which repeated in three more runs. Only the 155 pages above were run.
* GStreamer was not tested with a page, a camera or the permission dialog. Servo runs device lookup on the script thread, which may block.
* The prototypes were not checked with `crown`, `idlharness` was not finished, and the fake labels are hard-coded.
* The comments in servo#49989 cite specification steps that were not checked here.
