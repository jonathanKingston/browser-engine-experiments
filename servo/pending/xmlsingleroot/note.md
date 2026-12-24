**Reject XML with content outside its root element.** A second root element or stray text was added to the document. `responseXML` is now `null` and `DOMParser` returns an error document.
