# Working on patches

Read the target project’s guidance and the code around the change. Match its names, style and error handling. Reuse what’s there.

Keep each patch about one change. Leave unrelated cleanup and formatting alone. Preserve source credits and license notices.

[Replay each patch](servo/README.md#replay-a-patch) on a clean checkout. Run the same focused tests before and after it. Include a reproducer, negative cases and nearby behavior that should stay unchanged. Check individual failures even when the total improves. Independent reviews and component tests can run in parallel.

When a patch makes layout depend on something new, make changes to it trigger layout too. Check every path that builds or rebuilds the box, and clear what the old state leaves behind.

Test changes as well as first load. Change the page from script, then compare with a fresh layout. `scripts/servo_fuzz.py --relayout` does this.

Try huge, tiny and empty values. Scale tolerances with the input.

Before calling a bug ours, find the cause and try a smaller page on the unpatched pin.

If a patch knowingly departs from a specification, add a preference that turns that off. List both in `servo/notes/specification-differences.md`.

Before opening or carrying a Servo backport, [check the upstream fix and the pin](servo/README.md#prefer-an-upstream-servo-fix). When upstream catches up, shrink or drop the patch. Document what still earns its place.

## Testing a batch

Use GStreamer and libwebrtc for every browser build, including local headless checks, focused and full WPT runs, site compatibility tests and benchmarks. Pass `--media-stack gstreamer --webrtc libwebrtc` to both `scripts/replay_servo.py` and `scripts/servo_wpt.py`. Verify both backends on each build. If either is unavailable, stop the browser test and report the missing dependency. Never fall back to dummy media or `rtc`. Keep using synthetic camera and microphone inputs.

Start with fast local headless tests where they cover the behavior. Record the source trees, binary hashes, build options and test revision. Use fresh profiles and match settings across builds. Wait for the test’s completion signal and record it. For visual tests, wait for the final frame after all required resources load. Verify that each capture belongs to the expected page and frame, including the reference. Missing or unsupported checks do not count as passes.

Once the focused checks pass, combine compatible patches on the same pins. Record the patch order and exact combined tree. Run the combined set of focused tests against that tree and the unchanged baseline. Split the batch to isolate any regression.

Share full builds across the batch. Keep all required native tests, WPT runs, performance comparisons and release checks for each build configuration. Run timed comparisons without competing work. Reuse results only when the inputs and settings match. Focused results never change the full-suite score.

## Engine progress

For verified changes, save the evidence with the existing harness and follow the [dashboard checks](.github/pages/README.md#local-checks). Regenerate the edition from Git and review the results before publication. Never edit scores by hand or replace historical runs.

Update the dated changelog for significant results and the In development section when work changes status. Link public issues or pull requests and distinguish pending experiments from active stages.

## Scope and examples

Keep public work focused on the engine, web standards and generic embedding. Leave application UI and policy to the embedder. Keep test drivers and fixtures out of production paths.

Use public references and self-contained examples. Do not name, link to, describe or hint at unreleased projects, private plans, internal consumers or private affiliations. Check code, documentation, tests, dashboards, commit messages, issues and pull requests, including links, logs and screenshots.
