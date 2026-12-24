**Give a copied `Request` its own body.** `new Request(request)` shared the body stream, so reading one disturbed the other. A blob body that isn't in memory is still shared.
