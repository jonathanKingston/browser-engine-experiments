# Counter representation byte limit on the active series

**Recovery status:** the source, fixture and reproducer are recovered exactly, but this checkout has not activated `counterbytes` in `pending.csv`. A fresh identical active-series pair is required before activation. The historical completed measurements below remain distinct from new source-only verification. Their original raw reports, binaries and dependency inventory are unavailable; missing historical links are listed in the [recovery manifest](recovery/original-packet/RECOVERY.json). The [source recovery addendum](recovery/SOURCE-RECOVERY-ADDENDUM.md) verifies every current dependency file and the exact 727-page selection.

This patch applies immediately after the `panics` batch, to Blitz tree
`a64656b7069d7145af8f53fd4f54a2bb93d12b78`, with Stylo
`fd81a01dc3cfe989119789628e4f1dfa24c39cbe` and Taffy
`d3dfe786c4bfdc987f84bfff21893d998a435b2b`. It does not import the optional
follow-up series. The recovered [pending row](recovery/original-packet/pending-wiring.patch) would activate this batch
for the default replay after `panics`; it is deliberately not applied yet. The [checkpoint](checkpoint.json) records
the exact test-only baseline, production candidate and tested candidate.

The [patch](../../../patches/counterbytes/0001-representation-bytes.patch)
checks a cumulative 64 KiB representation budget before copying symbols or
padding. Anonymous symbols discard partial output before decimal fallback.
Authored styles use the existing configured built-in fallback. New byte-limit
fallbacks preserve explicit author affixes and an extended style's resolved
suffix. Pre-existing fallback paths retain their behavior, including their
existing loss of author affixes. Controls record that limitation separately.

[CSS Counter Styles 3](https://drafts.csswg.org/css-counter-styles-3/#generate-a-counter)
permits fallback beyond 60 Unicode codepoints. The budget exceeds that minimum,
including four-byte UTF-8 characters. This introduces no intentional specification
departure or preference. The limit is per representation; author affixes and
aggregate content are not globally bounded.

## Validation

The adjacent active-series pair is validated on macOS arm64 with Vello CPU.
The same **23 named integration tests** went from **8 pass / 15 fail** to
**23 pass / 0 fail**. Every baseline failure was inspected and is an oversized
representation assertion; [per-case results](integration.csv) and the
[failure review](baseline-failure-review.json) retain the details. All five
mutation/fresh-layout/CPU-paint cases pass, including marker-only updates.
The inherited-suffix padding case and both pre-existing fallback controls pass.

Both WPT reports contain **338 passing and 389 failing pages**, with **1,129
passing and 271 failing named assertions**. Every URL and all 1,400 ordered
assertions match; there are no new regressions, timeouts, skips, crashes or errors.
Existing failures are not counted as passes. The [empty changes list](changes.csv)
and raw [before](before-wpt.json.gz)/[after](after-wpt.json.gz) reports preserve
the comparison. These active results differ from the historical optional-series
counts and must not be substituted for them.

The [summary](summary.json), [commands/source hashes](validation.json),
[binary hashes](binaries.json), [dependency resolution](dependencies.json) and
[normal manifest replay](replay.json) identify the tested candidate. WPT embeds
the upstream pin as its version; the checkpoint trees identify the patched build.
This remains an unmerged candidate until the integration owner lands the change.
No sanitizer or full-suite result is claimed.

The first source-build attempt failed before tests because an optional-series
Taffy base file had been copied into the active workspace. Its
[invalid build record](invalid-source-build/README.md) is retained separately.
The corrected sources use [checksum-verified crate archives](dependency-archives.json)
and the active Git overlays; every complete dependency file is checked against
[its recorded hash](dependency-files.json) before and after the pair. An independent
reconstruction also verified the exact inventory. The [measured driver](runner-measured.py)
is archived unchanged. After the pair, the reproducer was tightened to reject
extra source files as well; its temporary extra-file probe was rejected. This
changed no engine source or test result.

The same 23 named byte-budget integration tests run before and after the patch.
They use parsed authored CSS, generated text, inside/outside markers, empty and
integer-extreme values, every symbol algorithm, exact UTF-8 byte boundaries,
cumulative additive/pad output and five mutation/fresh-layout/CPU-paint checks.
The active fixture changes only two legacy-fallback expectations within the
integer-extreme test and adds an inherited-suffix check to the padding test.
The [test adaptation](test-adaptation.patch) records these changes. No unbounded
allocation probe is used; old representations stay below 128 KiB per counter.

The three counter-order/list-numbering controls from the optional series are
absent from the active tree and are not imported. The historical
[26-test / 727-URL pair](../followups/counterbytes/README.md) remains separate and
unchanged. It does not establish active-series coverage.

The focused WPT selection is the same frozen 727 URLs: 443 counter-style pages,
260 list pages and 24 CSS2 generated-counter pages. Comparisons retain every
URL and ordered assertion, including duplicate names. Focused results do not
change the saved full-run score.

## Reproduce

Use a new disposable source replay and private build target:

```sh
python3 scripts/replay_parity.py --out .runs/counter-active --through panics
python3 blitz/bench/counter_bytes_active.py \
  --workspace .runs/counter-active \
  --output .runs/counter-active-pair \
  --wpt .cache/wpt-full-c154e12b61df783fb65da501f1b414c4a35db3bb
```

The wrapper reuses the paired workflow in `counter_bytes.py`, changing only the
source trees and patch path, and verifies complete dependency file hashes. The current inventory is explicitly
[newly verified](dependency-files.recovery.json), not a recovered historical measurement.
It applies the identical test overlay before both runs and advances to the
candidate between them. Shared build/WPT locks serialize
expensive work. `--target-dir` may name this run's private cache.

Drop this patch when upstream bounds the same expansion paths, or when the local
patches introducing them are removed. The original-pin diagnostic is archived
with the historical pair; missing upstream authored/generated support is causal
attribution, not a successful byte-limit check.
