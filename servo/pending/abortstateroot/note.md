**Root the object store state restored by an aborted upgrade.** Mark the saved indexes as traced and keep them rooted until the store owns them again. Nothing allocates while they are held today.
