**Send and show the `priority` of data channels.** It was ignored, and the other peer always got the default. Patch `rtc` to pass it on, but not to send in its order. libwebrtc does both.
