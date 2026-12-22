# Embedded objects at stages 883–885

The switch to child documents in stage 852 exposed two SVG sizing and cropping failures. It also let a synchronous error handler repeatedly move the same object back to its old location and prevent the page from completing its load. The pinned editing crash test now finishes, and the rendering changes restore both original reference matches. Each [focused comparison](../results/focused.md) uses the same 472 unmodified URLs on macOS arm64.

A separate local HTTP server exercised 108 object lifecycles. All requests and final states matched the builds before the cycle fix, including successful third responses. In nine persistent failures only the third error notification was suppressed. A script that counts on a third identical error to trigger a fourth synchronous retry at the same position will no longer receive that notification. Changing the resource or retrying asynchronously remains possible.
