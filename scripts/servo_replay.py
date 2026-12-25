"""A mitmproxy addon that answers every request from one recorded page load.

  mitmdump -s scripts/servo_replay.py --set recording=site.har --set tally=counts.json

Nothing reaches the network. A request the recording doesn't hold gets the answer recorded
for the same path with another query, since many pages add the time or a random number.
Anything else gets a 404, or with --set fill=true comes from the network and joins the recording. scripts/servo_sites.py starts this for each site it replays.

A page can get two answers from one address, such as a redirect that sets a cookie and
then the page. The proxy keeps no cookies, so it gives the last answer that succeeded.

A script can replace a page before the recorder has read it, and the recording then holds
that page's answer with no body. The proxy redirects its address to the page that came next.

The tally is written once the recording is read, and again when the proxy stops. A caller
can wait for the file before it sends a browser here.
"""
from collections import Counter
import json
from pathlib import Path

from mitmproxy import ctx, http
from mitmproxy.io import har

from servo_record import tidy


def spelled(address):
    """Servo escapes these characters in an address, and other browsers don't."""
    return address.replace("|", "%7C").replace("{", "%7B").replace("}", "%7D")


class Replay:
    def __init__(self):
        self.exact, self.near, self.counts, self.fetched = {}, {}, Counter(), []

    def load(self, loader):
        loader.add_option("recording", str, "", "HAR file to answer from")
        loader.add_option("tally", str, "", "where to write the number of requests answered")
        loader.add_option("fill", bool, False, "fetch what the recording lacks, and add it")

    def running(self):
        with open(ctx.options.recording, encoding="utf-8") as recording:
            entries = json.load(recording)["log"]["entries"]
        gone = None
        for entry in entries:
            # A request that got no answer is recorded without a status.
            if entry["response"]["status"] < 100:
                continue
            for message in (entry["request"], entry["response"]):
                # A recording joins the values of a repeated header with a line break, and may hold :status.
                message["headers"] = [{"name": header["name"], "value": value} for header in message["headers"]
                                      if not header["name"].startswith(":") for value in header["value"].split("\n")]
            try:
                flow = har.request_to_flow(entry)
            except Exception:
                # mitmproxy can't read every entry, such as a blob: address, which no browser asks a proxy for.
                continue
            request, response = flow.request, flow.response
            # The recorded length counts the bytes sent. The recording holds the decoded body, or none for a redirect.
            if "content-length" in response.headers:
                response.headers["content-length"] = str(len(response.raw_content))
            for answers, address in ((self.exact, spelled(request.pretty_url)),
                                     (self.near, spelled(request.pretty_url.split("?")[0]))):
                if (request.method, address) not in answers or 200 <= response.status_code < 300:
                    answers[request.method, address] = response
            # The first request is for the page, so its frame is the one whose pages follow each other.
            page = spelled(request.pretty_url)
            if entry.get("_resourceType") == "document" and entry.get("_frameref") == entries[0].get("_frameref"):
                if gone and gone[1] != page:
                    self.exact[gone] = http.Response.make(302, b"", {"location": request.pretty_url})
                lost = 200 <= response.status_code < 300 and "text" not in entry["response"]["content"]
                gone = (request.method, page) if lost else None
        self.done()

    def request(self, flow):
        request = flow.request
        address = spelled(request.pretty_url)
        found = self.exact.get((request.method, address))
        kind = "exact"
        if not found:
            found, kind = self.near.get((request.method, address.split("?")[0])), "near"
        self.counts[kind if found else "missing"] += 1
        if found or not ctx.options.fill:
            flow.response = found.copy() if found else http.Response.make(404)

    def response(self, flow):
        # mitmproxy calls this for its own answers too.
        if ctx.options.fill and flow.server_conn.timestamp_start:
            tidy(flow)
            self.fetched.append(flow)

    def done(self):
        if ctx.options.tally:
            with open(ctx.options.tally, "w") as out:
                json.dump({key: self.counts[key] for key in ("exact", "near", "missing")}, out)
        if self.fetched:
            path = Path(ctx.options.recording)
            whole = json.loads(path.read_text(encoding="utf-8"))
            whole["log"]["entries"] += ctx.master.addons.get("savehar").make_har(self.fetched)["log"]["entries"]
            self.fetched = []
            path.with_suffix(".new").write_text(json.dumps(whole), encoding="utf-8")
            path.with_suffix(".new").replace(path)


addons = [Replay()]
