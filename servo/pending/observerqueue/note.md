**Only queue mutation observers that have records.** Creating an observer also put it on the pending list. That ran it one pass too early, before the `slotchange` events that should come first.
