**Use the ID of the service worker client for Web Locks.** `navigator.locks.query()` made up an ID of its own, so it never matched `Client.id`.
