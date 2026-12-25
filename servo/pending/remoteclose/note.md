**Close windows of other event loops.** `close()` did nothing for a window whose document runs in another event loop, and `closed` was wrong after it.
