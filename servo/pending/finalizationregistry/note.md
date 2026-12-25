**Clean up after finalization registries.** `FinalizationRegistry` callbacks ran only when another task happened to follow. Each registry now queues a task on its global, and exceptions are reported.
