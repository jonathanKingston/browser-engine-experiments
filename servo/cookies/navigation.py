import json


def main(request, response):
    """A page that tells its opener or parent which cookies its request had."""
    cookies = request.headers.get(b"Cookie", b"").decode("latin-1")
    return ([(b"Content-Type", b"text/html"), (b"Cache-Control", b"no-store")],
            "<script>(window.opener || window.parent).postMessage({cookies: %s}, '*');</script>"
            % json.dumps(cookies).replace("<", "\\u003c"))
