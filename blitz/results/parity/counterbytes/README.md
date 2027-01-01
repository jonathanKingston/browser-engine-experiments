# Counter representation bytes: fresh internal evidence

Fresh paired run completed 2026-12-26T05:27:17.284996+00:00. The identical 23 integration tests changed from 8 passing and 15 expected failures to 23 passing. Each baseline failure is reviewed in baseline-failure-review.json. All five DOM mutation/fresh-layout/CPU-paint cases completed on the candidate.

The identical 727-URL WPT focus has 338 passing and 389 failing pages on both sides. Named assertions: 1129 passing and 271 failing on each side. There are no status changes or regressions; existing failures remain failures. This covers the recorded active baseline, not a newer-main composition, full suite or sanitizer run.

The 64 KiB limit applies to each representation. Authored prefixes/suffixes and aggregate generated content are outside it. Built-in configured fallback and ordinary marker affixes are exercised. Baseline named tests stop at their first assertion failure; all candidate tests complete.

summary.json/checkpoint.json identify the patch, fixture and indexed trees. WPT run_info contains the upstream pin; archived binary hashes and separate runtime overlay patches identify these patched builds. The unchanged common/active drivers are included; observation/ contains the separate launcher and postprocessing scripts. No historical runtime outcome was imported. dependency-files.json is a newly verified 396-file archive/overlay inventory, not the original historical manifest.

Two raw reports and six logs are gzip-compressed with mtime 0. Raw originals, four exact binaries, full rendered output trees, workspace sources, dependencies and WPT resources remain in the paths listed by binaries.json and archives/*/metadata.json. These large artifacts are referenced, not copied into this packet. WPT binaries embed private workspace paths; this is not a portable binary bundle.

For integration, preserve existing pending.csv rows and add only pending-row.csv's counterbytes row. The packet includes the matching focus/counterbytes.txt.gz and normal stages/changes CSVs. No shared repository was edited and no dashboard finding was marked resolved. The fix remains unmerged.
