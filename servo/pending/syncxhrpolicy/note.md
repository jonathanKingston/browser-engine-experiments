**Apply the `sync-xhr` permission policy.** A frame whose `allow` attribute turns `sync-xhr` off could still make synchronous requests. They now throw a `NetworkError`.
