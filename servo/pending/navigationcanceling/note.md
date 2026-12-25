**Cancel navigations when a page asks for that.** `window.stop()`, a new navigation and `document.open()` left an earlier navigation running at the constellation, so its document could still appear.
