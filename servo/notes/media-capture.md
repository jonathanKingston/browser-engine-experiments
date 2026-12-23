# Media capture

Stages 1280 to 1289 carry out the first three steps of the [media capture plan](webrtc-gap-capture.md). They give tracks and streams their state, put `navigator.mediaDevices` behind its own preference, and ask before opening a camera or microphone.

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

## How the permission check works

* `getUserMedia` asks for the microphone and then the camera, and opens nothing until both are allowed. It rejects with `NotAllowedError` when the answer is no, and with `NotFoundError` when a device is missing.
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

* **Nothing shows that capture is running.** This is a decision for servoshell.
* **`enabled = false` does not silence a track.** A page’s mute button would change its own state while the microphone keeps capturing. `muted` is always false, too, and no `mute`, `unmute` or `ended` events fire.
* **Revoking a permission does not stop a capture that is running.**
* **A prompt stays on screen after its page has gone.** Its answer has no effect.
* **The user answers per kind, not per device.** A request for both asks twice, and the dialog does not show which device will open.
* **Constraints can be ignored.** Plain numbers are treated as wishes. The GStreamer backend handles exact values badly, and such a request can now fail with `NotFoundError`.
* **Device lookup and opening run on the script thread.** A slow device blocks the page.

## Left out

* **Remembered device ids.** Ids last as long as the process and are not cleared with site data. Two processes give one origin different ids. Devices with the same name and kind share an id. `groupId` is empty. Fixing this needs storage per site in the embedder.
* **Remembered decisions.** An answer lasts until the document goes.
* **Delegation to frames from other sites.** It needs Permissions Policy, step 6 of the plan.
* **Internal users of a stream.** A recorder is not told when tracks change yet.
* **Frames from canvas tracks**, and settings of capture tracks other than `deviceId`.
* The web tests of servo#49989.

## Source

The permission check, the missing device error and the way a source leaves the GStreamer pipeline are based on [servo#49989](https://github.com/servo/servo/pull/49989) by Mrinal Joshi. The files are under the Mozilla Public License 2.0, as is Servo, and keep their notices. The pull request is an open draft from 17 November. A maintainer asked whether it follows Servo’s policy on AI contributions, and no reply is visible. The licence allows the reuse here. Settle that question before sending any of it upstream. Shrink these stages if the draft lands.

The adapted check differs in what it exposes and when, in handling late answers, and in the frames it allows.

## What was tested where

* Everything ran on Ubuntu 24.04 x86_64. macOS, Windows, Android and OpenHarmony were not tested or compiled.
* The final stage builds with the GStreamer backend (GStreamer 1.24.2), and the unit tests of the `servo-media-gstreamer` crate pass. Two of them are new and cover removing a source. **No real camera or microphone was used.** The WPT runs all use the dummy backend.
* Each step was measured on stage 1058, and all ten together on stage 1279. The rooting lint passes on the last stage. Before the rebase, every stage compiled and passed it on its own.
* The fake devices and the GStreamer backend were tried before the rebase only.
* The machine has no IPv6, which the runner’s HTTP/3 server needs, so the runs left that server out on all builds. No selected page passes or fails because of it.
* The runner read preferences from the unpatched checkout before. It now uses those of each stage, since Servo stops at a name it does not know.
* Comments in the patches cite specification steps that were not checked against the current text.
