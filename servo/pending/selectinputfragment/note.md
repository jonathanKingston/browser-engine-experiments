**Ignore `<input>` when parsing the contents of a `<select>`.** `select.innerHTML = '<input>'` reported the parse error but still inserted the element.
