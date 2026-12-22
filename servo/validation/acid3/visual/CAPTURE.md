# Optional separate PNG capture on the original Mac

Skip this step when both raw images are available. The original #75 reports contain digests, which cannot recover PNG bytes. Keep them unchanged. In a separate direct lane on the same Mac, use the original release, runtime resources, environment, fonts and clean pinned WPT checkout. Keep the original evidence folder read-only. Verify the original binary and source record first.

The snippet below is for a separate manual run. It follows [the private driver](https://github.com/jonathanKingston/browser-engine-experiments/blob/0154b43103606cbdd7791fad48a1460af8f4dadf/scripts/servo_wpt.py) with local raw event logging. It uses the pinned WPT Servo product, which supplies its own 800 × 600 window request, experimental flag, temporary storage and `resources/wpt-prefs.json`. It preserves the bytes returned by the browser. Do not use desktop screenshots or resave the PNGs.

In Bash set `out`, `wpt`, `pair` and `kit` to absolute paths for the original replay, WPT checkout, #75 evidence and this kit. Set `scratch` to a separate existing directory and `stage` to the exact recorded name. Use the verified #75 `urls.txt`. No other jobs should hold the WPT ports.

```bash
set -euo pipefail
shots=$(mktemp -d "$scratch/acid3-png.XXXXXXXX")
echo "$shots"
engine="$out/servo"
binary="$engine/target/release/$stage"
certs="$wpt/tools/certs"
capture_digest=$(shasum -a 256 "$binary" | cut -d ' ' -f1)
test "$capture_digest" = "$(cut -d ' ' -f1 "$pair/first.sha256")"
test "$(git -C "$wpt" rev-parse HEAD)" = c154e12b61df783fb65da501f1b414c4a35db3bb
mkdir "$shots/meta"
(
  cd "$engine"
  export GIT_DIR="$(git -C "$wpt" rev-parse --absolute-git-dir)"
  export GIT_WORK_TREE="$wpt" PYTHONDONTWRITEBYTECODE=1 RAYON_NUM_THREADS=3
  unset GH_TOKEN GITHUB_TOKEN GITHUB_CONTEXT CARGO_REGISTRY_TOKEN
  "$engine/.venv/bin/python" -B -c '
import os, resource, sys
a,b = resource.getrlimit(resource.RLIMIT_NOFILE)
if a < 8192:
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(8192, b if b > 0 else 8192), b))
sys.path.insert(0, os.environ["GIT_WORK_TREE"] + "/tools")
import localpaths
sys.path.insert(0, os.environ["GIT_WORK_TREE"])
from wptrunner import wptrunner
sys.exit(wptrunner.main())' \
    --product=servo --headless --no-install-fonts --no-manifest-download \
    --no-fail-on-unexpected --no-restart-on-unexpected --no-pause-after-test \
    --tests "$wpt" --metadata "$shots/meta" --run-info "$wpt" \
    --ca-cert-path "$certs/cacert.pem" --host-key-path "$certs/web-platform.test.key" \
    --host-cert-path "$certs/web-platform.test.pem" --binary "$binary" --webdriver-binary "$binary" \
    --binary-arg=--pref=network_http_proxy_uri= --binary-arg=--pref=network_https_proxy_uri= \
    --browser-version "$stage" --log-wptreport "$shots/capture.json" --log-raw "$shots/raw.jsonl" \
    --log-mach=- --log-mach-level=warning --reftest-screenshot=always \
    --processes 2 --include-file "$pair/urls.txt" --manifest-update \
    --test-types testharness reftest crashtest wdspec test262 --
)
test "$capture_digest" = "$(shasum -a 256 "$binary" | cut -d ' ' -f1)"
printf '%s  %s\n' "$capture_digest" "$stage" > "$shots/capture.sha256"
python3 -B - "$shots" <<'PY'
import base64, hashlib, json, pathlib, sys
from urllib.parse import urlsplit
root = pathlib.Path(sys.argv[1])
events = map(json.loads, (root/"raw.jsonl").open())
[event] = [e for e in events if e["action"] == "test_end" and e["test"] == "/acid/acid3/test.html"]
actual, relation, ref = event["extra"]["reftest_screenshots"]
assert relation == "=="
for key, entry, name in (("test.html", actual, "acid3"), ("reference.sub.html", ref, "acid3-ref")):
    assert urlsplit(entry["url"]).path == "/acid/acid3/" + key
    png = base64.b64decode(entry["screenshot"], validate=True)
    assert hashlib.sha1(png).hexdigest() == entry["hash"]
    with (root/(name+".png")).open("xb") as target:
        target.write(png)
PY
python3 -B "$kit/acid3_visual.py" "$pair" "$shots/acid3.png" "$shots/acid3-ref.png" \
    --capture-sha256 "$capture_digest"
```

The separate capture is supplementary. If either PNG digest differs from the original pair, retain the discrepancy. Never substitute the supplementary report for either original result. This procedure has been reviewed against the pinned source. It has not been executed on macOS.
