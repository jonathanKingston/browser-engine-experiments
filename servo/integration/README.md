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
object, XML and SVG files match the kit’s reviewed before and after hashes. The loader keeps
the image code from stages 502 and 530. The Linux stack that lacked it timed
out in all three #84 invalid PNG runs. Keep this regression open until matched
repeats verify both event order and fallback. No integration test authorizes a
merge.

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
URLs. The objects, raster and parsing lists add 768. The remaining XML and font controls add 70. Compare the first five
against `iframesvg` and the combined selection against `zerometrics`. Keep the
earlier reports available to isolate changes introduced by the second group. For each list, pass
the same path to both invocations of `servo_wpt.py --urls`. Keep each raw JSON
and its log with the same stem. Set `GIT_DIR` and `GIT_WORK_TREE` to the WPT
checkout for the runner process so it records the correct revision.

Run the [regression workflow](../../.agents/skills/servo-wpt-regressions/SKILL.md)
as each pair finishes. For example, with the reports in `.runs/evidence`:

```sh
python3 scripts/servo_regressions.py \
  --baseline clampbutton .runs/evidence/clampbutton/dom.json \
  --candidate iframesvg .runs/evidence/iframesvg/dom.json \
  --urls servo/integration/urls/dom.txt --owner integration \
  --suspect "$(git rev-parse HEAD)" --out .runs/evidence/ledger/dom
```

Any missing report or inventory mismatch blocks the batch. Keep repeats in
new directories. Leave the original counts unchanged. Run the [Acid3 pair](../acid3.md)
using the copied verifier at the final stage and report the visual test separately.
The numbered gate requires 100/100 twice per platform on a fixed binary. Hold
affected PRs for confirmed regressions and outstanding platform checks.
