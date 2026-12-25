**Fire `pageswap` and `pagehide` in the initial `about:blank` before its first navigation.** The document was replaced without `pageswap`, and `pagehide` came after its listeners were gone.
