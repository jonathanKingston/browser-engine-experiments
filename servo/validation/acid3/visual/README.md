# Acid3 PNG check for the private Mac replay

`acid3_visual.py` runs offline with Python 3.10+ and Pillow. It reads the original [#75 evidence format](https://github.com/jonathanKingston/browser-engine-experiments/blob/0154b43103606cbdd7791fad48a1460af8f4dadf/scripts/servo_acid3.py) and two separate unmodified PNGs. It never starts Servo or WPT. It writes JSON to stdout only after verification.

Set `pair` to the original evidence folder containing `summary.json`, `first.json`, `second.json`, `first.sha256` and `second.sha256`. Set `shots` to the independent PNG directory. Use the executable SHA-256 recorded during capture. Identical image bytes can occur on different builds.

```sh
python3 -B acid3_visual.py "$pair" "$shots/acid3.png" "$shots/acid3-ref.png" \
  --capture-sha256 "$capture_digest" --pins "$new_tracker/servo/pins.json"
```

For a saved direct probe, substitute `--profile "$shots/profile.json"` for the digest argument. The profile must record `binary` (stage), `binary_sha256`, `wpt` and `profile` (`runnerlike` or `wpt`). The optional pins check verifies every recorded source tree. In the reordered 823 overlay the final stage is **wdcaret**. Use the original pins for the measured history.

Both reports must match their recorded SHA-256 values, executable sidecars, stage, platform, time order, 100 distinct numbered tests, summary and WPT revision. The original visual verdict is retained separately. The raw PNG SHA-1s must match the report's screenshot hashes for the test and reference in that order. The default requires both invocations to match. If the PNGs differ between runs, use `--run first` or `--run second` with each run's own pair. Both reports still undergo integrity checks.

The comparison counts each pixel with any unequal RGB channel, without tolerance, masking or resizing. It reports maximum channel deltas, separate alpha differences and the image viewport in physical pixels. Bounds include left and top and exclude right and bottom. The CSS viewport and scale cannot be inferred from PNGs alone. A missing screenshot hash, mismatched capture or different image dimensions stops attribution. A passing visual report may omit both PNG hashes.

The tool checks consistency with a trusted summary and capture record. It cannot authenticate an untrusted set of inputs. Keep the original evidence, binary record and PNGs together. [Independent capture notes](CAPTURE.md) describe obtaining raw images on the same Mac. [Linux checks](checks.log) are offline verification examples and do not predict Mac font rendering or pixel bounds.
