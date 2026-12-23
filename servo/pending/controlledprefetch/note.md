**Do not prefetch resources for a controlled document.** The response of a service worker is not in the HTTP cache, so the worker got each request twice.
