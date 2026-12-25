**Check the integrity of a `blob:` script without crashing.** The integrity check reads the whole body, but the body of an in-memory blob was left empty and only sent in chunks. Send upstream.
