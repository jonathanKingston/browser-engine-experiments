# SVG text measurement preparation (`svgtextprepared`)

Repeated character-position queries rebuilt the whole text root before checking
the position cache. A cache hit avoided usvg shaping, but still collected text
runs, collapsed whitespace, built UTF-16 offsets and serialized markup. Calling
the API for every character therefore repeated linear preparation for every
query.

The pending patch reuses that preparation for a connected `<text>` root with
exactly one direct Text child. It checks the cache before traversing or
serializing the text. The existing rendered-root checks and style flush still
run. Nested spans, text paths, non-root targets and SVGs with SMIL animations
use the existing preparation path.

## Cache validity and rooting

| Check | Input it protects |
|---|---|
| `LayoutValue<PipelineId>` | Restyled inherited and stylesheet properties; the pipeline also rejects adoption into a different pipeline. Subtree versions cover same-pipeline adoption. |
| Inclusive descendant version | Text data, attributes, child replacement and tree changes. |
| Web-font generation | Font availability after loading. |
| Current SVG viewport | Percentage geometry after viewport changes, including changes that only require layout. |
| Outermost SVG has no animation set | SMIL samples and seeks can change geometry without replacing the restyle token. |
| Connected root, exactly one Text child | No descendant styles, text-path dependencies, alternate target ranges or detached-node invalidation assumptions. |

`CachedPositions` remains untraced. Its new data contains only a string, UTF-16
offsets and scalar/token metadata; it holds no DOM references. Every hit roots
the current Text node and its element in the returned `TextLayout`, preserving
selection, range and hit-test consumers. SVG elements cannot acquire an author
shadow root, so the single direct Text child does not conceal a different
author shadow subtree.

Preparation refreshes even when serialization still matches the existing
position-cache key. For example, changing leading collapsed whitespace can
leave glyph positions unchanged but change the DOM offsets selection needs.

The cache retains a collapsed string and offset vector for an eligible root.
Sharing adds an Rc allocation to each constructed TextRun, including fallback
runs. The builder finishes each node's data before sharing it, avoiding an Rc
ownership check for every character. Only collapsed whitespace carried across
nodes mutates an earlier shared run. The changed-text and nested-text timing
controls check the remaining cost.

## Sources and scope

The measured experiment base was main `bd5665edca12bc452e8b9b51db409d4a91ffc0ae`.
Its complete series was replayed from clean sources through `texsuboffset` on
Servo pin `158dd1a9887feeb86dae5d533e8e57273a1ee848`.
The baseline Servo tree is `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e`;
the candidate tree is `5eb1b06d8d833552a2dec49c092b037deb691be4`.
Every dependency tree is held constant. Main subsequently advanced to
`87c78b072ebf846320c1f5c3b52ce3d24005f913` with nightly baseline-reporting
changes. It then advanced to `d2b5806b5b829f7cb6cbfea6fb67b14c5d5e8c4b`,
repairing intermediate stages 12–740. The complete `texsuboffset` stage record,
all dependency pins and the replay/WPT helpers used here are unchanged, so
the final source trees still match this measured pair.
The separate `svgpathbuffer` pending patch and other pending SVG rendering
changes are not included in this pair.

Upstream Servo at
[`10f7f5d24412`](https://github.com/servo/servo/tree/10f7f5d24412c8df9608b4063bae477be5d7ddb6)
still lacks this local `textlayout.rs` implementation; its SVGTextContentElement
has constructors and virtual methods. Retire this cache when the local
measurement bridge is replaced or upstream supplies measurement preparation
with equivalent invalidation. The change makes no intentional specification
deviation and adds no preference.

## Focused results

The same pages ran on both optimized builds, with three launches per size
and seven alternating paired samples per launch. Each position sample makes
N calls on unchanged, warmed `Ab09` text repeated in a 16px monospace font.
Times below are the median of the three launch medians, in milliseconds;
ratios compare those medians.

| N characters/calls | All positions before | After | Ratio | Repeated middle before | After | Ratio |
|---:|---:|---:|---:|---:|---:|---:|
| 64 | 0.19 | 0.01 | 19.0× | 0.19 | 0.02 | 9.5× |
| 128 | 0.42 | 0.03 | 14.0× | 0.41 | 0.03 | 13.7× |
| 256 | 0.89 | 0.06 | 14.8× | 0.89 | 0.06 | 14.8× |
| 512 | 2.21 | 0.11 | 20.1× | 2.18 | 0.11 | 19.8× |
| 2048 | 16.87 | 0.43 | 39.2× | 16.82 | 0.43 | 39.1× |

Empty and one-character roots passed, but their times meet the timer's
resolution and do not support speed ratios. The optimized N=64 samples also
approach a single timer tick, so their ratios are especially coarse. Across
the two binaries, all
252,756 measured position queries passed count, finite-coordinate and checksum
checks. Actual outputs matched in all 21 launch pairs.

The fallback and mutation controls each measure 32 queries per sample:

| Characters | Control | Before ms | After ms | Time change |
|---:|---|---:|---:|---:|
| 64 | Warmed nested | 0.11 | 0.11 | +0.0% |
| 64 | Changed plain | 4.51 | 4.34 | -3.8% |
| 64 | Changed nested | 4.55 | 4.39 | -3.5% |
| 512 | Warmed nested | 0.15 | 0.15 | +0.0% |
| 512 | Changed plain | 11.84 | 12.01 | +1.4% |
| 512 | Changed nested | 11.89 | 12.00 | +0.9% |
| 2048 | Warmed nested | 0.28 | 0.27 | -3.6% |
| 2048 | Changed plain | 83.46 | 83.33 | -0.2% |
| 2048 | Changed nested | 83.33 | 82.65 | -0.8% |

Changed-text samples include the setter, style flush and shaping; they do
not isolate allocation cost. Warmed nested medians are unchanged or slightly
lower; changed-text medians range from 3.8% lower to 1.4% higher. These small
differences do not establish a separate changed-text speedup. All nine control
output pairs matched across
12,096 checked queries and 8,064 scripted mutations.

Both builds passed **403/403 assertions in 33 mutation/fresh-layout cases**.
Those include text and whitespace changes, equal-text node replacement,
surrogates/combining marks, inherited/stylesheet fonts, delayed Ahem loading,
text transform, empty/tiny/large geometry, viewport changes, nested target
ranges, text paths, SMIL/WA seeks, disconnect/reconnect, reparenting and
cross-document adoption. Selection offsets and range rectangles also match.
Changed geometry and selection are read before the fresh reference is
inserted, so reference insertion cannot conceal a stale cache.

The identical 24-URL WPT selection has **22 fully passing pages and
112 passing / 3 failing assertions** before and after. No page or assertion
changed status, and neither run crashed, timed out or errored. The existing
failures are:

- `getsubstringlength.html`: a ligature counts for its first character; the
  observed ligature and separate-glyph widths are both 28.975000381469727.
- `typographic-character-position-methods.html`: explicit per-character x
  positioning of a combining mark (300 instead of 50) and a Devanagari
  vowel sign (300 instead of 10).

The full clean series replay, both optimized builds, both rooting-lint
runs, the unchanged borrow inventory, patch formatting and pending-entry
landing check passed. All 51 existing pending/landing/result unit tests and
repository score/result consistency checks also passed. The WPT checkout is pin
`c154e12b61df783fb65da501f1b414c4a35db3bb` plus the `h2flow` harness
(tree `12e99620beb9a973f9dfe0a70f2d718eca103845`), with two workers and
process-per-site mode on both binaries.

Binary SHA-256 identities:

- Before: `d6b883f19e236914ab68887e4c469c350fef8c70f525b9ce9ffb3c5d8b2997f8`.
- After: `f6fd28c0aaec7a8c6e585766a5db1808cc218ebb71020bb4c61aca780ae73c09`.

The [saved evidence](../bench/svg-text-measurements/results/README.md)
contains every timed sample, geometry output, fixture/font hash, source
tree, build identity and WPT assertion outcome. The pending entry holds
the canonical focused WPT comparison separately.

These runs used the shared advisory native-work lock, but the machine was
not idle: recorded one-minute load averages ranged from 12.2 to
25.0. Three launches and short sub-millisecond samples are limited evidence;
raw launch medians show the variability. The measurements establish a
focused API improvement for eligible warmed text, not a whole-browser gain
or a new full WPT score. Nested text, text paths and animated SVGs retain
the serialization path; extending caching to them remains separate work.

## Reproduce

Use Python 3.11 or later, a disposable experiment checkout and separate
source/build directories.
Build `texsuboffset` with `scripts/replay_servo.py --optimized`, then locally
land `svgtextprepared` using `scripts/land_servo.py` and build that stage with
the same settings: `--optimized --media-stack dummy --webrtc libwebrtc --jobs 4`.
Both builds here use Rust 1.99.1 on macOS 27.0.1 arm64, without PGO or
additional RUSTFLAGS. Do not apply other pending entries. The project README
describes the replay, backend selection and rooting lint.

Pass both optimized binaries to the benchmark runner with three rounds,
position sizes `0 1 64 128 256 512 2048`, and control sizes `64 512 2048`.
Use the same pinned WPT Ahem font on both sides. Run `control-urls.txt` with the
same `h2flow` WPT checkout and process-per-site configuration for each binary.
On the shared Mac, serialize native builds, lint and browser jobs using
`fcntl.flock` on `/private/tmp/skim-perf-native-work.lock`; the benchmark runner
already does this for each browser job.

These are focused measurements. They do not update the full WPT score or
measure a whole-browser performance gain.
