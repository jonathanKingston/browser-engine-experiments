**Let blank windows fire `pagehide`.** The initial `about:blank` document never fires `pageshow`, so it was not marked as showing, and closing or removing it fired only `unload`.
