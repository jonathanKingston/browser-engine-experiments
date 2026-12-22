**Reject service worker requests from closed windows.** Their event loop no longer runs the task that would settle the promise.
