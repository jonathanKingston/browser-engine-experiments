**Send requests with a body to the network instead of a service worker.** The worker cannot see the body yet, so `fetch(event.request)` would send a form submission without its data.
