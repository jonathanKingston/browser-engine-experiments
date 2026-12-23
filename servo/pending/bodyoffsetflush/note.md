**Update style for `offsetTop` and `offsetLeft` on the body.** They returned 0 without a style update, so a transition that relied on it never started.
