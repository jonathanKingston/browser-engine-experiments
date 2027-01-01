`modes.py` verifies an immutable successful Servo build, then runs the mandatory
404-URL inventory twice in each process mode and all 26 tab cases in both modes.
It checks the observed content processes as well as the requested flags. Tab
cases run sequentially because both modes use the operating-system clipboard.
The inventory and the h2flow harness are hash-pinned; WPT expectation metadata is
empty. It uses the shared `/tmp/browser-engine-experiments-security-wpt.lock`
and waits for existing WPT listeners without stopping their owners.

Supply the successful build record, its full source-tree manifest, an object
repository containing that exact Servo tree, the matching complete resources,
the prepared h2flow checkout, the pinned WPT manifest, and a Python 3.11+
environment with WPT dependencies. Use a fresh output directory for each run.
`--preflight` verifies and stages inputs without starting a browser. A preflight
output is evidence only; use another fresh directory for the actual invocation.

```sh
python3.11 servo/bench/security-fixes/modes.py \
  --record BUILD.json --trees TREES.json --source-repo SERVO_OBJECT_REPOSITORY \
  --resources RESOURCES --wpt PREPARED_H2FLOW --manifest MANIFEST.json \
  --python WPT_PYTHON --stage MEASURED_STAGE --runner-stage ACTIVE_RUNNER_STAGE \
  --out FRESH_OUTPUT --no-save
```

The measured stage must have the identical full source map in active pins or
its pending `stage.json`. An explicit active runner alias is accepted only after
its process-mode semantics and exact WPT preference bytes match the measured
build. The original reports keep that runner label. Only
`run_info.browser_version` changes in separately hashed normalized report copies.
The binary is hardlinked or copied into `OUTPUT/servo/target/release/STAGE`, with
all resources at `OUTPUT/servo/resources`, so the tab helper resolves its files
correctly. Keep these staged inputs and the source inputs immutable until the
final provenance postcheck completes.

`--no-save` retains a prepared batch without changing the dashboard. Once the
measured full source map is active, `--save-prepared OUTPUT` rechecks the
completed evidence before invoking `servo_modes.py --save batch`. It refuses to
overwrite an existing batch. Runtime failures remain in the individual reports;
a complete report is not a claim that every test passed.

The historical `--resume-tabs PREVIOUS --out FRESH_OUTPUT --no-save` route is
restricted to the original wrapper and tab helper hashes plus the reviewed
Darwin process-group cleanup correction. It reuses four verified completed WPT
runs and reruns all tabs, retaining originals and the exact helper transition.
It deliberately rejects the later clipboard fixture correction; a clipboard
change cannot be described as a cleanup-only retry.

The clipboard case now uses Meta on macOS and Control elsewhere. HTML paste
parses and serializes a document, so native transfer may add a document wrapper
and encoding metadata. The case accepts only a bare wrapper and at most one
UTF-8 encoding declaration, then requires the exact `<b>bold</b>` body and
`bold` plaintext. Other nodes, attributes, or styles still fail, and invalid
wrappers retain raw and parsed diagnostics. This follows the
[HTML paste algorithm](https://www.w3.org/TR/clipboard-apis/#process-an-html-paste-event).
The original 50/52 tab result and modifier-only diagnostic are preserved
separately. No entry was added to `KNOWN`; all 26 expected outcomes remain the
same. The corrected case passed in both modes, and its actual parsing callback
passed 60 positive and negative content controls before the full matched runs.
