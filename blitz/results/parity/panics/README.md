# Panics after the vertical batch

Four patches stop the panics listed in the [crash report](../../../../crashes/README.md#blitz-panics). They apply after [vertical](../vertical/README.md) and change no focused WPT result.

Blitz passed **28,440 of 68,026 URLs (41.81%)** in both [full runs](../progress.md). Every URL and ordered assertion matched, including duplicate names. The runs kept 3,249 timeouts, 2,211 skips and zero crashes. Both digests matched the [recorded result](../runs.csv) for `vertical`.

| Step | What it changes | Drop it when |
|---|---|---|
| [hidden-parent](../../../patches/panics/0001-hidden-parent.patch) | Clears the cached layout parent of every node in a hidden subtree. Its anonymous parent blocks can be freed while it is hidden. | Blitz stops keeping layout parents for hidden nodes |
| [cell-columns](../../../patches/panics/0002-cell-columns.patch) | Shortens a cell that would pass column 65,535, the last one a `u16` can count | Blitz limits the columns in a table |
| [subnormal-blur](../../../patches/panics/0003-subnormal-blur.patch) | Skips a canvas blur or shadow whose radius is a subnormal number. The `image` crate panics on it. | The `image` crate accepts these values |
| [anchor-side](../../../../stylo/patches/0014-anchor-side.patch) | Rejects `anchor(--a 10px)` inside `calc()` while parsing. Servo’s [`anchorside`](../../../../servo/patches/0849-anchorside-stylo.patch) makes the same change. | Stylo checks the type itself |

The WPT files do not cover these cases. The [crash pages](../../../../crashes/blitz) do. All nine panic before the batch and pass after it. The two `colspan` pages and `hidden-rect.html` also panic in unpatched Blitz.

## Checks

The full runs and all four [focused pairs](stages.csv) used Vello CPU on macOS arm64 with eight Rayon threads. The same URLs ran before and after each patch. No URL or assertion changed, so [changes.csv](changes.csv) has only a header.

The original [Linux x86_64 pairs](stages-linux.csv) used four Rayon threads. They also showed no changes within each pair. On the table selection, both Linux builds passed 1,194 URLs and both Mac builds passed 1,197. The separate Linux comparison with all four patches kept identical results on 3,889 URLs covering tables, anchors, canvas, popovers and focus.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory on macOS arm64.

```sh
python3 scripts/replay_parity.py --out .runs/panics --through panics --focused --full
python3 scripts/parity.py --check
```
