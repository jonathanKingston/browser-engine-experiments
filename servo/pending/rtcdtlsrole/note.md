**Report the DTLS role as soon as an answer settles it.** `getStats()` said `unknown` until the handshake was over. Patch `rtc` to keep the role for its statistics from the start.
