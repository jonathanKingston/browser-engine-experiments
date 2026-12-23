"""A mitmproxy addon that answers every request from one recorded page load.

  mitmdump -s scripts/servo_replay.py --set recording=site.har --set tally=counts.json

Nothing reaches the network. A request the recording doesn't hold gets the answer recorded
for the same path with another query, since many pages add the time or a random number.
Anything else gets a 404. scripts/servo_sites.py starts this for each site it replays.
"""
from collections import Counter
import json

from mitmproxy import ctx, http, io


class Replay:
    def __init__(self):
        self.exact, self.near, self.counts = {}, {}, Counter()

    def load(self, loader):
        loader.add_option("recording", str, "", "HAR or mitmproxy file to answer from")
        loader.add_option("tally", str, "", "where to write the number of requests answered")

    def running(self):
        for flow in io.read_flows_from_paths([ctx.options.recording]):
            if isinstance(flow, http.HTTPFlow) and flow.response:
                request = flow.request
                # The first answer wins, as the page saw it first.
                self.exact.setdefault((request.method, request.pretty_url), flow.response)
                self.near.setdefault((request.method, request.pretty_url.split("?")[0]), flow.response)

    def request(self, flow):
        request = flow.request
        found = self.exact.get((request.method, request.pretty_url))
        kind = "exact"
        if not found:
            found, kind = self.near.get((request.method, request.pretty_url.split("?")[0])), "near"
        self.counts[kind if found else "missing"] += 1
        flow.response = found.copy() if found else http.Response.make(404)

    def done(self):
        if ctx.options.tally:
            with open(ctx.options.tally, "w") as out:
                json.dump({key: self.counts[key] for key in ("exact", "near", "missing")}, out)


addons = [Replay()]
