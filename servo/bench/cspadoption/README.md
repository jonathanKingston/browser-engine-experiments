# CSP checks for adopted event handlers

`probe.py` serves `regression.html` from an ephemeral loopback server and runs it
in a fresh browser profile for each policy. The page's nonce authorizes its test
driver. The page creates and activates handlers itself; WebDriver only navigates
to it. No remote content or unbounded inputs are used. The large handler contains
a 128 KiB comment. Each test records every actual value, expected value and pass
status; each policy also records assertion and case counts.

The six policies enforce denial, report denial without blocking, allow inline
attributes, supply only a nonce, supply hashes without `unsafe-hashes`, or supply
hashes with `unsafe-hashes`. The hashed sources include ordinary, empty, tiny,
large and Window-forwarded handlers. A different replacement source is not
hashed. Nonces are placed on the tested elements too, confirming that a matching
nonce does not authorize an event-handler attribute.

Cases cover DOMParser, template, `createHTMLDocument`, inert clones, active import,
active assignment, getters and activation while inert, repeated getters and
activation after adoption, handler removal and replacement, active body/frameset
forwarding, ignored inert body forwarding, cross-document moves before and after
compilation, IDL functions, and active/inert/active getter transitions. Violation
counts, timing, directives and dispositions are checked. Previously checked or
compiled handlers retain Servo's existing semantics; the tests do not require
rechecking them in every later document. A denied replacement preserves the old
handler according to the synchronization algorithm, so the attempted replacement
and later compilation of the retained source can report separately.

Run the identical suite before and after the patch:

```sh
python3 servo/bench/cspadoption/probe.py --engine servo \
  --binary /path/to/baseline --source-tree BEFORE_TREE \
  --output .runs/cspadoption/probes/baseline.json
python3 servo/bench/cspadoption/probe.py --engine servo \
  --binary /path/to/candidate --source-tree AFTER_TREE \
  --output .runs/cspadoption/probes/candidate.json
python3 servo/bench/cspadoption/compare.py \
  .runs/cspadoption/probes/baseline.json \
  .runs/cspadoption/probes/candidate.json \
  .runs/cspadoption/probes/comparison.json
```

The comparison refuses changed fixtures, runners, policies, preferences,
expectations or assertion inventories, and lists each changed or remaining failed
assertion. Source-tree arguments are caller-supplied provenance; the runner hashes
the actual binary, runner and fixture. Servo's resource directory must be beside
the binary. The existing `scripts/servo_browser.py` wrapper enables experimental
web-platform features equally on both sides.

Run the explicit preference-off control with:

```sh
python3 servo/bench/cspadoption/probe.py --engine servo \
  --binary /path/to/candidate --source-tree AFTER_TREE \
  --pref compat_csp_adopted_handler_policy_enabled=false \
  --expect-deferred-check disabled \
  --output .runs/cspadoption/probes/preference-disabled.json
```

`--expect-deferred-check` changes only the expected behavior; it does not set a
browser preference. Disabling the compatibility policy should skip only deferred
checks. Active assignment checks, inert source retention, previously denied
handler state, and Window forwarding remain covered. This is a separate control,
not part of the identical before/after comparison.

Firefox can run the same page using `--engine firefox --binary /path/to/firefox`.
Its outcomes are a reference, not the oracle for every assertion. Firefox may
resynchronize attributes during adoption, reporting earlier, replacing compiled
callbacks and reactivating previously denied handlers in a permissive document.
These differences must remain visible in individual results. They do not justify
silently changing the narrowly scoped Servo preservation expectations.
