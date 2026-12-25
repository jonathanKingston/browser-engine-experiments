**Don't parse declarative shadow roots in documents that a script creates.** `document.write()` into a document from `createHTMLDocument()` or `new Document()` made them. Send upstream.
