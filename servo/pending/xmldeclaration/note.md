**Don't turn the XML declaration into a node.** `<?xml …?>` is not a processing instruction. One that comes later in the document is an error. A byte order mark can come before it.
