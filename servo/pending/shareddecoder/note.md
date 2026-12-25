**Decode shared memory.** `TextDecoder` and `TextDecoderStream` refused a `SharedArrayBuffer` and views of one. The bytes are copied first, because another thread can write to them.
