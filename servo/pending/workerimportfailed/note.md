**Remember imports that fail during an update check.** The new worker’s `importScripts()` then throws a `NetworkError` instead of fetching the script again.
