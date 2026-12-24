**Report when a navigation was redirected.** `redirectStart` and `redirectEnd` were always 0, because each hop of a navigation started new timing data. They stay 0 if any hop was on another origin.
