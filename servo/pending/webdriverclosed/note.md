**Stop waiting for a window that has closed itself.** WebDriver waited up to five minutes for the browsing context of a listed window. Return `no such window` once the embedder has removed it.
