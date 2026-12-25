**Send the messages that a worker posted before `close()`.** A message to a port waits for a task to route it, and a closing worker drops its tasks. Drop when upstream routes messages at once.
