# SVG path buffer comparison

This compares two copies of the `svgtypes` package. It measures parsing alone,
not browser layout, painting or a Speedometer score. Run on an idle machine.
Both sources must use the same version of `kurbo`; the probe pins 0.13.1.

```sh
RUSTUP_TOOLCHAIN=1.99.1 python3 servo/bench/svg-path-buffer/compare.py \
    --before /path/to/before/crates/svgtypes \
    --after /path/to/after/crates/svgtypes \
    --out .runs/svg-path-buffer
```

The output directory must not exist. Set `CARGO_HOME` to an existing cache if
needed; builds are offline. `--config FILE` passes the same Cargo configuration
to both builds. `--validate-only` skips timings. `--rounds`, `--radii` and
`--timeout` control timing samples; the default is three alternating rounds at
radii 1, 10, 1e6, 1e12, 1e18, 1e24 and 1e30, plus one bounded run at 1e38 on
each side. Radii through 1e6 repeat 100,000 times per process, through 1e12
repeat 10,000 times, through 1e18 repeat 100 times, and through 1e24 repeat
three times. Larger radii run once per process.

The script builds separate release executables and records their source,
binary and lockfile hashes, compiler version, dependencies and commands in
`results.json`. It checks that Cargo selected each requested source and that
both probes resolved the same dependencies. Each timing sample starts a fresh
process. The measured interval covers parser construction, complete iteration
and destruction; process start is recorded separately as `wall_s`.

Correctness checks precede the timings:

- 1,095 deterministic cases and clone positions cover ordinary paths, empty
  and malformed input, tiny and large values, absolute and relative arcs,
  degenerate arcs, repeated close commands, implicit moves, and smooth commands
  after arcs. This includes a fixed-seed mixed-command corpus.
- Every result is encoded with a variant tag and the exact `f64` coordinate
  bits. Error values and the number of yielded segments are included too.
  `before.bin` and `after.bin` must be byte-for-byte equal. `corpus.tsv` records
  the input and clone point for each case.
- Each iterator is cloned at the selected position, including while an arc's
  curves remain buffered. Original and clone must produce identical remaining
  results. The baseline also runs this check.
- Large candidate arcs at 1e24, 1e30 and 1e38 are checked curve by curve against
  the unchanged `kurbo::Arc::append_iter(0.1)` generator. This checks the count,
  order and every coordinate through the final endpoint without the baseline's
  quadratic buffer drain. It tests buffer fidelity, not the accuracy of kurbo's
  existing geometric approximation.

Timing samples report the total segment count and the exact final curve. When
both builds finish, those values must match. A timeout remains a timeout in the
report and is not assigned a made-up duration or speedup ratio. No performance
threshold determines whether a change passes. Large arcs still allocate and
generate all their curves; removing quadratic copying does not bound that work.

## Browser fixture

Open `page.html?radius=1e30&iterations=3` in matched browser builds, with a
timeout for the older parser. The fixture uses gradient-filled paths to exercise
usvg and prints `SVG_PATH_BUFFER_CHECKS` and `SVG_PATH_BUFFER_TIMING` JSON records.
It compares eight scripted changes with newly created equivalent SVGs, then
times path mutations followed by forced layout. It clears `reftest-wait` for
`--headless --exit --output screenshot.png`. Use an 800 × 600 viewport,
experimental features and `layout_svg_direct_drawing_enabled=true` on both sides.
The timed interval does not include a completed GPU frame. Compare the geometry
records and screenshots separately from the timing samples.
