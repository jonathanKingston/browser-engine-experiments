**Resolve `perspective-origin` against the transform reference box.** It always used the border box, so with `transform-box: content-box` the vanishing point was off by the padding and border.
