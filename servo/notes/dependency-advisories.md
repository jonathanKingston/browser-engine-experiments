# Security advisories in dependencies

The Rust crates can be counted from Servo's `Cargo.lock` alone, in a few seconds. The newest stage, `svgcsstransform`, has **2 known vulnerabilities**, both of medium severity. Unpatched Servo at the pin has the same 2. The C and C++ libraries are mostly not in that figure. SpiderMonkey is the largest gap, and has 10 known fixes that the pin lacks.

Counted on 23 December 2026 with `cargo-audit` 0.23.0 and the [RustSec database](https://github.com/rustsec/advisory-db/commit/f3b69867a9eeeef0a428b3516badedabc40ad95e) of that day.

| Kind | With the series | Unpatched Servo |
| --- | --- | --- |
| Vulnerabilities | 2 | 2 |
| Unsound | 0 | 0 |
| Unmaintained | 7 | 7 |
| Yanked | 1 | 1 |
| Packages in `Cargo.lock` | 1,215 | 1,151 |

## Vulnerabilities

| Advisory | Crate | Severity | Fixed in | Why Servo ignores it |
| --- | --- | --- | --- | --- |
| [RUSTSEC-2026-0594](https://rustsec.org/advisories/RUSTSEC-2026-0594) | `cookie` 0.16.2 | 6.5, medium | 0.18.3 | `webdriver` 0.54.0 still needs `cookie` 0.16 |
| [RUSTSEC-2026-0459](https://rustsec.org/advisories/RUSTSEC-2026-0459) | `libsqlite3-sys` 0.36.0 | 6.8, medium | 0.39.0 | `sea-query-rusqlite` holds back `rusqlite` |

Both reasons still hold. The newest `webdriver` on crates.io is 0.54.0 and asks for `cookie` 0.16. The newest `sea-query-rusqlite` is 0.8.0 and asks for `rusqlite` 0.38.

Servo doesn't build the code behind the first one. The affected functions are in `PrivateJar`, which needs the `private` feature. The old `cookie` is built without features, and Servo's own cookies use 0.18.3.

The second one applies. Servo builds the bundled SQLite 3.51.1, and the fix is in 3.54.0. An attacker needs to get a crafted database and its `-wal` file opened, so it takes write access to the profile.

## Unmaintained and yanked crates

The unmaintained crates are `bincode` 1.3.3, `chrono` 0.4.45, `paste` 1.0.15, `ttf-parser` 0.25.1, `zbus_names` 4.3.5, `zvariant` 5.15.1 and `zvariant_derive` 5.15.1. None has a fixed version. Servo's `deny.toml` ignores each one, with a reason that the [saved result](../results/advisories.json) repeats.

The yanked crate is `owned_ttf_parser` 0.25.1. Versions 0.25.2 and 0.25.3 are available. `deny.toml` sets `yanked = "allow"` on purpose, so that an attacker can't push an update by yanking an old version.

Servo runs `cargo deny` in `./mach test-tidy`, and its list covers all nine advisories.

`cargo deny` 0.22.3 agrees with this count on both builds. With Servo's own `deny.toml` it passes the advisories. With the ignore list emptied, `unmaintained = "all"` and `yanked = "warn"`, it finds the same 2 vulnerabilities, 7 unmaintained crates and 1 yanked crate. Without `unmaintained = "all"` this version looks only at direct dependencies and finds none of the 7. Servo's CI uses 0.20.2, which was not tried.

## What the series changes

Of the landed stages, 21 change `Cargo.lock`. Together they add 64 packages and remove none. Most come from `webrtcbackend` (`rtc` and what it needs) and `webtransport` (`h3` and `quinn`). `originagentcluster` adds `sfv`. The other stages only connect crates that Servo already had. No added package has an advisory or is yanked, so the count stays the same. `webrtcbackend` also changes `deny.toml`, but only its list of allowed duplicates.

Patches waiting in `servo/pending` are not counted.

## C and C++ libraries

RustSec has an advisory for such a library only when somebody files one against the crate that wraps it. That happened for SQLite here, and the database has earlier ones for `aws-lc-sys` and `libz-sys`. It has none for `mozjs_sys`, `mozangle` or `freetype-sys`. For those, no advisory says nothing about whether the code is safe.

| Library | Version at the pin | Can it be counted? |
| --- | --- | --- |
| SpiderMonkey, in `mozjs_sys` | Firefox ESR 153.8 | Yes, from Mozilla's advisories. See below. |
| ANGLE, in `mozangle` | Firefox ESR 153.3 | Not yet. Mozilla's advisories name the component "Graphics: CanvasWebGL", which covers Firefox's own WebGL code too. |
| SQLite, in `libsqlite3-sys` | 3.51.1 | Yes, RustSec has it. |
| AWS-LC, in `aws-lc-sys` | 5.12.0 | Yes, as far as RustSec has it. |
| zlib, in `libz-sys` | 1.4 | Yes, as far as RustSec has it. |
| FreeType, in `freetype-sys` | 2.13.2 | Not from RustSec. Needs a lookup by version in NVD or OSV. |
| zstd, jemalloc, `fontsan`, `glslopt` | bundled in their crates | Not from RustSec. Needs the same lookup. |
| GStreamer and system libraries | the machine's own | Not from the pin. The version depends on where Servo is built or installed. |

### SpiderMonkey

Mozilla publishes its advisories as YAML on [GitHub](https://github.com/mozilla/foundation-security-advisories), by release. `mozjs_sys` takes its version from the Firefox ESR release it copies. Firefox ESR 153.9 fixed [103 vulnerabilities](https://github.com/mozilla/foundation-security-advisories/blob/abdc2eb04f721d77516ddeb6d01c56359d4cad94/announce/2026/mfsa2026-138.yml) on 8 December 2026. Of those, 10 name a JavaScript or WebAssembly component in their title: 8 high and 2 moderate. `mozjs_sys` 153.9.0-0 came out on 9 December, after the version at the pin.

Read the 10 as an estimate. It goes by the component in the title. Nobody checked each bug against the source or against how Servo uses the engine. The series doesn't change `mozjs_sys`, so both builds have the same 10.

This could become a second figure in the script. It needs the list of component names, and the ESR releases after the pinned one.

## How Chrome and Firefox do it

- **Firefox** runs [`cargo audit`](https://github.com/mozilla-firefox/firefox/blob/ea99c8e596d9ea298bab30943a18d7a01238ab69/docs/code-quality/lint/linters/cargo-audit.md) on its lock file as a lint, with an [ignore list](https://github.com/mozilla-firefox/firefox/blob/ea99c8e596d9ea298bab30943a18d7a01238ab69/.cargo/audit.toml) that links a bug for each entry. That list has the SQLite advisory above too, because Firefox links its own copy. `cargo vet` is separate: it records who reviewed each crate, not which advisories are open. Vendored C and C++ libraries have a `moz.yaml` with the upstream revision. Updatebot reads it and files updates, for ANGLE about weekly.
- **Chrome** gives each library a `README.chromium` with its version, whether it is security critical, and a `CPEPrefix`. Google's systems [match that against known vulnerabilities](https://github.com/chromium/chromium/blob/main/docs/adding_to_third_party.md). Most libraries must update automatically, and an exception needs approval.

Neither publishes a count of open advisories, so the dashboard can't show one beside Servo's.

## Repeat the count

```sh
cargo install cargo-audit --locked --root .runs/tools
python3 scripts/servo_advisories.py --cargo-audit .runs/tools/bin/cargo-audit --save
```

The script downloads `Cargo.lock` and `deny.toml` at the pin and applies the series' changes to these two files. It runs `cargo audit` on both versions and saves the result. Without arguments it prints the saved result. A full `replay_servo.py` run through `svgcsstransform` gave the same two files, byte for byte. Run it when the pin moves, when a stage changes `Cargo.lock`, and from time to time, because new advisories appear for old crates.

It must reach GitHub and `index.crates.io`. With `--no-fetch` and no local copy of the index, `cargo audit` can't tell whether a crate is yanked. It prints an error for each and still finishes. The script stops when that happens.

## Not checked

- The proxy refused `api.osv.dev`, `services.nvd.nist.gov` and `www.mozilla.org`, and the GitHub advisory API is closed to this session. An advisory that only those have is missing here. OSV would be the one to allow, because it takes a package and version and also covers some C and C++ libraries.
- The count covers the whole lock file, for every platform and feature. `chrono`, for example, comes in only with servoshell's optional Perfetto tracing.
- Apart from the two vulnerabilities above, nobody checked whether Servo reaches the affected code.
