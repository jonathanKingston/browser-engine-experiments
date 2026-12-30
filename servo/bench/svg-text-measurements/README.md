# SVG text measurement preparation

Run the same pages on two optimized Servo builds:

```sh
python3 servo/bench/svg-text-measurements/run.py \
  --binary before=/absolute/path/to/before \
  --binary after=/absolute/path/to/after \
  --font /absolute/path/to/pinned-wpt/fonts/Ahem.ttf \
  --source-identity /absolute/path/to/source-identities.json \
  --out /absolute/path/to/new-results \
  --rounds 3 --sizes 0 1 64 128 256 512 2048 \
  --control-sizes 64 512 2048
```

Use a new output directory for every run. The runner serves only local fixtures,
uses isolated browser profiles and caches, and records binary, page and font
hashes. On macOS it uses short temporary-path aliases for Unix-domain sockets.
Each browser job takes the advisory lock at
`/private/tmp/skim-perf-native-work.lock` and releases it when the job ends.
Other native builds and timed runs on the machine must use the same lock.

`positions.html` warms unchanged text, then measures seven alternating pairs of
all-character and repeated-middle queries. Each sample makes N calls and reads
their coordinates into checked checksums. It covers empty and single-character
roots as well as larger labels. Three launches reverse size and binary order.

`controls.html` measures unchanged nested text and changed plain/nested text.
Each sample makes 32 calls; changed-text samples also include the setter, style
flush and shaping work. Strings are prepared before timing. These controls
check the cost of preparation outside the fast path.

`changes.html` compares warmed, scripted mutations with fresh equivalents,
including selection offsets and range boxes before fresh insertion. It covers
text, whitespace, UTF-16, inherited and stylesheet fonts, delayed font loading,
viewport changes, target ranges, text paths, SMIL and Web Animation seeks,
adoption, reparenting, disconnection and transitions into/out of plain text.

The runner compares actual outputs across binaries as well as each page's
assertion results. It saves every sample and individual failure in `all.json`
and a summary in `summary.json`; changed output or incomplete runs fail.
`control-urls.txt` selects existing geometry, selection, range and hit-test WPT
controls for the project's WPT runner. These focused runs do not update a
whole-browser performance or WPT score.
