**Let a new channel take the id of one that closed before connecting.** The old channel reset the stream once the peers connected, which closed the new one. Patch `rtc`.
