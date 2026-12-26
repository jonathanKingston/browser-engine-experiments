**End a page process without cleaning up when the browser is gone.** The usual exit destroys what SpiderMonkey shares between threads while they still use it, so the process crashed.
