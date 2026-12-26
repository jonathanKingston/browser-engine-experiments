"""Cold remote-opener identity controls, separate from the frozen lifecycle suite."""
import argparse
import json
from pathlib import Path

import diagnose


diagnose.CASES = [
    {"name": "same-cold-opener-identity", "sandbox": "allow-scripts allow-same-origin allow-top-navigation", "expect_closed": True},
    {"name": "opaque-cold-opener-identity", "sandbox": "allow-scripts allow-top-navigation", "expect_closed": True},
    {"name": "cross-cold-opener-identity", "sandbox": "allow-scripts allow-same-origin allow-top-navigation", "cross": True, "expect_closed": True},
    {"name": "opaque-disowned-identity", "sandbox": "allow-scripts allow-top-navigation", "disowned": True, "expect_closed": True},
]

diagnose.PROBE = """
const cfg = CONFIG;
const mark = value => {
  console.log('CLOSE_IDENTITY ' + cfg.id + ' ' + JSON.stringify(value));
  fetch(cfg.events + '?id=' + encodeURIComponent(cfg.id) + '&data=' +
    encodeURIComponent(JSON.stringify(value)), {mode:'no-cors', keepalive:true}).catch(() => {});
};
const kind = value => value === null ? 'null' : value === undefined ? 'undefined' : 'window';
let first, second, third, fourth;
const snapshot = {stage:'identity'};
try {
  first = parent.opener;
  second = parent.opener;
  snapshot.beforeKind = kind(first);
  snapshot.beforeEqual = first === second;
  top.close();
  snapshot.immediateClosed = top.closed;
  third = parent.opener;
  fourth = parent.opener;
  snapshot.afterKind = kind(third);
  snapshot.afterEqual = third === fourth;
  snapshot.retainedEqual = first === third;
} catch (error) { snapshot.error = String(error); }
mark(snapshot);
try { if (first) first.postMessage({case:cfg.id, ...snapshot}, '*'); }
catch (error) { mark({stage:'post-error', error:String(error)}); }
"""


if __name__ == "__main__":
    args = argparse.ArgumentParser(add_help=False)
    args.add_argument("--output", type=Path, required=True)
    options, _ = args.parse_known_args()
    diagnose.main()
    path = options.output / "comparison.json"
    result = json.loads(path.read_text())
    result["driver_sha256"] = result.pop("harness_sha256")
    result["harness_sha256"] = diagnose.digest(__file__)
    result["scope"] = "Cold remote-opener identity observations; no forced GC or unsupported flags"
    result["limits"] = [
        "A true equality between two null or undefined values is not a passing live-opener identity check.",
        "Fetch milestones can be cancelled by teardown; browser messages and raw console logs supplement them.",
        "No garbage collection was forced. This checks identity across repeated getters and close, not all GC paths.",
    ]
    path.write_text(json.dumps(result, indent=2) + "\n")
