# WebCodecs video

The stages from `webcodecsvideobackend` to `webcodecsvideocolors` add `VideoDecoder` and `VideoEncoder` for VP8, VP9, AV1 and H.264. They use the GStreamer elements that are installed, and no new crates.

The four focused pairs use the 1,706 URLs of the [earlier WebCodecs pairs](../README.md#webcodecs), on Linux x86_64 with GStreamer 1.24.2. Both builds of each pair have the GStreamer media backend, because the dummy one has no codecs. Do not compare them with the earlier pairs: `webcodecsaudiodecoder` passes 100 WebCodecs URLs with GStreamer and 99 without.

| Through stage | WebCodecs URLs passing, of 375 | Priority URLs, of 123 | Passing assertions |
|---|---:|---:|---:|
| `webcodecsaudiodecoder` | 100 | 48 | 2,109 |
| `webcodecsvideodecoder` | 118 | 48 | 2,403 |
| `webcodecsh264decoder` | 136 | 50 | 2,527 |
| `webcodecsvideoencoder` | 259 | 94 | 3,315 |
| `webcodecsvideocolors` | 267 | 96 | 3,323 |

No WebCodecs URL is lost and none crashes. The two lost URLs, `the-history-interface/001.html` and `idbtransaction-oncomplete.any.worker.html`, are [intermittent without these patches](../README.md#webcodecs).

Two more checks used an earlier version of these patches, when `main` had 848 stages. The 213 video codec pages gave the same outcomes in four runs with every stage. With `dom_webcodecs_h264_enabled` off, 651 pages, including all of `webcodecs`, had the same outcomes with and without `webcodecsh264decoder`.

To replay a pair, pass `--media-stack gstreamer` to `replay_servo.py --build`. The results depend on the installed plugins. These had `vpx`, `aom`, `libav`, `openh264` and `x264`. The H.264 encoders and decoders may need patent licences, and `x264` is GPL, so `openh264enc` is preferred to it.

Known gaps:

- H.265, `alpha: "keep"`, spatial layers, temporal layers for AV1 and H.264, and quantizers for H.264 report as unsupported. AV1 encoding is 8-bit only.
- H.264 decoding cannot start at a recovery point without an IDR picture. GStreamer's `avdec_h264` loses that frame and reports an error. The four `videoDecoder-h264-sei` URLs fail.
- `av1enc` and `openh264enc` do not write colors into the stream. A decoder without `decoderConfig.colorSpace` guesses them, which fails the last check of `full-cycle-test` for AV1 and H.264.
- `VideoEncoder` rejects H.264 above the size, rate or bitrate of the level in the codec string. The levels of VP9 and AV1 do not limit anything.
- Configuring a `VideoEncoder` again starts a new encoder, so the next frame is a key frame.
- Hardware codecs are selected if they are installed, for decoding only. None were available to test.
