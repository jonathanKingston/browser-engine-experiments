"""Compare identical runs without counting focused checks as full-browser gains."""
import argparse
import json
from pathlib import Path
import statistics
from run import pixels


def key(row):
    return row["round"], row["n"], row["mode"], row["kind"], row["variant"]


def metrics(row):
    samples = row["samples"]
    output = {name: statistics.median(s[name] for s in samples)
              for name in ("setter_ms", "sync_flush_ms", "host_to_screenshot_ms")}
    for name in ("direct", "raster"):
        output[name + "_us"] = statistics.median(
            sum(log["us"] for log in s.get("preparation", {}).get(name, [])) for s in samples)
        output[name + "_calls"] = [len(s.get("preparation", {}).get(name, [])) for s in samples]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    a, b = [json.loads((p / "all.json").read_text()) for p in (args.before, args.after)]
    aa, bb = [{key(row): row for row in data["runs"]} for data in (a, b)]
    if aa.keys() != bb.keys():
        raise SystemExit("Run cases differ; rerun identical cases before comparison")
    records = []
    for k, ar in aa.items():
        br = bb[k]
        if [(r["id"], r["state"]) for r in ar["samples"]] != [(r["id"], r["state"]) for r in br["samples"]]:
            raise SystemExit("Sample sequence differs")
        folder = f"r{k[0]}-n{k[1]}-{k[2]}"
        records.append({"case": list(k), "before": metrics(ar), "after": metrics(br),
                        "before_initial_preparation": ar.get("initial_preparation"),
                        "after_initial_preparation": br.get("initial_preparation"),
                        "before_fresh": ar["incremental_vs_fresh"], "after_fresh": br["incremental_vs_fresh"],
                        "before_geometry_fresh": ar["geometry_equal"], "after_geometry_fresh": br["geometry_equal"],
                        "geometry_between_builds": ar["before_geometry"] == br["before_geometry"],
                        "pixels_between_builds": pixels((args.before / folder / "updated.png").read_bytes(),
                                                        (args.after / folder / "updated.png").read_bytes())})
    args.out.write_text(json.dumps({"before_identity": a["identity"], "after_identity": b["identity"],
                                    "launch_medians": records}, indent=2) + "\n")


if __name__ == "__main__":
    main()
