**Leave a stream locked after reading all its bytes.** Releasing the reader let script read a body that `Response.text()` or `Cache.put()` had already used.
