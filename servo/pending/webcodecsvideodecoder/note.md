**Decode video.** Add `VideoDecoder`. It reports a codec as unsupported if no installed GStreamer element decodes it, which is always so with the dummy media backend.
