# Validation records

`repository-checks.json` records the final 522-test repository suite (two skips) and result, score and pending checks on the integration base with this pending entry. Test durations are not browser performance measurements.

`final-pending-check.*` resumes from the previously clean 3,213-stage endpoint and verifies the pending chain including the final test-fixture correction. Integration main repaired historical-prefix patches but has identical final landed trees and predecessors. This is not a new clean replay of that repaired historical prefix.

`library-validation-summary.json` retains original attempts and identifies the passing before-v4/after-v4 controls and fixture-v2 helper tests. The resvg checks omit `memmap-fonts` on both sides to avoid an unrelated stale CLI initializer. They use filesystem font loading; the memory-mapped loading path is not covered by those checks. Text, system-fonts, SVGZ and raster images remain enabled. Diagnostic shared-target attempts are not passing validation evidence.

Rust test names contain `::`. [The archive filename mapping](crate-log-filenames.json) replaces those characters with `--` so the repository remains checkout-compatible on Windows. Compressed and uncompressed hashes prove that renaming did not change the logs. Original identity records and their source paths are preserved.
