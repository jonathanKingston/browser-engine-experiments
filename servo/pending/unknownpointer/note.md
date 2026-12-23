**Reject pointer ids that don't exist.** `setPointerCapture()` ignored them instead of throwing `NotFoundError`. Releasing capture of a mouse without a pressed button no longer throws.
