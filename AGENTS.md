# Working on patches

Read the target project’s guidance and the code around the change. Match its names, style and error handling. Reuse what’s there.

Keep each patch about one change. Leave unrelated cleanup and formatting alone. Preserve source credits and license notices.

Apply the series to a clean checkout. Run the same tests before and after each patch. Check individual failures, even when the total improves.

When upstream catches up, shrink or drop the patch. Document what still earns its place.
