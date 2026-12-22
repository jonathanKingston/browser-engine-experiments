# WebRTC data channels

The stages are `webrtcbackend`, `rtcnegotiation` and `rtcdatachannels`, in that order.

WebRTC stays off by default. The three focused pairs run the same 430 WebRTC, media capture and related pages with the standard preferences. All 6 page passes and 135 assertion passes stayed the same at every stage.

With `--pref=dom_webrtc_enabled=true` on both sides, the [comparison from `iteratorremoval` to `rtcdatachannels`](../results/controls/iteratorremoval-rtcdatachannels-pref.json.gz) gained 26 pages and 559 assertions. No page lost a pass and three assertions did. These runs are excluded from both the focused and full scores.

| Build | Pages | Assertions | Timeouts | Crashes |
| --- | ---: | ---: | ---: | ---: |
| `iteratorremoval` | 23 / 430 | 463 / 2,962 | 70 | 1 |
| [`webrtcbackend`](../results/controls/iteratorremoval-webrtcbackend-pref.json.gz) | 26 / 430 | 716 / 3,520 | 7 | 0 |
| [`rtcnegotiation`](../results/controls/webrtcbackend-rtcnegotiation-pref.json.gz) | 37 / 430 | 912 / 3,520 | 17 | 0 |
| [`rtcdatachannels`](../results/controls/rtcnegotiation-rtcdatachannels-pref.json.gz) | 49 / 430 | 1,019 / 3,520 | 15 | 0 |

* All three lost assertions are in `webrtc/RTCPeerConnection-onnegotiationneeded.html`. The page now stops at the missing `addTrack` and `addTransceiver` before they finish. Two of them pass on their own at `rtcdatachannels`. The third needs `addTransceiver`.
* Four pages that failed at once now time out. `RTCPeerConnection-setRemoteDescription-nomsid.html` and `protocol/msid-parse.html` wait for tracks, `getStats-remote-candidate-ufrag.html` needs statistics, and `protocol/dtls-fingerprint-validation.html` waits for a failure that `rtc` does not report.
* The rest of `RTCDataChannel-close.html` passes, but its negotiated case closes the connection after 100 ms, before it has opened, and times out. The same steps pass with a one second wait.

Both sides of each pair ran on Ubuntu 24.04 x86_64 with the dummy media backend. The runner recorded Servo’s commit as the WPT revision because it reads Git from the working directory. The saved reports use the pinned WPT revision that the tests came from.

The `rtcdatachannels` build also connected data channels to Chromium 159 on the same Linux machine, once with each browser making the offer and once with Chromium’s local addresses visible. Text, a 60,000 byte binary message and 100 ordered messages arrived intact in both directions, and the channel closed on both sides. Chromium hid its local addresses in the first two runs, so those connections relied on the address that Servo exposes. Hiding it will also need support for remote `.local` candidates. Firefox, Safari and connections between machines have not been tested.

Do not enable WebRTC by default with these stages. Known gaps:

* Pages can read the local IPv4 addresses of the machine from the candidates. Browsers replace them with mDNS names. Fix this first.
* There are no tracks, transceivers, statistics, ICE restarts or STUN and TURN servers. Remote `.local` candidates are ignored.
* `rtc` rejects an offer whose media sections have different ICE credentials. This accounts for 34 failures in `RTCPeerConnection-addIceCandidate.html`.
* `rtc` counts data as sent when the peer acknowledges it, so `bufferedAmount` falls late. Messages over 64 KiB fail.
* The comments cite steps of the WebRTC specification that have not been checked against its current text.
* The GStreamer backend only follows the interface change. It has been compiled but not tested. macOS and Windows have not been tested.

The same script code also ran on libwebrtc through `webrtc-sys` 0.3.42, once on each backend after `containershorthand`. libwebrtc passed 48 pages and 1,078 assertions, against 49 and 1,019 for `rtc`. It accepts offers with separate ICE credentials, updates `bufferedAmount` sooner and reports the fingerprint failure. It reported errors in the six pages that close a channel straight after sending. The release build grew by 25 MB instead of 5 MB. A channel label that is not UTF-8 aborted the process in a test outside the browser, and the build downloads a prebuilt library. The stages here use `rtc` alone. Reconsider libwebrtc before adding audio or video.
