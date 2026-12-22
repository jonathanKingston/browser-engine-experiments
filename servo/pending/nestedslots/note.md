**Restyle nested slotted content when a slot is reassigned.** The nodes assigned to a slot are not its descendants, so moving it to another slot left them with stale `::slotted()` styles.
