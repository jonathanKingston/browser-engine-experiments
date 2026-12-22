**Run the service worker manager in its own process.** With `--multiprocess` it panicked at startup, because it could not request a pipeline namespace, and its process ended too early.
