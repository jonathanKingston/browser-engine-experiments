# Working on patches

Read the target project’s guidance and the code around the change. Match its names, style and error handling. Reuse what’s there.

Keep each patch about one change. Leave unrelated cleanup and formatting alone. Preserve source credits and license notices.

Apply the series to a clean checkout. Run the same tests before and after each patch. Check individual failures, even when the total improves.

When upstream catches up, shrink or drop the patch. Document what still earns its place.

## Servo WPT regressions

Follow [the regression workflow](.agents/skills/servo-wpt-regressions/SKILL.md) as each shard finishes.
Log every new loss and assign an owner immediately. Investigate while the run continues.
Keep its binary, resources, WPT files and expectations fixed. Use the shared build queue
to batch fixes and related controls separately. Hold affected merges until confirmed
regressions are resolved and verified. Report losses separately from net gains.
