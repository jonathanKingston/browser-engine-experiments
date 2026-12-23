"""mitmproxy addon for scripts/servo_pageload.py. Load it before the playback script.

It logs every answered request as one JSON object per line. The page-load test
reads the log to count, for each load, what the recording answered and what it
had no copy of.

It also undoes one difference between browsers. Firefox, which made the
recordings, sends a bar in a path as the page wrote it. Chrome and Servo send
%7C, and the playback script matches the exact path. A request for a path the
recording holds with a bar gets the recorded spelling before it is matched.
"""
import json

from mitmproxy import ctx, http, io


def recorded(files):
    """The recorded paths that have a bar, by their host and the escaped path that names them too."""
    found = {}
    for name in files:
        with open(name, "rb") as file:
            for flow in io.FlowReader(file).stream():
                if isinstance(flow, http.HTTPFlow):
                    path = flow.request.path.partition("?")[0]
                    if "|" in path:
                        found[flow.request.pretty_host, path.replace("|", "%7C")] = path
    return found


class Replayed:
    def __init__(self):
        self.bars = None

    def load(self, loader):
        loader.add_option("replayed_log", str, "", "File that gets one line per answered request.")

    def request(self, flow):
        if self.bars is None:
            # The first request comes after every option is set.
            self.bars = recorded(ctx.options.alt_server_replay)
        path, mark, query = flow.request.path.partition("?")
        if (flow.request.pretty_host, path) in self.bars:
            flow.request.path = self.bars[flow.request.pretty_host, path] + mark + query

    def response(self, flow):
        if ctx.options.replayed_log:
            line = {"url": flow.request.pretty_url, "status": flow.response.status_code,
                    "replayed": flow.is_replay == "response"}
            with open(ctx.options.replayed_log, "a") as log:
                log.write(json.dumps(line) + "\n")


addons = [Replayed()]
