# ReportingObserver source positions

This separate two-case probe leaves the existing `run.py` / `probe.js` fixtures
unchanged. It uses an HTTP `report-to` directive and a `ReportingObserver` for
`csp-violation` reports on trustworthy loopback HTTP. It does not configure an
endpoint or claim report delivery.

```sh
python3 servo/bench/csp-handler-positions/report_observer.py \
  --binary /path/to/servo \
  --output .runs/csp-lines/baseline-observer.json
```

Run the same fixtures against the candidate with a separate output path. There
are two cases and 48 assertions per policy, 96 total when each expected report
arrives. Enforcing and HTTP report-only policies use separate fresh browsers.
The ephemeral server needs neither the heavy-build nor the standard-port WPT lock.

The original-parser handler has no executing script caller. Its observed report
body must have `sourceFile`, `lineNumber` and `columnNumber` all null. The matching
DOM event retains the document URL with line and column zero. The external-script
`setAttribute` case must preserve the actual script URL and line, with column
positions derived from the receiver, method and call tokens on the uniquely
marked assignment line.

Both cases check one DOM event and one observer report before clicks, no duplicate
report after repeated clicks or removal, correct policy disposition and blocked
resource, and the expected execution result. The JSON preserves raw observer
bodies, DOM events and every assertion. Exact served fixtures and binary SHA-256
are retained beside the output. Source provenance must be recorded separately.

Use `--fixtures-only --output PATH` to inspect the generated fixture without a
browser. A completed failing baseline exits nonzero while retaining `done: true`.
