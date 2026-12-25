"""A mitmproxy addon that makes a recording fair to Servo, and makes sure it gets saved.

Servo can't show AVIF pictures and doesn't ask for them. A site that picks the format from the
request would put them in the recording, so this asks for the other formats only.

Safari fetches a page's fonts without CORS, so it sends no Origin header. Servo needs CORS for a font from another
origin, as CSS Fonts says, and many servers allow it only when they see that header. This adds it.

mitmproxy writes no recording at all if it can't decode one body. Some trackers send plain JSON marked as gzip.
"""
page = {}


def request(flow):
    accept = flow.request.headers.get("accept", "")
    if "image/avif" in accept:
        flow.request.headers["accept"] = ",".join(part for part in accept.split(",") if "image/avif" not in part)
    place = flow.request.headers.get("sec-fetch-dest")
    if place == "document":
        # The Referer of a font is its stylesheet, so this remembers the page.
        page["origin"] = f"{flow.request.scheme}://{flow.request.pretty_host}"
    elif place == "font" and "origin" not in flow.request.headers and page:
        flow.request.headers["origin"] = page["origin"]
        flow.request.headers["sec-fetch-mode"] = "cors"


def tidy(flow):
    # The request has been sent by now. A browser could not have decoded such a response either.
    for message in (flow.request, flow.response):
        try:
            message and message.content
        except ValueError:
            message.headers.pop("content-encoding", None)


response = error = tidy
