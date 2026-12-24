**Reject WebAssembly streaming with the error of the body.** `compileStreaming()` and `instantiateStreaming()` always rejected with an `AbortError` when reading the response failed.
