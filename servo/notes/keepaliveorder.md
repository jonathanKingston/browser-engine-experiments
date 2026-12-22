# Keepalive quota ordering

The 64 KiB keepalive quota test sends a full-size body followed by one more byte. Registering both in asynchronous network tasks let the later request count against the earlier one. In one failing run the first request reported that there were too many in-flight keepalive requests. The failure occurred intermittently on both earlier and later builds.

Register each request before scheduling its network task. Count only the unfinished entries before it in the same pipeline. Drop its record when the task finishes or is cancelled. This keeps the limit at 64 KiB and preserves the existing fetch path for callers outside the resource thread.

## Measurements

Both macOS arm64 builds use the same WPT checkout and dummy media backend. The first ends at `hoverretarget` in #256. The second adds only `keepaliveorder`.

| Selection | Before | After |
| --- | ---: | ---: |
| 30 beacon and keepalive pages | 20 passed | 21 passed |
| Six extra runs of the four quota pages | 22 of 24 passed | 24 of 24 passed |
| Six extra runs of the basic beacon page | 5 of 6 passed | 6 of 6 passed |

The [30-page comparison](../pending/keepaliveorder/focused.json.gz) gained three assertions on `beacon-basic.https.window.html`, one each for ArrayBuffer, Blob and string bodies. Nothing else in the comparison changed. Five timeout pages and one error remain.

The extra runs alternated build order. Before the change the [slow-3 quota case](../results/batches/hoverretarget-keepaliveorder-keepaliveorder-2.json.gz) failed in runs 2 and 6. The other [four runs](../results/batches/hoverretarget-keepaliveorder-keepaliveorder-1.json.gz) passed. The [basic beacon page](../results/batches/hoverretarget-keepaliveorder-beaconroll-2.json.gz) failed in run 2 and [passed](../results/batches/hoverretarget-keepaliveorder-beaconroll-1.json.gz) in the other five. Each link stores one copy of an identical set of page and assertion outcomes. These are focused checks on intermittent behavior. They do not establish a full-suite gain.
