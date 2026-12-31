# Skim

[Skim](https://skim.here/) is an experimental browser engine built on [Servo](https://servo.org/).

We maintain [Skim’s patch series](servo/README.md#patch-series) here, independently of upstream Servo. The [pinned revisions and patch order](servo/pins.json) let us replay changes to Servo, Stylo and Taffy one at a time.

To see what a patch fixes or breaks, we run the same [Web Platform Tests](https://github.com/web-platform-tests/wpt) before and after applying it. The [Skim dashboard](https://skim.here/dashboard/) keeps full results separate from focused checks and estimates.

[Reproduce the comparison](servo/README.md#reproduce-the-comparison) · [Build and test a patch](servo/README.md#replay-a-patch)

Our [Blitz experiments](blitz/results/parity/README.md) have their own results.

## Contributing

[Look for an upstream Servo fix first](servo/README.md#prefer-an-upstream-servo-fix). Shrink or drop a local patch when upstream covers its behavior.

Run the same tests before and after your change. Check for lost assertions even on pages that still fail. [Park new stages](servo/README.md#park-and-land-stages) before opening a pull request.

Format changed Rust files with Servo’s rustfmt settings before generating the patch. Run the [formatting check](scripts/check_patch_format.py) from the repository root.

```sh
rustup toolchain install 1.99.1 --profile minimal --component rustfmt
RUSTUP_TOOLCHAIN=1.99.1 python3 scripts/check_patch_format.py
```

## License

The scripts, documentation and results use the [MIT License](LICENSE). Each patch keeps the license of the files it changes. A notice inside a patch takes precedence.

* Patches to Servo and [Stylo](stylo/patches), including `*-stylo.patch` and `*-webrender.patch` in the [Servo series](servo/patches), use the [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/). The [ready-made counter styles](servo/patches/0023-international.patch) keep their W3C license.
* [Taffy patches](taffy/patches), including `*-taffy.patch` in the Servo series, use Taffy’s MIT License.
* In the Servo series, `*-csp.patch`, `*-http.patch`, `*-httparse.patch`, `*-keyboard-types.patch`, `*-rtc.patch`, `*-rtc-ice.patch`, `*-rtc-sctp.patch`, `*-url.patch`, `*-usvg.patch`, `*-svgtypes.patch` and `*-xml5ever.patch` use MIT OR Apache-2.0. The `*-hyper.patch` and `*-urlpattern.patch` files use MIT. The `*-surfman.patch` files use MIT OR Apache-2.0 OR MPL-2.0.
* [Blitz patches](blitz/patches) use MIT OR Apache-2.0. Three exceptions keep MPL 2.0.
  * Changes to `default.css`.
  * The Servo-derived table files `servo_columns.rs`, `collapsed.rs`, `servo_rows.rs` and `anonymous.rs`, including later edits.
  * Changes elsewhere that credit Servo’s source in a comment.

Blitz accepts contributions under MIT and Apache-2.0, so [its maintainers can’t accept code adapted from Servo](https://github.com/DioxusLabs/blitz/pull/2036). Keep Servo-derived changes out of patches sent to Blitz.
