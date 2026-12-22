# Pending baseline 824 to final 859 validation

These controls bind to the [corrected05 source kit](../linux-replay-824-corrected05/README.md)
on frozen #177 `27f90f73264f94795f101110dc5c53fd5432648c`. Baseline is
`collectionattributes` at 824; final is `wdcaret` at 859. No compile, Acid3,
WPT or pixel results are included or transferred from an earlier build.

All 13 files in `urls/` and the 34 earlier files in `original-selections/`
remain byte-identical to corrected04. The original filename
`run-argumentobjectroot.txt` remains an archival launch-list name; it is not
the baseline name for the new Mac job. The new job uses the separate union
below at both exact endpoints.

| Control input | Count | Purpose |
| --- | ---: | --- |
| `urls/combined-all.txt` | 2,759 | Preserved prior integration selection |
| `urls/objectchild03-controls.txt` | 2 | Preserved receiver-call controls |
| `original-selections/collectionattributes.txt` | 457 | Exact original stage-824 selection, with original relative URL IDs |
| `collectionattributes-leading-slash.txt` | 457 | Same IDs prefixed with one slash for execution |
| `integration-union.txt` | **3,185** | Deduplicated union for both baseline 824 and final 859 |

The former 2,761 URLs and the 457 original824 URLs overlap at 33 IDs, adding
424 distinct URLs. The existing lists are not rewritten. `counts.json`
retains their original 13 counts and digests; `integration-counts.json` records
the new inputs and union. Execution IDs add one leading slash to the original
relative IDs, including the two receiver controls, preserving queries and
variants. The supplied collectionattributes receipt preserves
its historical source boundaries without attributing those results to Servo875.

`per-step-controls.json` binds the earlier focused selections to proposed
fresh predecessor/after source identities, with every new pair pending.
Htmlpop originally shared an 181-URL measurement with objectchild. Those URLs
can seed new separate pairs but do not establish individual historical
attribution. Weakcursor's 17 controls must run at its new nameditem→weakcursor
boundary; earlier identity/retention observations included namedidentity
already. Filtercss and classcss each remain a joint multi-component stage.

Use one shared build queue. Hold each binary, resources, preferences, WPT
checkout and expectations fixed throughout its batch. Save raw reports and
logs, compare individual assertions as well as page statuses, and report
lost passes, crashes, missing assertions, timeouts and other losses separately
from gains. Grouped integration results do not replace per-patch evidence.

Require two clean `/acid/acid3/numbered-tests.html` 100/100 runs on the same
release binary. Track `/acid/acid3/test.html` separately and retain original
test/reference PNGs and pixel-difference counts. Record all Acid3 resource
hashes, viewport and font environment. `WPT-SHA256SUMS` preserves the three
original page digests and is not a complete resource manifest. Measure the
baseline first; repeat on macOS before merging. Every new source/platform
result remains pending until those exact runs complete.
