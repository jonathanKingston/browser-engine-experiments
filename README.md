# Browser engine experiments

We compare patched and unpatched builds of the Servo browser engine to see which [Web Platform Tests](https://github.com/web-platform-tests/wpt) start passing and which start failing.

The **[Servo dashboard](https://jonathankingston.github.io/browser-engine-experiments/)** shows results from complete runs separately from focused measurements and estimates.

[Browse the Servo patch series](servo/README.md#patch-series), [reproduce the comparison](servo/README.md#reproduce-the-comparison) or [build and test a patch](servo/README.md#replay-a-patch).

We also test [Blitz patches](blitz/results/parity/README.md) in a separate experiment.

## Contributing

The [Servo patch order](servo/pins.json) includes changes to Stylo and Taffy. [Park new Servo stages](servo/README.md#park-and-land-stages) before opening a pull request.

Run the same tests before and after each patch. Check for lost assertions even in files that still fail. [Prefer an upstream Servo fix](servo/README.md#prefer-an-upstream-servo-fix) and shrink or drop a patch when upstream covers its behavior.

Format changed Rust files with Servo’s rustfmt configuration before generating each patch. Run the [formatting check](scripts/check_patch_format.py) from the repository root.

```sh
rustup toolchain install 1.99.1 --profile minimal --component rustfmt
RUSTUP_TOOLCHAIN=1.99.1 python3 scripts/check_patch_format.py
```

## License

The scripts, documentation and results in this repository use the [MIT License](LICENSE). Each patch keeps the license of the files it changes. A notice inside a patch takes precedence.

* Patches to Servo and [Stylo](stylo/patches), including the `*-stylo.patch` and `*-webrender.patch` files in the [Servo series](servo/patches), change files under the [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/). The [ready-made counter styles](servo/patches/0023-international.patch) keep their W3C license.
* Patches to [Taffy](taffy/patches), including the `*-taffy.patch` files in the Servo series, use Taffy’s MIT License.
* The `*-csp.patch`, `*-http.patch`, `*-httparse.patch`, `*-keyboard-types.patch`, `*-rtc.patch`, `*-rtc-ice.patch`, `*-rtc-sctp.patch`, `*-url.patch`, `*-usvg.patch` and `*-xml5ever.patch` files in the Servo series use MIT OR Apache-2.0, like the crates they change. The `*-hyper.patch` and `*-urlpattern.patch` files use the MIT License of theirs. The `*-surfman.patch` files use MIT OR Apache-2.0 OR MPL-2.0, like surfman.
* [Blitz patches](blitz/patches) use MIT OR Apache-2.0, like most of Blitz, with these exceptions under MPL 2.0:
  * Changes to Blitz’s `default.css`, which is an MPL 2.0 file.
  * The table files `servo_columns.rs`, `collapsed.rs`, `servo_rows.rs` and `anonymous.rs`. They are derived from Servo and keep their MPL 2.0 notices. Later patches to them are also under MPL 2.0.
  * Changes elsewhere that cite Servo’s source in a comment. Treat these as MPL 2.0 too, even though the files around them use Blitz’s license.

Blitz takes contributions under MIT and Apache-2.0, so [its maintainers can’t accept code adapted from Servo](https://github.com/DioxusLabs/blitz/pull/2036). Keep the Servo-derived changes out of patches sent to Blitz.
