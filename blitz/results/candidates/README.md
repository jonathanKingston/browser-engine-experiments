# Blitz patch candidates

**All five regressions from 0003–0015 pass again.** The follow-up gained 68 CSS and SVG URLs over 0015, including those five. Relative to the two pinned table patches, the complete candidate series gains 182 URLs and 292 checks. No file or named subtest that passed after 0002 lost its pass.

[Replay instructions](#reproduce) · [Blitz patches](../../patches/) · [Stylo patches](../../../stylo/patches/) · [Full CSS and SVG changes](css-svg-changes.csv)

| Vello CPU | Upstream | After 0002 | After 0015 | After 0020 with Stylo |
|---|---:|---:|---:|---:|
| CSS and SVG files passing out of 38,113 | 20,398 | 20,633 | 20,747 | 20,815 |
| CSS and SVG checks passing | 130,464 / 221,881 | 131,165 / 221,886 | 131,307 / 221,886 | 131,457 / 221,886 |
| Focused WPT files passing out of 5,555 | 2,752 | 2,985 | 3,099 | 3,143 |
| Focused WPT checks passing | 11,568 / 19,569 | 11,936 / 19,574 | 12,125 / 19,574 | 12,243 / 19,574 |

[Order and Blitz trees](stages.csv) · [Focused file and subtest changes](changes.csv) · [Visual comparisons](images.csv) · [WPT selection](paths.txt)

## What each patch buys

Every row compares the patch to the preceding tree. File counts are for the focused WPT run. Checks count each reported subtest, or one result for a file without subtests. The last column gives a reason to retain the patch and a way to tell when upstream has covered it.

| Patch | Files gained / lost | Net checks | Behavior to recheck |
|---|---:|---:|---|
| [0003](../../patches/0003-decimal-markers.patch) | 45 / 0 | +45 | Reuse the CJK digit loop for 15 decimal styles. Drop individual tables as Blitz adds them. |
| [0004](../../patches/0004-roman-markers.patch) | 13 / 1 | +12 | Upper and lower Roman through 3,999 with decimal fallback. Revisit when named counter styles resolve author rules. |
| [0005](../../patches/0005-rowspan-zero.patch) | 2 / 0 | +4 | Reserve columns until the row group ends. Both HTML model tests now get the right cell height. The script binding for `rowSpan` is still missing. |
| [0006](../../patches/0006-replaced-zoom.patch) | 0 / 0 | 0 | Scale replaced elements' intrinsic dimensions and default size. The [local image check](local/zoom.html) verifies 100×100 becomes 50×50 at half zoom. |
| [0007](../../patches/0007-placeholder-shown.patch) | 2 / 0 | +5 | Match `:placeholder-shown` through attribute changes, editor input and form resets. Placeholder text painting is separate. |
| [0008](../../patches/0008-nested-scroll-into-view.patch) | 8 / 1 | +32 | Align inner scroll containers before outer ones, including simultaneous smooth scrolling. Recheck against [#1350](https://github.com/DioxusLabs/blitz/pull/1350). |
| [0009](../../patches/0009-table-background-images.patch) | 37 / 0 | +37 | Position images over a row, column or group and clip each layer to the cell. All eight CSS2 table background cases pass. |
| [0010](../../patches/0010-spanning-cell-height.patch) | 11 / 0 | +11 | Treat definite heights as minima for cells spanning rows. This fixes the four remaining table gradient cases. Recheck both table patches after [#1370](https://github.com/DioxusLabs/blitz/pull/1370). |
| [0011](../../patches/0011-srcset-density.patch) | 0 / 3 | −3 | Choose density candidates and keep density out of the shared image cache. Recheck [density](local/density.html) and a late response after a scale change. |
| [0012](../../patches/0012-srcset-width.patch) | 0 / 0 | 0 | Use Stylo to evaluate `sizes` and normalize `w` descriptors. The [width check](local/width.html) selects the 50px fallback size. |
| [0013](../../patches/0013-picture-sources.patch) | 1 / 0 | +1 | Evaluate preceding `source` elements, media conditions and enabled decoders. Check resize and source mutations against [#219](https://github.com/DioxusLabs/blitz/pull/219). |
| [0014](../../patches/0014-responsive-image-bindings.patch) | 0 / 0 | +30 | Expose the selection through `currentSrc` and reflect `srcset` and `sizes` in Blitz's existing scripting layer. |
| [0015](../../patches/0015-srcset-descriptors.patch) | 0 / 0 | +15 | Validate combinations of `w`, `h` and `x`. A lone `0x` can be selected. Its layout size is capped at the CSS app unit limit. |
| [0016](../../patches/0016-image-set-layers.patch) | 27 / 0 | +27 | Use Stylo’s selected candidate and density for backgrounds and masks. Rebased from [zhangzhaohong-dev’s Blitz PR #1723](https://github.com/DioxusLabs/blitz/pull/1723). Drop when its layer handling lands. |
| [0017](../../patches/0017-list-style-images.patch) | 1 / 0 | +1 | Size and paint inside image markers, including empty list items. Adapted from [Nico Burns’s Blitz PR #2025](https://github.com/DioxusLabs/blitz/pull/2025). Recheck candidate density and a shared image download when that lands. |
| [0018](../../patches/0018-content-images.patch) | 3 / 0 | +3 | Lay out a single CSS content image as a replacement. Check URL changes, density changes and restoration of child content. |
| [0019](../../patches/0019-css-animations.patch) | 5 / 0 | +5 | Read the document’s CSS effects after resolving style. Recheck readiness, seeking across delays and iterations, and event handlers removing animated elements. |
| [Stylo 0001](../../../stylo/patches/0001-enable-counter-style.patch) | 7 / 0 | +78 | Enable the existing `@counter-style` parser in Servo builds. Drop when the pinned Stylo accepts the at-keyword. The Blitz tree stays at 0019 for this measurement. |
| [0020](../../patches/0020-cyclic-counter-styles.patch) | 1 / 0 | +4 | Consult Stylo’s effective cyclic rules before built-in markers. Recheck symbols, prefix and suffix changes through CSSOM. |

## Five recovered passes

Each final test PNG matched its reference byte for byte. The earlier losses stay in [the stage history](changes.csv) so that a replay can distinguish a regression from its repair.

| Regression | Cause and verified result |
|---|---|
| [Scoped counter animation](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-shadow/scoped-reference-animation-001.html) | 0004 used built-in Roman markers where the author had redefined them. The Stylo counter patch and 0020 render X and O on both sides. The [live descriptor mutation](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-lists/list-marker-counter-style-mutation.html) also passes. |
| [Animated background scrolling](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-backgrounds/animations/background-color-scroll-into-viewport.html) | After 0008 the reference could scroll but the script stopped at `document.getAnimations()`. With 0019 the script awaits readiness, scrolls and paints the same midpoint color as the unchanged reference. |
| [Image set 001](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-images/image-set/image-set-resolution-001.html) | 0011 fixed the shared HTML `srcset` reference. 0018 makes `content` paint the same 200 × 100 green rectangle. |
| [Image set 002](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-images/image-set/image-set-resolution-002.html) | 0016 applies the 0.5x density to the background image. |
| [Image set 003](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-images/image-set/image-set-resolution-003.html) | 0017 puts the same image in the inline layout of the empty list item. |

A trial covering outside image markers lost ten alignment tests and two gradient tests. 0017 covers inside markers only. A trial exposing only animation readiness caused two [animation event variants](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-animations/stability/animation-event-destroy-renderer.html) to time out. Both now pass through the existing event driver with `currentTime` seeking. No tests were added to the timeout quarantine.

Across the focused history, 139 of 147 visual gains matched the preceding reference unchanged. Both sides changed in six writing-mode tests and the scoped counter test. Only the reference changed in `zoom/image-intrinsic-size.html`, where 0016 enabled its background. The [table replay](../../../README.md#blitz-tables) preserves both shrink-to-fit identity checks at every stage and passes all four arithmetic checks from 0001 onward.

## Scope and provenance

The [Ladybird counter algorithms](https://github.com/LadybirdBrowser/ladybird/blob/83cf0ccbbb2fa4a575b67bc1f25770e2c92d39f8/Libraries/LibWeb/Rust/src/css/counter_representation.rs) and [table painting](https://github.com/LadybirdBrowser/ladybird/blob/83cf0ccbbb2fa4a575b67bc1f25770e2c92d39f8/Libraries/LibWeb/Rust/src/painting/record/paint/table_backgrounds.rs) informed the marker and background patches. The marker changes retain Blitz's unsigned index. They do not implement generated counters. The table changes reuse the column cursor, Grid tracks and existing image layers.

[Servo's table construction](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/construct.rs) and [source selection](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/script/dom/srcset.rs) guided row spans, source sizes and [descriptor handling](https://html.spec.whatwg.org/multipage/images.html#parse-a-srcset-attribute). [Tinybrowser](https://tinybrowser.ericc.ch/) supplied the [zoom change](https://github.com/tinybrowser-dev/blitz/commit/bf3bb834608e7e2600e7b9518e93139b46f79fb9) and reference implementations for scrolling, form state and density selection. Patch headers retain attribution and source links.

The initial series added a vector of simultaneous targets within the existing scroll animation and the document's map of responsive image selections. Device changes revisit the registered images. No full document scan or additional dependency is needed. The pinned Stylo build omits scroll margin and scroll padding. The scrolling-container test now gets 0px instead of 1,000px and still expects 20px.

[Image selection](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/embedded-content/the-img-element/srcset/select-an-image-source.html) improved from 0 to 45 of 46 assertions. The last failure expects a script to override `window.devicePixelRatio`. The optional cached-source test still times out, now at the preload assertion. The [changes CSV](changes.csv) includes the shifts between failure and timeout as the harness reached later assertions. Instance zero denotes the file. Positive numbers distinguish repeated subtest names.

The new image code keeps density local to each use of a decoded resource. A CSS replacement can change without changing an HTML image’s source. 0019 exposes CSS animation and transition names, play state and readiness, with seeking for CSS keyframe animations. Stable JavaScript object identity across calls, transition seeking and general playback controls remain outside this patch. 0020 addresses cyclic markers with Blitz’s existing unsigned list index. Other author-defined numbering systems and full counter descriptor support remain open.

## Validation

The column-sizing replay ran the same 5,650 URLs upstream, with both 0000 patches, after each Blitz patch and after the separate Stylo counter step. The table above keeps the existing 5,555-URL selection. The larger run adds the complete `css/css-values/calc-size` directory and the two [full-run samples](../full/README.md#what-changed), counting overlaps once. The five extra checks in the table come from `CSS.supports()` in [fixed-layout-2.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-tables/fixed-layout-2.html). The six local checks passed throughout the follow-up and are excluded from WPT counts. The CSS and SVG subset of the final full run had 69 timeouts, 387 reported skips and zero crashes. [The full comparison](css-svg-changes.csv) includes every status change relative to 0002 or 0015, including assertions in files that still fail.

On macOS arm64 with Rust 1.99.1, the workspace passed 986 tests at each of 0001, 0002 and 0015 and 990 with the final patches. Three benchmarks were ignored at every checkpoint. Four additional Rust probes passed before and after the follow-up. They cover editing and resetting form controls, nested smooth scrolling, a stale response after a scale change, and picture reselection. Formatting, both Clippy configurations and the documentation builds passed.

## Reproduce

Run the following from the repository root in a POSIX shell. The runner checks out [Blitz](../../pins.json) and copies the locked [Stylo 0.26.0](https://github.com/servo/stylo/tree/f8f9c17694db43ca9fa87c167ff2b0e482ddc846/style) crate into a fresh directory. It applies both 0000 patches for `calc-size()` and Blitz 0001–0002. Cargo finds the disposable Stylo copy through `base/.cargo/config.toml` when run from the Blitz checkout. Keep the two directories together. The lockfile and Cargo registry sources stay unchanged.

The [sizing comparison](../calc-size.csv) includes the 0000 pair alone. The loop below verifies each remaining tree and applies the separate Stylo counter parser patch between Blitz 0019 and 0020.

```sh
set -e
mkdir -p .runs
run=$(mktemp -d "$PWD/.runs/candidates.XXXXXX")
python3 scripts/run.py --apply-only --out "$run/base"
engine="$run/base/blitz"
stylo="$run/base/stylo"
data="$PWD/blitz/results/candidates"
export CARGO_TARGET_DIR="$run/target"

parser=style/stylesheets/rule_parser.rs
git -C "$stylo" add "$parser"
test "$(git -C "$stylo" rev-parse ":$parser")" = a47bdeee92d74bd579f52b20c80c23dd8223b565
tail -n +5 "$data/stages.csv" > "$run/series.csv"
while IFS=, read -r stage patch tree rest
do
    if test "$stage" = stylo
    then
        git -C "$stylo" apply --index --whitespace=error-all "$PWD/stylo/patches/$patch"
        git -C "$stylo" diff --cached --check
        test "$(git -C "$stylo" rev-parse ":$parser")" = 07f87b7af43491613632b77375c44d6223470f37
    else
        git -C "$engine" apply --index --whitespace=error-all "$PWD/blitz/patches/$patch"
        git -C "$engine" diff --cached --check
    fi
    test "$(git -C "$engine" write-tree)" = "$tree"
done < "$run/series.csv"
echo "$engine"
```

Keep the same shell for the tests.

```sh
WPT_DIR=$(PYTHONPATH=scripts python3 -c 'from setup import cached, PINS, WPT; print(cached("wpt-full", WPT, PINS["wpt"]))')
export WPT_DIR RAYON_NUM_THREADS=8 CARGO_PROFILE_RELEASE_OPT_LEVEL=1
export CARGO_PROFILE_RELEASE_INCREMENTAL=true CARGO_PROFILE_RELEASE_CODEGEN_UNITS=64
cat "$data/paths.txt" "$PWD/blitz/related.txt" > "$run/paths.txt"
(
    cd "$engine"
    cargo test --workspace --locked
    cargo build --release --locked -p wpt --no-default-features --features cpu
    set -f
    "$CARGO_TARGET_DIR/release/wpt" --renderer vello-cpu $(cat "$run/paths.txt")
    cp wpt/output/wptreport.json "$run/focused.json"
    "$CARGO_TARGET_DIR/release/wpt" --renderer vello-cpu css svg
    cp wpt/output/wptreport.json "$run/css-svg.json"
)
```

For the 5,650-URL run, append `css/css-values/calc-size` and the lines in [focus.txt](../full/focus.txt) and [follow-up.txt](../full/follow-up.txt) to `$run/paths.txt`. For per-patch evidence, run the focused block at 0002 and after each tree check in the loop. Save each report separately because Blitz replaces `wpt/output` on every invocation. To run the six extra checks, copy [local](local/) to the root of a disposable WPT checkout, point `WPT_DIR` at it and pass `local` as the path.
