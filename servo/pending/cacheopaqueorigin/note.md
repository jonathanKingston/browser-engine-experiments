**Deny Cache Storage to opaque origins.** They have no storage key, so `has()`, `open()` and `delete()` reject with a `SecurityError`.
