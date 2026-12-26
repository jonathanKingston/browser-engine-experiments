# Bounded text-balancing checks

These fixtures accompany the pending `balancework` patch. They explicitly enable
`layout_css_text_wrap_style_enabled`; Servo's default leaves that feature off.
Use Python 3.11 or newer for the browser runner.

Run the same command on explicit baseline and candidate binaries, keeping their
source trees and SHA-256 hashes with the results:

```sh
python3 servo/bench/balancework/integration.py --binary /path/to/servo --output /path/to/integration.json
python3 servo/bench/balancework/integration.py --binary /path/to/servo --disable-balance --output /path/to/disabled.json
python3 servo/bench/balancework/relayout/run_corpus.py --binary /path/to/servo --label candidate --out /path/to/relayout-results
cargo run --offline --release --manifest-path servo/bench/balancework/component/Cargo.toml
python3 -m unittest discover -s servo/bench/balancework/relayout -p test_run_corpus.py
```

The integration page runs 31 cases on one reused element and compares each with
a newly laid-out clone. It covers threshold crossings, forced breaks, first-line
style, positive/negative and hanging indents, preserved whitespace, punctuation,
manual hyphens/kerning, cloned edges, clamps/ellipsis, vertical writing, disabling
and re-enabling balance, and rebuilding after `display:none`. Empty, tiny-width
and huge-width cases are included. Geometry tolerance scales with the values.
Three uniform-word negative hanging-indent cases also require less than half
the variance of ordinary wrapping with the same line count. This scaled bound
allows font rounding and catches the original draft's
positive-only search error. The disabled control checks that the preference
removes balance support and every layout still matches a fresh clone.

The frozen relayout corpus reuses the review's exact 16 saved pages, seeds and
hashes. Its adapter invokes the unchanged `scripts/servo_fuzz.py --relayout`
oracle. Eight cases are generic layout; eight target balancing, including three
paragraphs above the fallback threshold. It is a reproducible bounded corpus,
not a random coverage or conformance claim.
The adapter exits unsuccessfully for layout failures, missing cases or duplicate
executions. Four isolated tests exercise that behavior without launching a browser.

The component fixture checks algorithmic work and invariants independently of
browser timing; see its [README](component/README.md). Its synthetic cloned-edge
case records a known quality limitation rather than calling it a passing
conformance check. Source extraction preserves MPL notices and is verified
against both exact source trees.

`wpt.py` is a small adapter around the existing `scripts/servo_wpt.py`; it accepts
the same arguments and writes normal WPT reports. It enables the preference in
the stage's own preferences file and locks the shared standard WPT ports for the
run. Run it from the repository root using the build's Python environment. If
older runners already occupy the ports, wait for those owners to finish. Do not
terminate their processes or treat startup errors as engine results. The paired
selection and full reports are in `servo/results/balancework`.

These checks do not measure performance. In particular, component wall times
printed during concurrent work are informational. Segment visits establish the
bounded algorithmic work; prior review timings apply to the earlier draft.
