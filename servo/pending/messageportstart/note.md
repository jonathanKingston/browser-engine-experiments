**Queue the messages that waited for a port to start.** Setting `onmessage` or calling `start()` dispatched them at once, before script could add its next listener.
