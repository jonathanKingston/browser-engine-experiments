**Keep `::part()` from matching the host of its own tree.** `::part(x)` on its own is `*::part(x)`, and `*` doesn’t match the host in a style sheet of its shadow tree. `:host::part(x)` still does.
