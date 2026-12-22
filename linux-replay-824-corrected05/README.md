# Corrected source kit on the frozen 824 baseline

This source-only package starts at **collectionattributes, stage 824**, on
[#177 commit 27f90f73](https://github.com/jonathanKingston/browser-engine-experiments/commit/27f90f73264f94795f101110dc5c53fd5432648c)
and adds the 35-step, 37-payload series through **wdcaret, stage 859**. No
engine was built or run for this package. Linux and macOS Acid3, WPT and visual
results remain pending. No earlier 100/100 score applies to these sources.

The candidate is frozen to the full commit above. It pins upstream Servo
`875075355c13ed501ee9018ed0ba992d526addb6` and WPT
`c154e12b61df783fb65da501f1b414c4a35db3bb`. A later #177 head or merged main
requires a new source comparison before any equivalence claim. Corrected04
and all older evidence remain unchanged. Publication of these artifact folders
does not apply this overlay to the repository's live pins or source series.

## Source identities

| Boundary | Identity |
| --- | --- |
| Candidate commit | `27f90f73264f94795f101110dc5c53fd5432648c` |
| Candidate tracker tree | `2a4c358b446293e60c855f0f4332ba45adcddf24` |
| Overlay tracker tree | `5e8a95d26a446b822e637dd1ff29bf9ce0a4ae98` |
| Generated pins SHA-256 | `50d7f39abedf8f455d4df43f356534681880af9ae2ec25beddec94318c252e77` |
| Baseline 824 Servo tree | `01f4d13a5cd208171233ef5c4921994cb010e71c` |
| Final 859 Servo tree | `645d648387e65f9d86a27177456ced8d2d6313a0` |

[source.json](source.json) records every component tree at every transition.
The overlay changes exactly 39 tracker paths: 37 source patch files, pins and
the minimal replay adapter. The candidate already includes the byte-identical
#75 Acid3 runner. All saved result files, history metadata, WPT files and
expectations are preserved.

## Four narrow integration adaptations

The first 823 stage records and 897 payloads match the earlier frozen d9
candidate exactly. Stage 824's original payload was applied to that already
verified prefix and reversed/reapplied to its recorded tree. The suffix keeps
33 payloads byte-identical to corrected04. Four require adaptation:

| Patch | Preserved combination |
| --- | --- |
| iteratorremoval | Keep both the new Document attribute-version fields/initializer and the iterator registry; retain node attribute/adoption version behavior. |
| objectchild | Keep `CollectionInvalidation` in the Window import and preserve both named-getter invalidation hooks while applying the existing child-container changes. |
| nameditem | Keep `DocumentNamedGetter::invalidation()` returning `IdOrName` while changing named membership and key order. |
| weakcursor | Keep the cached attribute version, its initialization from `attribute_version()`, and both cache-version checks/updates; change cursor storage and rooted access only. |

The new attribute invalidation is distinct from the suffix's membership,
returned collection identity and GC-retention changes. `CollectionSource`
retains `AnyAttribute`; both Document and Window named getters retain
`IdOrName`. Namedidentity applies unchanged and preserves its zero/single
match resolution before consulting the collection cache. HTML5ever becomes
an active source override only at **htmlpop, stage 829**, after the first
four suffix steps.

These combinations retain the [live collection requirement](https://dom.spec.whatwg.org/#concept-collection-live)
and the attribute dependencies of [Document named access](https://html.spec.whatwg.org/multipage/dom.html#dom-document-nameditem)
and [Window named access](https://html.spec.whatwg.org/multipage/nav-history-apis.html#named-access-on-the-window-object).
The iterator registry remains part of the [NodeIterator removal steps](https://dom.spec.whatwg.org/#concept-nodeiterator-pre-removing-steps).
No test or expectation was changed to accommodate legacy behavior. Runtime
or standards conflicts found by the fresh controls must be reported separately.

[The replay receipt](proofs/replay.json) records each strict patch application,
individual reversal/reapplication and full-series reversal/reapplication.
[The formatting receipt](proofs/format.json) checks all 102 Rust file changes
with Rust 1.99.1/rustfmt and the upstream settings: zero introduced formatting
failures. Independent source and carrier reviews accompany the final seal.
These checks establish source compatibility; they do not substitute for a
Rust type check or browser validation.

## Apply to a fresh scratch tracker

Use Python 3.11 or later and Git. Set `kit` to this package's absolute path
and `scratch_tracker` to a disposable clean clone at the exact candidate.
Verify the `SHA256SUMS` digest against the publication receipt first.

```sh
(cd "$kit" && shasum -a 256 -c SHA256SUMS)
test "$(git -C "$scratch_tracker" rev-parse HEAD)" = 27f90f73264f94795f101110dc5c53fd5432648c
test "$(git -C "$scratch_tracker" rev-parse HEAD^{tree})" = 2a4c358b446293e60c855f0f4332ba45adcddf24
test -z "$(git -C "$scratch_tracker" status --porcelain)"
git -C "$scratch_tracker" apply --check --index --whitespace=error-all "$kit/tracker-overlay.patch"
git -C "$scratch_tracker" apply --index --whitespace=error-all "$kit/tracker-overlay.patch"
test "$(git -C "$scratch_tracker" write-tree)" = 5e8a95d26a446b822e637dd1ff29bf9ce0a4ae98
shasum -a 256 "$scratch_tracker/servo/pins.json"
```

The engine patch files use Git binary carrier entries to preserve intentional
space-only patch-context lines. Every actual source patch was independently
applied with `--whitespace=error-all`. The carrier also passed strict
forward/reverse/forward checks in an isolated index.

The replay adapter adds only the three-line html5ever `CRATES` entry. It
retains the current candidate's history-aware patch loading and generalized
build/lock paths. The updated score reader and its historical
`recorded_sources` handling remain unchanged. Never replace these helpers
with an older complete script.

With local source repositories containing the generated pins, source replay is:

```sh
python3 -B "$scratch_tracker/scripts/replay_servo.py" --sources "$sources" \
  --through wdcaret --out "$fresh_replay"
```

This performs no engine build or browser test. Keep html5ever and xml5ever in
separate source repositories. Build and runtime work belongs in the shared
coordinator queue with fresh source, binary and resource receipts.

## Validation and retained limits

The [controls package](../linux-824-corrected05-controls/README.md) preserves
all 13 earlier launch/comparison lists and 34 historical focused selections.
Its new, distinct integration union has **3,185 URLs**: the former 2,761 plus
457 original collectionattributes controls, with 33 overlapping URLs removed.
Run the identical union at actual baseline 824 and final 859. Grouped results
measure integration behavior; narrow PRs still need matched predecessor/after
controls and individual loss review.

Require two clean `/acid/acid3/numbered-tests.html` 100/100 runs on one exact
release build. Track `/acid/acid3/test.html` separately, retain raw PNGs and
report pixel differences independently. Measure the newer baseline first and
repeat on macOS before merging. Historical htmlpop/objectchild attribution was
bundled; weakcursor moved before namedidentity. Neither historical boundary
is silently reassigned to these sources.

The historical overlap receipts under `proofs/prior/` describe the older
baseline. Their #130 hold is addressed by the four explicit adaptations here;
they do not imply that other WIP is included. #167's original-request-URL
initialization gap, SVG import conflict and the separate focus/backdrop holds
remain relevant only if those features are combined later. This package does
not include them or chase later unrelated branch tips.

Future source edits must pass the retained per-transition formatting guard,
then regenerate downstream tree pins, replay/reverse checks and package seals.
Check every changed transition: a final-tree-only format check can miss a
defect overwritten by a later patch. Keep URL counts bound to their exact
files and source identities, and preserve old archives when correcting a kit.
