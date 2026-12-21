# Private formatted Acid3 source replay, revision 2

The unchanged [private #75 baseline](https://github.com/jonathanKingston/browser-engine-experiments/tree/5117cd18ad1fe052ab57a850bff822fd4b43720e) has the same 566-stage pins as [the formatting refresh](https://github.com/jonathanKingston/browser-engine-experiments/tree/50fbe120f337cd1d21f34aa6c7593f2e5752994b). The ten unnumbered additions run from `screenmedia` through `textcount` and then `zerometrics`. This isolated replay omits the six unrelated Linux changes through private #72. Existing object URL and SVG prerequisites remain in place.

The [source tip](https://github.com/jonathanKingston/browser-engine-experiments/tree/db43892cc0cdabd6c778a606bdc300b1d5088039) supplies eight numbered inputs and the corrected zero-size font logic. The `objectchild` port integrates the Mac image cache, navigation, timing and nested fallback logic. The revised private SVG text candidate dereferences the computed whitespace property before matching its value. This changes the Servo tree at `textcount` and `zerometrics`. Start from `xmlmatch` or an earlier target if you have the previous revision. The font patch checks `Au::zero()`. The HTML parser uses a separate checkout at `d7232d746d3112f08926d169591576bd12fe2fdf` and retains the existing shared markup5ever registry dependency.

## Use a named target

Set `tracker` to this directory, `sources` to the local pinned source repositories and `replay` to a dedicated replay directory. Use absolute paths. The tracker includes all earlier patch bodies. Source histories, binaries and browser results are excluded.

```sh
(cd "$tracker" && shasum -a 256 -c SHA256SUMS)
target=$(cat "$tracker/target.txt")
python3 -B "$tracker/scripts/replay_servo.py" --out "$replay" \
  --sources "$sources" --through "$target" --build --jobs 6
```

The default target is `zerometrics`. Use `numbered-target.txt` for `textcount`, the earlier numbered candidate. `prefixes.json` also records the `objectchild` and `objectdocs` source trees. The replay resumes from matching sources and moves forward. Use separate checkouts for earlier revisions.

For a controlled repeat, set `wpt` to the full clean pinned WPT checkout and `evidence` to a fresh directory outside both checkouts. Use one evidence directory per target and platform.

```sh
(cd "$wpt" && shasum -a 256 -c "$tracker/WPT-SHA256SUMS")
python3 -B "$tracker/scripts/servo_acid3.py" --out "$replay" \
  --stage "$target" --wpt "$wpt" --evidence "$evidence"
```

The [patch list](patches.csv) identifies both original and applied hashes. The [source checks](validation/resume.json) verify all eight dependencies at each named boundary. The [format checks](validation/guard.log) cover the new Rust changes only. Both numbered and visual results still require browser validation. Preserve the two independent visual outcomes and keep platform evidence separate.
