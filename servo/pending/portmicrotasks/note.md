**Run microtasks after each listener of a message port.** The event was fired inside a script entry, so the settings stack was never empty and promises only settled after the last listener.
