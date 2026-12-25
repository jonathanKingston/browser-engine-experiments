**Count UTF-16 code units when canonicalizing whitespace.** Text with emoji could loop forever or panic. Deleting everything in an editing host still leaves one line break. Send upstream.
