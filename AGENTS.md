# Working on patches

Read the target project’s guidance and the code around the change. Match its names, style and error handling. Reuse what’s there.

Keep each patch about one change. Leave unrelated cleanup and formatting alone. Preserve source credits and license notices.

Apply the series to a clean checkout. Run the same tests before and after each patch. Check individual failures, even when the total improves.

When a patch makes layout depend on something new, make changes to it trigger layout too. Check every path that builds or rebuilds the box, and clear what the old state leaves behind.

Test changes as well as first load. Change the page from script, then compare with a fresh layout. `scripts/servo_fuzz.py --relayout` does this.

Try huge, tiny and empty values. Scale tolerances with the input.

Before calling a bug ours, find the cause and try a smaller page on the unpatched pin.

If a patch knowingly departs from a specification, add a preference that turns that off. List both in `servo/notes/specification-differences.md`.

Before opening or carrying a Servo backport, [check the upstream fix and the pin](servo/README.md#prefer-an-upstream-servo-fix). When upstream catches up, shrink or drop the patch. Document what still earns its place.

## Scope and examples

Keep public work focused on the engine, web standards and generic embedding. Leave application UI and policy to the embedder. Keep test drivers and fixtures out of production paths.

Use public references and self-contained examples. Do not name, link to, describe or hint at unreleased projects, private plans, internal consumers or private affiliations. Check code, documentation, tests, dashboards, commit messages, issues and pull requests, including links, logs and screenshots.
