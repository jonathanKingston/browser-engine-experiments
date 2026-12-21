# Linux integration controls

This private test branch starts at the formatted stage 564 build, `clampbutton`.
[The manifest](series.json) records the exact input commits, source patch hashes,
order, and the new tree after each patch. The numbers in this directory apply
only to this batch. The source PRs and the saved full runs stay independent.

The baseline includes #54 at `7e136400`, #63, #67 and the #75 verifier.
The first candidate at `66798e73` adds the two history fixes from #54 at `33c074d2`, then #64,
#65, #66, #69, #70, #72, #73, #74, #78 and #80. The flex changes retain the
newer baseline calculations. The column patch omits a formatting change already
in #63. Conditional hiding uses bit 24 alongside MathML's bit 23.

Stage 457 already implements #76. The second candidate adds #83 with its
adapted loader from `d45b3d43`, the #84 getter, #86 XML
matching, the kit’s provisional SVG text count candidate and #87 zero-size
font metrics. This run stops at PR #87. The kit’s XML edits match #86. The
object, XML and original SVG edits matched the kit’s before and after hashes.
The first Linux build of that kit failed at the SVG whitespace getter. Commit
`11b76409a7b684064456a94c22ce340c6057dc02` dereferences the pinned
Stylo return value. All added and removed lines now match the separately
published text-count patch at `73cdb49954d44d77fbdcbaf8b990d2a69e854784`. The loader keeps
the image code from stages 502 and 530. The Linux stack that lacked it timed
out in all three #84 invalid PNG runs. Keep this regression open until matched
repeats verify both event order and fallback. No integration test authorizes a
merge.

## Linux evidence

The separate [full Linux run](full/README.md) uses the same integrated binary.
The [download and embedded content investigations](investigations/README.md)
include isolated controls, source locations and a pending SVG test batch.

The [report](linux/README.md) separates the main selection from the additional
controls and records each unresolved case. Review the [ledger](linux/regressions.tsv)
alongside the [per-batch results](linux/batches.json) before considering any merge.

[Build records](linux/builds.json) identify the three executables and the failed
first attempt. On the final executable, both [Acid3 runs](linux/acid3/summary.json)
passed all 100 numbered tests. Both visual comparisons failed with the same
image hashes. The [raw reports and logs](linux/acid3) are preserved together.
These focused checks leave the full scores unchanged.

## Replay

Run `python3 scripts/servo_integration.py --out .runs/runner` in a clean checkout
of the test commit. Use the resulting copy of the scripts for the [standard
Servo replay](../README.md#replay-a-patch). It has its own pins and does not
write into the published score directories. Use Rust 1.99.1 and a full clean
WPT checkout at the pinned revision. Build one stage at a time in a dedicated
directory and save the three executables.

```sh
out="$PWD/.runs/linux"
runner="$PWD/.runs/runner/scripts"
for stage in clampbutton iframesvg zerometrics
do
  python3 "$runner/replay_servo.py" --out "$out" --through "$stage" --build --jobs 4
  sha256sum "$out/servo/target/release/$stage"
done
```

Use the same four workers for both sides. Run each of the [nine lists](urls)
serially on the pinned product. The lists include the exact selections for the
ten Linux PRs, the history comparison, the 67 earlier full-run flags, crash
and font repeats, and nearby controls. They are disjoint. The original five lists cover 2,241
URLs. The objects, raster and parsing lists add 768. The remaining XML and font controls add 70. Compare
`dom`, `paint`, `columns1` through `columns3` and `objects` against
`iframesvg`. Compare all nine against `zerometrics`. Keep the
earlier reports available to isolate changes introduced by the second group. For each list, pass
the same path to both invocations of `servo_wpt.py --urls`. Keep each raw JSON
and its log with the same stem. Set `GIT_DIR` and `GIT_WORK_TREE` to the WPT
checkout for the runner process so it records the correct revision.

A tenth [follow-up list](followup.txt) adds 88 Linux controls on all three
binaries. Its [sources](followup.json) are the two URLs still missing from the
SVG text selection and 86 still missing from #89’s 97 flagged pages.
Only the URL selection carries over from the earlier full run. Keep this
comparison separate from the original nine batches.

Run the [regression workflow](../../.agents/skills/servo-wpt-regressions/SKILL.md)
as each pair finishes. This example uses the reports in `.runs/evidence`.

```sh
python3 scripts/servo_regressions.py \
  --baseline clampbutton .runs/evidence/clampbutton/dom.json \
  --candidate iframesvg .runs/evidence/iframesvg/dom.json \
  --urls servo/integration/urls/dom.txt --owner integration \
  --suspect 66798e7318759e3b91185c198592756d8a595859 --out .runs/evidence/ledger/dom
```

Any missing report or inventory mismatch blocks the batch. Keep repeats in
new directories. Leave the original counts unchanged. Run the [Acid3 pair](../acid3.md)
using the copied verifier at the final stage and report the visual test separately.
The numbered gate requires 100/100 twice per platform on a fixed binary. Hold
affected PRs for confirmed regressions and outstanding platform checks.
