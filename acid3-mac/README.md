# Private macOS Acid3 validation

Use this temporary kit on the **unformatted** [Mac source from #79](https://github.com/jonathanKingston/browser-engine-experiments/tree/c2f8fef167da88d472eec26ffa43741c52a607bb) or a continuation with the same prefix. No later Mac source or browser result is assumed. This kit does not assign project stage numbers or bring in the unrelated layout, backdrop or font changes.

The [private source commit](https://github.com/jonathanKingston/browser-engine-experiments/tree/fd988dd7b31ebbe44081ac905e7e7109aa82a9ae) supplies media queries, iterator removal, XML byte handling, iframe SVG access, HTML parser notifications and object loading. The Mac loader adapts the existing image cache and navigation code. It includes both HTTP error-event timing and nested fallback suppression. The Mac source already provides object URL reflection and SVG lengths. The other three changes cover object document access, XML matching and SVG text character counts.

## Check the source

Use absolute paths. Set `kit` to this directory, `repo` to the private tracking clone, `replay` to a dedicated staged Mac engine replay, `sources` to the parent of a clean local html5ever repository pinned at `d7232d746d3112f08926d169591576bd12fe2fdf`, and `run` to a fresh directory outside the engine and WPT checkouts. Use Python 3.9 or newer. The tool reads the private refs locally, including the verifier from [#75](https://github.com/jonathanKingston/browser-engine-experiments/pull/75) at `5ef48350d4f8aab5293970c7ecf279d5727c18f9`.

```sh
(cd "$kit" && shasum -a 256 -c SHA256SUMS)
mkdir -p "$run"
python3 -B "$kit/prepare_acid3.py" --tracker "$repo" \
  --sources "$replay" --html5ever-source "$sources/html5ever" \
  --local-pins "$repo/servo/pins.json" --allow-drafts --out "$run/tracker"
(cd "$run/tracker" && shasum -a 256 -c SHA256SUMS)
```

* The example uses an unpublished local `servo/pins.json` and the actual patch files alongside it. Omit `--local-pins` for the original #79 replay. Replace it with `--base "$commit"` for a later private commit, using the full commit ID.
* `--allow-drafts` allows the three reviewed local candidates only where a source commit is missing. For a committed sequence use `--tip "$tip"` and omit the flag. To check only the current committed prefix, replace the flag with `--through objectchild`.
* The helper validates the original source prefix, reconstructs every added patch since that prefix, verifies every recorded tree and checks touched files against reviewed before and after hashes. It skips matching existing changes, applies the remainder using private indexes and reverses them. A changed source file stops preparation for review. Bare object stores support source checks only.
* Review `tracker/source.json` for input hashes, existing changes, dependency trees and sources. The generated tracker contains only newly required Acid3 patches under `servo/acid3-local/`. Resume from the exact prepared replay.

If the private [formatting guard from #67](https://github.com/jonathanKingston/browser-engine-experiments/pull/67) is available locally, the following command checks only the new code. It uses Servo's pinned Rust 1.99.1 toolchain. The formatting refresh itself is unnecessary for this check.

```sh
python3 -B "$kit/guard.py" --tracker "$repo" --bundle "$run/tracker" \
  --sources "$replay" --html5ever-source "$sources/html5ever"
```

## One build and two checks

Use a clean full WPT checkout at `c154e12b61df783fb65da501f1b414c4a35db3bb`. These commands advance the dedicated replay and use the same release binary for both checks.

```sh
(cd "$wpt" && shasum -a 256 -c "$kit/WPT-SHA256SUMS")
stage=$(cat "$run/tracker/target.txt")
python3 -B "$run/tracker/scripts/replay_servo.py" --out "$replay" \
  --sources "$sources" --through "$stage" --build --jobs 6
python3 -B "$run/tracker/scripts/servo_acid3.py" --out "$replay" \
  --stage "$stage" --wpt "$wpt" --evidence "$run/mac-evidence"
```

Keep the two raw reports, binary checksum and source manifest together. Both runs must independently pass tests 0–99 exactly once. Report the two visual comparisons separately and keep all existing measurements unchanged.
