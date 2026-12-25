**Submit coordinates only for real clicks on image buttons.** `click()` gave coordinates relative to the page. It now gives `0,0`, and an event from script uses its own location.
