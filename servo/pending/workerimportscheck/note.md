**Compare imported scripts when a service worker is updated.** `update()` only looked at the main script. It now also finds changes in scripts from `importScripts()` and in static module imports.
