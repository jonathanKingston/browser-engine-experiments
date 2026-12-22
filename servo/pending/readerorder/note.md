**Run overlapping IndexedDB readers in request order.** Start the next read-only batch after the previous one that shares an object store. Readers of separate stores still run together.
