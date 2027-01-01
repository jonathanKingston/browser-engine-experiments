# Draining SVG path curves (`svgpathbuffer`)

An SVG path arc expands into cubic curves. `svgtypes` 0.16.2 stores these in a
vector and removes the first element for each iterator step, shifting all the
remaining curves. Draining an arc therefore takes quadratic copying work.

The pending patch reverses each newly generated buffer once, then pops from its
end. It updates the previous position before reversing, so later relative and
smooth commands still start from the arc's last curve. Coordinates, curve order,
the 0.1 tolerance, parsing errors and iterator cloning stay the same. This needs
no compatibility preference.

The patch is against `crates/svgtypes` in resvg `b923c756`, the same revision
already pinned for usvg. All 21 baseline Rust source files match the published
`svgtypes` 0.16.2 byte for byte. Servo currently resolves the published package,
so the entry adds an explicit `svgtypes` source to replay's Cargo overrides.
Editing the copy inside the usvg checkout alone would not change the browser.

## Parser measurements

[The executable probe](../bench/svg-path-buffer/README.md) uses separate release
builds with identical dependencies, one codegen unit and no incremental
compilation. Five rounds alternate the order of the two processes. These are
median milliseconds per complete parse on macOS arm64, using Rust 1.99.1.
They measure a semicircular path, not a Speedometer score.

| Radius | Before | After |
|---|---:|---:|
| 1 | 0.000184 | 0.000183 |
| 10 | 0.000180 | 0.000184 |
| 1e6 | 0.000323 | 0.000302 |
| 1e12 | 0.002775 | 0.001568 |
| 1e18 | 0.148583 | 0.013145 |
| 1e24 | 22.099 | 0.134 |
| 1e30 | 2,364.841 | 1.500 |
| 1e38, one run | timed out after 5 seconds | 30.059 |

Ordinary arcs are roughly level. The large-arc gains come from removing the
shifts, with the same curves on both sides. The timeout is not assigned a
speedup ratio. [The samples and build identities](../results/svgpathbuffer/parser.json)
retain every round; `$RUN` denotes the comparison output's parent directory.

## Correctness

* All 340 existing unit tests and eight doctests pass on each side, as does a
  `--no-default-features --features libm` check.
* 1,095 deterministic paths and iterator clone positions produce exactly the
  same 1,334,288 encoded bytes, including every coordinate bit and parse error.
  They cover empty and malformed paths, tiny and zero radii, equal endpoints,
  relative and smooth commands, implicit moves, repeated closes, mixed commands
  and clones taken while an arc still has buffered curves.
* Candidate arcs of radii 1e24, 1e30 and 1e38 match every curve emitted directly
  by the unchanged kurbo generator, including the final endpoint. The last has
  1,610,400 segments. This checks buffer fidelity, not the accuracy of the
  existing geometric approximation.

## Browser checks

The series replayed from clean checkouts through all 3,211 stages. An optimized
macOS build then applied only this pending entry; Cargo's resolved metadata
selects its `svgtypes` package. The baseline binary's digest and all 28 existing
source trees match `blankframecanvas`; all 29 candidate source trees were
verified after building.

The [browser fixture](../bench/svg-path-buffer/page.html) changes a gradient path
from script and forces layout. Eight changes, including clearing and restoring
the path, match a fresh equivalent layout on both builds. The complete PNG files
and all measured geometry are identical at radii 1e6 and 1e30.

Three large-arc updates in one launch took 2,362.11, 2,359.94 and 2,359.01 ms
before, and 3.64, 3.50 and 3.70 ms after. These are diagnostic samples: another
low-priority native build was active. They include setting `d` and synchronous
layout, not a completed GPU frame. At radius 1e38 the candidate completed all
three updates in 214.52 ms total. [The browser receipt](../results/svgpathbuffer/browser.json)
keeps each sample, geometry result, PNG digest and binary/source identity.

The focused comparison covers 181 pinned WPT URLs for SVG paths, paint servers,
markers and clipping. All page results and all 656 assertion statuses are
identical: 144 pages and 482 assertions pass on each side, with no crashes,
timeouts or errors. A second baseline run also gives identical results. These
checks use the `h2flow` harness and verified process-per-site mode on both sides.
The saved [WPT receipt](../results/svgpathbuffer/wpt.json) describes the native
process observer used because macOS blocks `ps` inside the extra test sandbox.

The entry remains pending for review. It does not change the full WPT score.

## Remaining work

This removes quadratic copying, but still eagerly generates and stores every
curve. Extremely large arcs still cost linear time and memory. It does not
replace the separate `svghugearcs` work on precision-scaled tolerances for other
SVG shapes.

Current upstream resvg `fd65c748`, checked on 28 December 2026, refactors the
parser but still drains its buffer with `remove(0)`. Drop this patch when the
pinned parser drains in linear time. Recheck exact output and clone behavior
when rebasing across that refactor.
