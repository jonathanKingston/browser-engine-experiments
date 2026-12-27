"""Check if JetStream loads its resources. Stop before timing a test.

    python3 servo/bench/jetstream-startup.py --source .runs/ext/JetStream \
        --browser before=OUT/servo/target/release/cancelledconnections-optimized \
        --browser after=OUT/servo/target/release/connectionlimit-optimized --out FILE

Use --observe-fetch to count rejected fetches and retries inside the page.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import servo_benchmarks as bench
from servo_benchmarks import perfrun

OBSERVE = """
  const fetchResource = window.fetch;
  const attempts = new Map();
  window.fetch = async function (resource, options) {
    const n = (attempts.get(resource) || 0) + 1;
    attempts.set(resource, n);
    if (n > 1) ++stats.retries;
    try {
      const response = await fetchResource.call(window, resource, options);
      if (!response.ok) ++stats.httpErrors;
      return response;
    } catch (error) {
      ++stats.rejected;
      throw error;
    }
  };
"""

STARTUP = """
(() => {
  const stats = {rejected: 0, retries: 0, httpErrors: 0};
  /* observe */
  function finish(error) {
    const counter = window.JetStream && window.JetStream.counter;
    window.__done({ready: !error, error, stats, total: counter && counter.totalResources,
                   loaded: counter && counter.loadedResources});
  }
  // The benchmark page catches initialization failures before unhandledrejection.
  addEventListener("DOMContentLoaded", () => {
    const initialize = window.JetStream.initialize;
    window.JetStream.initialize = function () {
      return initialize.apply(this, arguments).catch(error => { finish(String(error)); throw error; });
    };
  });
  addEventListener("JetStreamReady", () => finish(null));
  addEventListener("unhandledrejection", event => finish(String(event.reason)));
})();
"""


class Handler(bench.Handler):
    def do_GET(self):
        self.server.clients.append(self.client_address)
        super().do_GET()


def check(name, index, observe):
    with perfrun.serve(0) as server:
        server.clients = []
        try:
            job = bench.job("jetstream")
            job["timeout"] = 30
            result = perfrun.run_one(name, job, server.server_port, index)
        finally:
            server.shutdown()
    data = next((e["data"] for e in result["events"] if e["kind"] == "done"), {})
    if not observe:
        data.pop("stats", None)
    return {"browser": name, "round": index, "status": result["status"],
            "requests": len(server.clients), "connections": len(set(server.clients)), **data}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", action="append", required=True, metavar="NAME=PATH")
    parser.add_argument("--source", type=Path, default=bench.ROOT / ".runs/ext/JetStream")
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--observe-fetch", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    source = bench.git(args.source, "rev-parse", "HEAD")
    if source != bench.SOURCES["jetstream"]:
        parser.error(f"Check out {bench.SOURCES['jetstream']} in {args.source}")
    names = bench.browsers(args.browser, args.out.resolve().parent)
    perfrun.MOUNTS["/jetstream/"] = args.source
    perfrun.Handler = Handler
    perfrun.HARNESS += STARTUP.replace("/* observe */", OBSERVE if args.observe_fetch else "")
    perfrun.group_rss_mb = lambda pgid: 0
    with args.out.open("x") as out:
        setup = {"date": date.today().isoformat(), "source": source, "machine": bench.machine(),
                 "browsers": {name: bench.browser_version(name) for name in names},
                 "builds": bench.build_names(names), "observeFetch": args.observe_fetch}
        print(json.dumps(setup), file=out, flush=True)
        for index in range(args.rounds):
            start = index % len(names)
            for name in names[start:] + names[:start]:
                sample = check(name, index, args.observe_fetch)
                print(json.dumps(sample), file=out, flush=True)
                print(sample, flush=True)


if __name__ == "__main__":
    main()
