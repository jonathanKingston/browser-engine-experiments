**Fire the `input` events of a drop before `dragend`.** They used to wait for a later task. Canceling `deleteByDrag` now only keeps the dragged text, so the drop still inserts it, as in Chromium.
