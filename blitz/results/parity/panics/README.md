# Panics after the vertical batch

Four patches stop the panics listed in the [crash report](../../../../crashes/README.md#blitz-panics). They apply after [vertical](../vertical/README.md) and change no focused WPT result.

This batch has no full run, so it is listed in [pending.csv](../pending.csv) and the [published scores](../progress.md) stop at `vertical`. Once a full run is added, delete the row there.

| Step | What it changes | Drop it when |
|---|---|---|
| [hidden-parent](../../../patches/panics/0001-hidden-parent.patch) | Clears the cached layout parent of every node in a hidden subtree. Its anonymous parent blocks can be freed while it is hidden. | Blitz stops keeping layout parents for hidden nodes |
| [cell-columns](../../../patches/panics/0002-cell-columns.patch) | Shortens a cell that would pass column 65,535, the last one a `u16` can count | Blitz limits the columns in a table |
| [subnormal-blur](../../../patches/panics/0003-subnormal-blur.patch) | Skips a canvas blur or shadow whose radius is a subnormal number. The `image` crate panics on it. | The `image` crate accepts these values |
| [anchor-side](../../../../stylo/patches/0014-anchor-side.patch) | Rejects `anchor(--a 10px)` inside `calc()` while parsing. Servo’s [`anchorside`](../../../../servo/patches/0849-anchorside-stylo.patch) makes the same change. | Stylo checks the type itself |

The WPT files do not cover these cases. The [crash pages](../../../../crashes/blitz) do. All nine panic before the batch and pass after it. The two `colspan` pages and `hidden-rect.html` also panic in unpatched Blitz.

## Checks

Each [step](stages.csv) ran the same URLs before and after the patch. No URL or assertion changed, so [changes.csv](changes.csv) is empty. With all four patches, 3,889 URLs covering tables, anchors, canvas, popovers and focus also kept identical results.

These runs used Linux x86_64 with four Rayon threads. The earlier batches used macOS arm64 with eight. Their digests and pass counts cannot be compared with these, and `--focused` reproduces this batch only on a similar Linux machine.

## Reproduce

```sh
python3 scripts/replay_parity.py --out .runs/panics --through panics
```
