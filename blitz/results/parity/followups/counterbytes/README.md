# Counter representation byte limit

[Patch 47 snapshot](../../../../../servo/bench/security-review/drafts/blitz-counter-bytes-current.patch) limits each
counter representation to 64 KiB before expanding symbols or padding. It applies
after the composed follow-up tree `10313b0490f345241e33a1a13ee2b36bb2dd47c4`, with
the same patched Stylo and Taffy. [Checkpoint metadata](checkpoint.json) records
the exact source and candidate trees.

The old repetition limit did not bound the output bytes: a long pad or symbolic
symbol could be copied almost 1,000 times. The new check includes all additive
terms and the representation already present before padding. Failed generation
discards partial text and uses the existing fallback. Marker prefixes and
suffixes retain their author-specified values; generated `counter()` text omits
those affixes as before.

[CSS Counter Styles 3](https://drafts.csswg.org/css-counter-styles-3/#generate-a-counter)
allows fallback for representations longer than 60 Unicode codepoints. The byte
limit exceeds this required minimum, including four-byte UTF-8 characters. This
uses permitted fallback behavior and introduces no specification departure or
new preference.

## Validation

The standalone candidate is validated on macOS arm64 with Vello CPU rendering.
The same 26 named integration tests (23 new, three existing) went from **11 pass /
15 fail** to **26 pass / 0 fail**. Each baseline failure was inspected: it stops
on the expected oversized-output assertion. [Per-case results](integration.csv)
and the [before](before-integration.log.gz)/[after](after-integration.log.gz) logs
preserve these failures. All five mutation/fresh-layout/paint tests pass after
the patch, including marker-only updates without generated counter text.

The paired WPT reports each contain **349 passing and 378 failing pages**, with
**1,129 passing and 271 failing named assertions**. All 727 URL results and all
1,400 ordered assertions are unchanged; there are no timeouts, skips, crashes
or errors. These existing failures are retained, not counted as passes. The
empty [changes list](changes.csv) and the raw
[before](before-wpt.json.gz)/[after](after-wpt.json.gz) reports preserve the exact
comparison. [Summary](summary.json), [commands and source checks](validation.json),
[dependency resolution](dependencies.json) and [binary hashes](binaries.json)
record the measured build. WPT's embedded version is the upstream pin; the
checkpoint/source trees identify the actual patched build.

The first WPT invocation rejected `--renderer cpu` before executing any URL.
Its [log](before-wpt-invalid-renderer.log) and
[metadata](validation-invalid-invocation.json) are excluded from engine results.
The [recorded continuation](resume.py) reused the completed baseline builds,
used the correct `vello-cpu` CLI renderer for both runs and completed the pair.
The continuation is archived in its original form as run evidence; use the
permanent runner below for a fresh reproduction with the corrected argument.

The added integration tests use Blitz's HTML/CSS parser, generated text, inside
and outside list markers, layout and Vello CPU painting. They cover all symbol
algorithms; configured built-in fallback; partial-output rollback; cumulative
additive/padding output; exact byte boundaries; Unicode; empty symbols; and
integer extremes. Five tests change values, descriptors or stylesheet text after
initial layout, cross the byte limit in both directions, and compare text,
markers, geometry and pixels with a freshly parsed document.

The identical existing WPT selection contains 727 URLs: 443 counter-style pages,
260 list pages and 24 CSS2 generated-counter pages. Page and individual assertion
changes were compared separately from the new regression tests. These
focused results do not change the saved full-run score.

This validates patch 47 on the recorded composed follow-up tree. It has not been
merged or validated on a newer main tree here. The active security finding should
remain open until integration is verified. No sanitizer result is claimed.

The byte budget applies to one counter representation. Author prefixes/suffixes,
literal content and concatenated representations are not an aggregate content
quota. Controls cover a large author prefix and three individually valid
representations totaling more than 64 KiB. Author-defined fallback chains and
the older repetition-limit fallback behavior remain pre-existing limitations.

The [original-pin runtime diagnostic](attribution-original.json) uses a 66-byte
symbol at list value 1,000. The original pin copies that symbol once. It has no
authored-counter renderer (the marker is `□`) and no generated counter text.
The multiplying symbolic/numeric/alphabetic paths come from
`coverage/0004-generated-counters.patch`; unchecked padding and additive expansion
come from `coverage/0015-counter-descriptors.patch`. This confirms local
attribution; it is not a successful upstream byte-budget check. The fixture and locked dependencies
are recorded with the result.

## Reproduce

Use a disposable repository checkout and a new combined replay. This reporting
branch keeps the measured patch outside the follow-up manifest; copy its archived
bytes to the runner's expected path in that disposable checkout. Apply the existing follow-ups in order,
stopping before `counter-bytes` if patch 47 is already in the manifest:

```sh
cp servo/bench/security-review/drafts/blitz-counter-bytes-current.patch blitz/patches/followups/0047-counter-bytes.patch
python3 scripts/replay_parity.py --out .runs/counterbytes --through vertical
python3 - <<'PY'
import csv, sys
from pathlib import Path
sys.path.insert(0, 'scripts')
from replay_parity import RESULTS, apply_step
for step in csv.DictReader((RESULTS / 'followups/stages.csv').open()):
    if step['stage'] == 'counter-bytes':
        break
    apply_step(Path('.runs/counterbytes/blitz').resolve(), step)
PY
python3 blitz/bench/counter_bytes.py \
  --workspace .runs/counterbytes \
  --output .runs/counterbytes-pair \
  --wpt .cache/wpt-full-c154e12b61df783fb65da501f1b414c4a35db3bb
```

The runner verifies all three starting trees, applies the test-only part first,
runs the same integration/WPT cases on both versions, and advances the workspace
to the candidate. Logs, source hashes, the test inventory and per-case changes
are saved in the output directory. It uses the shared build and WPT locks to
coordinate concurrent validation. A private copy-on-write target cache can be
supplied with `--target-dir`; the source workspace and target must belong to this
run. Omit `--wpt` only when intentionally running the integration subset.

The separate [bounded attribution fixture](../../../../bench/counter_attribution.rs)
can be copied unchanged to `tests/blitz-tests/examples/counter_attribution.rs`
and run using `cargo run --offline --locked --release -p blitz-tests --example
counter_attribution`. Use the original pin's locked dependencies when checking
that pin. Its missing authored-counter support must not be described as a
successful byte-limit implementation.

The [source manifest](source-artifacts.json) is preserved unchanged. [Snapshot path mappings](snapshot-paths.json) locate its 29 byte-identical artifacts in this reporting branch, including the original documentation as `README.source.txt`. This README adapts only links and reproduction instructions; raw measurements are unchanged.
