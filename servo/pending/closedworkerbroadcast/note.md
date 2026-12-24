**Ignore broadcasts from a worker that is closing.** `BroadcastChannel.postMessage()` after `close()` now does nothing. The matching check for inactive documents is still missing.
