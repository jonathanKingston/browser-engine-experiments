# Current3177 full process-mode pair

All four 404-page runs on each exact endpoint have identical named statuses:
392 OK and 12 PASS pages; 3,141 PASS and 118 existing FAIL subtests. There are no
lost passes, persistent changes, mode differences or varying rows. Two existing
cookie failure messages contain different random values; their statuses are
unchanged. [The named comparison](main3177-to-candidate-comparison.json) retains
all failures and raw details.

The candidate passes all 52 tab checks. The original baseline passes 51/52;
its `locks-after-redirect` constructor failed because the WebDriver address was
in use. The retained startup log and separate 12/12 diagnostic repetitions are
in [the core packet](../baseline-startup-classification.json). This is not scored
as an engine improvement, and the original failure remains unchanged.

[run-driver.json](run-driver.json) verifies identical fixtures, expectations,
preferences, resources and commands. The package independently rehashes all 96
input/evidence proof entries and all 8,289 archived files. Both frozen input
repositories, exact 404 selection/manifests, raw/normalized reports, logs, source
and binary records are retained in `evidence.tar.gz`; [packet.json](packet.json)
maps each member back to its original path and hash. Staged binaries/resources
are omitted. No dashboard result or active pin is changed by this packet.

The measured tabs helper remains SHA `b40fcacf…`. The later constructor cleanup
change is documented separately under [startup-tooling](../startup-tooling/README.md)
and does not relabel these results.

`evidence.tar.gz` (41 MB) is left out of `main` to keep clones small. It is in [the original branch](https://github.com/jonathanKingston/browser-engine-experiments/blob/49dc940bca6d105f460ce6f920aaa8dd86b6991f/servo/results/security-integration/current3177/modes/evidence.tar.gz), and `packet.json` has its hash.
