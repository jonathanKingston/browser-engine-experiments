# Final pending replay and formatting check

Passed on experiments HEAD `d2b5806b5b829f7cb6cbfea6fb67b14c5d5e8c4b`.
Only the six files from `package-svgtextpaint-validated/pending/svgtextpaint` were copied into
`repo/servo/pending/svgtextpaint`. Predecessors, pins, score files and main README were not edited.

The latest history repair changes 729 stage metadata entries, from stage 12 `singleaxis` through
stage 740 `fieldsetflow`. Compared with measured experiments commit bd5665ed, all upstream pins,
stage names and final landed source trees remain identical. The final check therefore resumes
the earlier clean 3,213-stage replay at its verified endpoint; it does not claim to freshly replay
all repaired historical stages. It applies the four pending stages in order and validates the
new final trees from the validated package.

Canonical `land_servo.py --check` passed: seven Servo Rust file changes and zero new formatting
differences. The independent default-config SVG-crate check passed two usvg files and one resvg
file with zero new formatting differences. Both jobs used the shared native lock, owned output
and local read-only source references. No build was run.

The existing warning about the historical svgdirectspeed/paintonlystyles comparison is expected:
its saved Servo trees predate the current landed baseline. The new stage records the actual
baseline and validated source trees. The measured-to-validated source delta is only
`crates/usvg/tests/text_fill.rs`, and build records report the identical binary SHA-256
`0ee30fa347e45bcb309b93d4aaf2af01775bcffca8d36d97fdbe168efb9d532b`.
The validated usvg tree is `6fc883818caf95e04408968701186a012fb5e99e`.

Full identities, file hashes, checks and log digests are in final-pending-check.json.
Logs: check-pending-final.log and check-crate-format-final.log.
