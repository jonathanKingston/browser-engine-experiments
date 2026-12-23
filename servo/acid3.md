# Repeat Acid3 on one Servo build

Use the [replay instructions](README.md#replay-a-patch) to build the selected stage once on Linux or macOS. Keep the replay at that stage and use a clean, full WPT checkout at the revision in [pins.json](pins.json). Stop other jobs using the same WPT ports.

From the tracking repository root, set `STAGE` to the built stage and adjust the two checkout paths if needed.

```sh
out=.runs/servo-pair
wpt=.runs/servo-wpt-tests
python3 scripts/servo_acid3.py --out "$out" --wpt "$wpt" \
  --stage "${STAGE:?Set STAGE to the built stage}" --evidence ".runs/acid3-$STAGE"
```

Use a new evidence directory for each pair. The script checks the staged source trees and runs [the Servo WPT runner](../scripts/servo_wpt.py) twice in sequence. The invocations share one newly generated WPT manifest. Each starts a new browser with [experimental features and temporary storage](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/browsers/servo.py#L99-L122). The script checks the binary's SHA-256 before and after each invocation and verifies the numbered page, visual page and reference against the pinned WPT files.

Read `summary.json` alongside the two raw reports and logs. Each `.sha256` file identifies the executable. The summary records the platform, report hashes, failed test numbers and separate visual outcomes. Numbered confirmation requires two completed harnesses, each passing exactly one instance of every test from `Test 0` through `Test 99`, on the same platform and binary. A visual failure remains a failure even with two perfect numbered runs. Each `.raw.log` holds the screenshots of a failed comparison: `python3 scripts/servo_pictures.py LOG --out DIR` writes the test picture, the reference and their difference, and counts the pixels that differ. [Why the pictures fail](notes/acid-reference-pictures.md) gives the cause on stage 1210. An incomplete or mismatched report invalidates the pair. Keep results from different platforms separate. These focused checks do not change the full WPT scores.
