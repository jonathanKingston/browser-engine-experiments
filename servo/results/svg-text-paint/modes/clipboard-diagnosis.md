# Clipboard tab-check diagnosis

The unchanged tab harness runs two browser instances concurrently by default.
Their clipboard cases overwrite the same system clipboard. Focused repeats
reproduce cross-step payload collisions on both baseline and candidate; all
serialized focused repeats pass. This is a harness scheduling problem exposed
by the validation, not evidence of an SVG-label rendering regression.

The initial candidate result remains intact in
`work/mode-validation-after/tabs.json`: 51 of 52 mode-runs matched, and single
mode read `text` after closing where `text 2` was expected. The original
404-page batch reports also remain intact: 3,663 results agreed across four
runs, with no unstable results or differences between modes.

## Source mechanism

- `work/repo/servo/bench/webdriver-tabs.py:978` defaults to two jobs;
  lines 989–992 schedule each case's single and multi instances through a
  `ThreadPoolExecutor` without a clipboard-specific lock.
- The clipboard case at line 529 writes `text`, copies HTML/plain `bold`, and
  finally writes `text 2`. Another instance can overwrite the clipboard between
  any write and its later read/paste. The macOS shortcut at line 281 already
  uses Command. The old macOS note about Ctrl therefore does not explain this
  result; the initial run's HTML copy/paste also passed.
- `components/script/dom/clipboard/clipboard.rs:495` sends `SetClipboardText`.
  `components/servo/servo.rs:695` dispatches it to the clipboard delegate.
  `components/servo/clipboard_delegate.rs:284` and lines 305–315 use arboard's
  system clipboard, including headless runs. Its static mutex protects access
  inside one browser process, not between the two browser instances.
- Those clipboard source paths are identical in the before/after Servo trees.
  The Servo patch changes only `dom/svg/direct.rs` and the visibility of the
  existing XML-character validation helper. The clipboard fixture contains no
  SVG content.

## Same-case repeats

`work/clipboard_check.py` ran three rounds on each build with `--jobs 2` and
`--jobs 1`, using the original unmodified `webdriver-tabs.py clipboard` case,
one single and one multi run per job. The outer order reverses in the second
round. Each job acquired and released
`/private/tmp/skim-perf-native-work.lock`; no other process was stopped. Exact
binaries were hardlinked into private `servo/target/release` directories, with
resources archived from each recorded Servo source tree. The wrapper rechecked
binary and harness hashes after acquiring the lock.

| Build | Concurrent, jobs=2 | Serialized, jobs=1 |
|---|---:|---:|
| Baseline | 4/6 exact, 2 wrong | 6/6 exact |
| Candidate | 5/6 exact, 1 wrong | 6/6 exact |

No run panicked. All three focused losses were in multi mode:

- Baseline round 1 pasted `["", "text 2"]` instead of HTML/plain `bold`.
- Baseline round 2 read `bold` instead of the initial `text`.
- Candidate round 3 read `bold` instead of the initial `text`.

These are values written by another step of the concurrent case. Both binaries
show interference, and serializing the unchanged tests removes it in this
bounded sample. The exact original native clipboard-operation interleaving was
not traced, so its final `text` loss is retained rather than rewritten as a
passing result. No `KNOWN` exception was added or changed.

All 24 mode-run results, commands, timings, identities and failures are in
`work/clipboard-repeats/identity.json`; a compact summary is in
`work/clipboard-repeats/summary.json`, and each job retains its raw `tabs.json`
and console output.

## Identities

- Harness SHA-256:
  `644bb8248ac8c6d50be92170d5fa869f15171ec59d39a6e12b8d690e8cd631b6`.
- Baseline binary SHA-256:
  `0229f17667d9f8f4aea6f91b2b843aa550a2423c0dab8c8f87ee8d5416e76a82`.
  Servo tree: `615cc9b80a0688ae709e2b13d9f2988f964bb954`.
- Candidate binary SHA-256:
  `0ee30fa347e45bcb309b93d4aaf2af01775bcffca8d36d97fdbe168efb9d532b`.
  Servo tree: `e6e1a9e3a80d8cdbfe1327de2ba37d36caf91340`.
- Both resource trees: `d50b48419a13fe14abefec368824a7977230beaa`.
- Complete other-source, platform, build and native-backend identities are
  retained in `work/labels-before-build.json`, `work/labels-after-build.json`,
  and the repeat identity.

## Full serialized follow-up

`work/tabs_serial.py` runs all 26 unchanged cases in both modes on the final
candidate with `--jobs 1 --repeat 1`, under one native lock and private exact
resources. Its output directory is `work/mode-validation-after-serial-tabs`.
All 52 mode-runs passed exactly, with no known failures or panics. A separate
read-only check confirmed all 26 names, both modes once per name, every expected
result, and the saved report/harness hashes. Native execution took 46.11 seconds,
excluding lock wait. This is a validation duration, not a performance claim.

The final `tabs.json` SHA-256 is
`55ca6e5b6c5371f9596c62e59e049d84a26e912642fde52e0fcad3d9c7311710`.
Use this explicitly serialized follow-up when recording the final tab-check
result, alongside the unchanged four WPT mode reports. Preserve the first
concurrent 51/52 result and focused collision evidence in the accompanying
explanation. The check confirmed that the original report still lists
`clipboard` as wrong.
