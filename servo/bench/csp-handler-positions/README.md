# CSP handler reporting positions

This bounded local probe checks 13 cases under each of an enforcing HTTP policy
and an HTTP report-only policy. It uses `scripts/servo_browser.py` to navigate a
fresh Servo process for each policy. A nonce-authorized external script performs
all DOM operations; WebDriver does not create or invoke the handlers.

```sh
python3 servo/bench/csp-handler-positions/run.py \
  --binary /path/to/servo \
  --output .runs/csp-handler-positions/baseline.json
```

Run the identical command with the candidate binary and a separate output path.
This functional probe uses an ephemeral loopback server and does not require the
build lock or the standard-port WPT lock.

The output retains every assertion and observed violation, HTTP report payloads,
browser logs, binary SHA-256 and the exact served HTML, external script and
expectations in a sibling `.fixtures` directory. Binary source trees must be
recorded separately. A failed assertion or incomplete run exits nonzero, so an
expected failing baseline is still a completed measurement when its JSON says
`done: true` for each mode.

The cases cover original-parser handlers on two different lines; external-script
`document.write`, `setAttribute`, `innerHTML` and `insertAdjacentHTML`; handler
replacement; empty, tiny, multiline and approximately 8 KiB sources; and function
assignment as an allowed control. Each non-function case checks one creation-time
report, repeated clicks, and functional outcomes. Removal checks that later
clicks neither execute the previous handler nor report it again. The replacement
case checks the old and new assignments separately.

Expected external-script line numbers and candidate columns are derived directly
from unique `// @position NAME` markers in the saved script. Allowed columns cover
the receiver, property/operator and call-expression positions, because script
engines expose different bytecode locations. The `innerHTML` assignment also
permits the start of its right-hand `markup(...)` expression, derived from that
token in the marked source line. Exact observed columns remain in the result for
paired comparison. Parser-created handlers strictly require line
zero and column zero or one. Their observed `sourceFile` is retained without
introducing a new URL-reporting expectation.

This probe does not test or claim to fix inert-handler adoption. It does not
replace official WPT or source-provenance checks. HTTP report bodies are recorded
for diagnosis; strict report counts concern `securitypolicyviolation` events.

To inspect fixtures without launching a browser:

```sh
python3 servo/bench/csp-handler-positions/run.py \
  --fixtures-only --output .runs/csp-handler-positions/fixture-check.json
```
