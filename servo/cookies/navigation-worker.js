// A service worker that answers navigations in the way that its URL asks for.
const kind = location.search.slice(1);
onactivate = event => {
  if (kind == "preload")
    event.waitUntil(registration.navigationPreload.enable());
};
onfetch = event => {
  if (kind == "pass")
    event.respondWith(fetch(event.request));
  else if (kind == "copy")
    event.respondWith(fetch(new Request(event.request, {credentials: "include"})));
  else if (kind == "preload")
    event.respondWith(event.preloadResponse);
};
