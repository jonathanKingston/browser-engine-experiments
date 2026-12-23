addEventListener('activate', event => event.waitUntil(clients.claim()));
addEventListener('message', event => event.ports[0].postMessage(
    `${event.source.type} ${new URL(event.source.url).search || '?page'}`));
