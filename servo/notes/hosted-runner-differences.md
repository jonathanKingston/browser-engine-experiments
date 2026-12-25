# Pages the hosted runner decides differently

The [Servo build workflow](../../.github/workflows/servo-build.yml) runs on Ubuntu 24.04. Its default fonts are DejaVu Serif, DejaVu Sans and DejaVu Sans Mono, and its font backend is FreeType. The early saved comparisons come from macOS, where the default serif font is Times and the backend is Core Text. Two upstream behaviors show only with the runner's fonts. Later stages fix both, so a pair before those stages differs from its saved comparison on the pages below whatever the series does.

## The `orthogonal` pair

The saved comparison gains these three pages. On the runner they fail before and after `orthogonal`, on the old pin and on `158dd1a988`.

| Page | Cause | Fixed by |
|---|---|---|
| `css/css-writing-modes/ch-units-vrl-003.html` | Upright `ch` | `uprightch` |
| `css/css-writing-modes/ch-units-vrl-004.html` | Upright `ch` | `uprightch` |
| `css/css-writing-modes/sideways-lr-main-axis.html` | Zero font size | `zerometrics` |

The first five patches change no font code.

### Upright `ch`

In upright vertical text, a font without vertical metrics advances each glyph by its ascent plus its descent. Upstream sets `ch` to the font size for such a font. The test sizes one square with `5ch` and another with five zeros, and compares them with a reference that uses `5ch` for both.

Times has an ascent plus descent of exactly 1em, so the two agree on macOS. DejaVu Serif has 1.164em. On the runner the square of zeros is 116px tall and the reference's is 100px.

This page has a vertical root, so nothing in it is orthogonal:

```html
<html style="writing-mode: vertical-rl; text-orientation: upright">
<span style="display: inline-block; font-size: 20px; width: 5ch">00000</span>
```

| Build | Font | `5ch` | Five zeros |
|---|---|---:|---:|
| Unpatched pin, runner | DejaVu Serif | 100px | 116.42px |
| Unpatched pin, runner | Liberation Serif | 100px | 110.75px |
| `sizing` and `orthogonal`, macOS | Times | 100px | 100px |
| `sizing` and `orthogonal`, macOS | Times New Roman | 100px | 110.75px |
| `navigationconnection`, runner | DejaVu Serif | 100px | 116.42px |
| `roundedlineheight`, runner | DejaVu Serif | 116.42px | 116.42px |
| `hyphensproperty`, runner | DejaVu Serif | 116.42px | 116.42px |
| `hyphensproperty`, macOS | Times New Roman | 110.75px | 110.75px |

The macOS rows for Times New Roman show that the font decides this, not the platform. The unpatched pin was not built on macOS.

### Zero font size

FreeType raises a requested size below one pixel to one pixel. Upstream then reads line metrics for a one pixel font where the page asked for `font-size: 0`. The reference of `sideways-lr-main-axis.html` puts rows of 20px inline blocks in a container with `font-size: 0`. Each row is 20.23px tall on the runner. By the fourth row the drift reaches a pixel, and the reference has a white line at y=308 between two rows. The test page itself is right after `orthogonal`: it has no such line. The reference has the line at `sizing` too.

```html
<div style="font-size: 0"><span style="display: inline-block; width: 20px; height: 20px"></span></div>
```

| Build | Height of the `div` |
|---|---:|
| Unpatched pin, runner | 20.23px |
| `sizing`, macOS | 20px |
| `textcount`, runner | 20.23px |
| `zerometrics`, runner | 20px |
| `hyphensproperty`, runner | 20px |

## Later pairs

On the runner, `sideways-lr-main-axis.html` goes from FAIL to PASS between `textcount` and `zerometrics`. `ch-units-vrl-001.html` through `-006.html` go from FAIL to PASS between `navigationconnection` and `roundedlineheight`, the pair that holds `uprightch`. All seven pass at `softhyphen` and `hyphensproperty`.

The saved comparisons of `softhyphen` and `hyphensproperty` list `ch-units-vrl-003.html` and `-004.html` as failing before and after. `softhyphen` was measured on `topanchormode`, which is before `uprightch`, and `hyphensproperty` on that build of `softhyphen`. `servo_results.py --pair` warns that their trees differ from the current replay.
