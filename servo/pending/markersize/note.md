**Resolve the used size of an outside `::marker`.** `getComputedStyle()` returned `auto` for the width and height, because the computed `display` is `inline`. Drop when upstream does this.
