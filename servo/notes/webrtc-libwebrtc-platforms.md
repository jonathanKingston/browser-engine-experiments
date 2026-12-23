# libwebrtc on other platforms, in CI and as the default

What it costs to build [the libwebrtc backend](webrtc-libwebrtc.md) on more than Linux x86_64, checked on 23 December 2026 with LiveKit’s `webrtc-a6e4448`.

## Recommendation

**Keep `rtc` as the default for now.** Use libwebrtc for the scored runs on Linux x86_64 and macOS arm64 once these are done:

1. The whole browser builds with it on a Mac, and a pair of WPT runs there loses nothing. Only the WebRTC crate has been built and tested on macOS so far.
2. The notices of the archive are in `license.html`.

It cannot be the default on every platform Servo supports. There is no archive for OpenHarmony, and the one for Windows does not fit Servo’s C runtime. `rtc` has to stay for those, or they lose WebRTC. Before codecs are linked, [the patent position of H.264 and H.265](#licenses) needs a decision that this page cannot make.

| Cost | `rtc` | libwebrtc |
| --- | --- | --- |
| Platforms | All that Servo supports | Linux and macOS |
| Download for each clean build | None | 156 to 272 MB |
| Space for the unpacked archive | None | 0.7 GB on Linux x86_64, 1.2 GB on macOS arm64 |
| Compiler | Rust | On Linux also clang 21.1 or later. On macOS, Xcode |
| Release binary, Linux x86_64 | 259.8 MB | 266.1 MB, more with codecs |
| Notices | From Cargo | Also those of the archive, by hand |
| Updates | Cargo | New checksums, and a rebuild of the shim against headers without a stable interface |
| Trust | Source on crates.io | Binaries built by LiveKit’s CI, with checksums but no signatures |

## Archives

All 11 digests are on GitHub’s release page. The nine that Servo could use were downloaded and match. Sizes are in MB (10⁶ bytes). The release has no signatures, attestations or checksum file, so a digest only shows that the file has not changed since.

| Archive | Zip | Library | C++ library | State |
| --- | ---: | ---: | --- | --- |
| `linux-x64` | 156 | 86 | Its own | Built and tested |
| `linux-arm64` | 172 | 65 | Its own | Shim compiled, not linked or run |
| `mac-arm64` | 272 | 721 | The system’s | Crate built and tested |
| `mac-x64` | 229 | 514 | The system’s | Read only |
| `win-x64` | 114 | 89 | MSVC | Does not fit |
| `win-arm64` | 113 | 78 | MSVC | Does not fit, read only |
| `android-arm64` | 162 | 54 | NDK 30 | Read only |
| `android-arm` | 160 | 56 | NDK 30 | Read only |
| `android-x64` | 163 | 58 | NDK 30 | Read only |
| `ios-device-arm64` | 224 | | | Not downloaded. Servo has no iOS port |
| `ios-simulator-arm64` | 224 | | | The same |

`rtclibplatforms` adds the checksums of the two macOS archives and of `linux-arm64`. The build still stops on other targets, with a message.

| Archive | SHA-256 |
| --- | --- |
| `linux-x64` | `f132b5744dc5b3d0a4a5cf5e06b8331a0a71fc955e73901cacb9f0ca027031fa` |
| `linux-arm64` | `a64d2f14e125e51ceb7a855527401df0d3fce21772c67e2aef95afff0caebdf3` |
| `mac-arm64` | `60a360bf5789ba95d3291b5f6686c4356cf64592f4bd41373ee59c6f45044546` |
| `mac-x64` | `201fcf2792e0a76bb8a33d3d64f455fbb1984b1da48dadb3ae812352966f229a` |
| `win-x64` | `464c2aff2ff84f78e08c205a21cff82ef093a2532cf0bd800bb34347a0f0360c` |
| `win-arm64` | `c261d5a05b6f9ae0daca9dcfd2e55cf64ea34a013f452c14f923c71c9120c030` |
| `android-arm64` | `7641a3e48fc13462a6cf1411e4fba21563c47c0087bc4806df105f5c05786a80` |
| `android-arm` | `bd6386ed51032faef73bd796c2794a54cda296375d983637743cfcc63b1b1db2` |
| `android-x64` | `a505a123f1a78861c1294868355da4b1efce55b6d74630dfd0bc787c46d0b514` |

### Linux arm64

The shim compiles with LLVM 21.1.8 and the headers in the archive. Linked with undefined symbols allowed, it needs only the system’s C, maths and thread libraries, the unwinder and the compiler’s runtime. It uses the same settings as x86_64. No arm64 machine or C library was available to finish the link.

### macOS

The tests of `components/webrtc` ran on a `macos-15` arm64 runner with this patch. With Xcode 16.4, 50 passed and 6 were ignored, the same as on Linux x86_64, and three more runs agreed. With Xcode 26.3 they passed too. The x86_64 archive was only tried with LLVM’s linker on Linux.

* **Compiler.** The archive uses the system’s libc++, so Xcode’s clang compiles the shim. It was built with the SDK of Xcode 26.0 for macOS 10.15 or later. Servo asks for 13.0.
* **Link order.** `sdk.o` holds LiveKit’s whole Objective-C SDK in one member. It is first in the archive and has a weak copy of a function of `std::string`. When the linker looks for that function there before libc++, it adds the member, and with it the codecs, camera and screen capture. In a trial link with `ld64.lld` this made 18.2 MB instead of 10.0 MB. The build script therefore names libc++ first and does not bundle the archive into the Rust library. With Xcode 16.4, the test binary then has no symbols of the codecs or of VideoToolbox’s encoder.
* **Frameworks.** AVFoundation, AudioToolbox, CoreAudio, CoreFoundation, CoreGraphics, Foundation and Security. Capture or hardware codecs will need `sdk.o` and more frameworks.
* **Symbol names.** LiveKit renames the symbols of BoringSSL and FFmpeg only on Linux. On the others, a second copy of OpenSSL, BoringSSL or FFmpeg that is linked statically would clash. Servo’s lock file has neither OpenSSL nor BoringSSL, and `aws-lc` has its own prefix.

### Windows

The objects are marked `RuntimeLibrary=MT_StaticRelease`, which is the static C runtime. Rust and Servo use the dynamic one, and MSVC’s linker refuses to mix C++ objects of both. It needs an archive built with the other setting, or all of Servo with `crt-static`. Neither was tried.

### Android and OpenHarmony

The Android archives are built with NDK 30, and Servo’s CI uses NDK 29. They call a function of libc++ that LiveKit says the static library of NDK 28 stopped exporting, so LiveKit ships a replacement for it. VP9 and H.264 are off. LiveKit publishes nothing for OpenHarmony.

## Licenses

This is a reading of the files, not legal advice.

**Notices.** Each archive has a `LICENSE.md` of about 200 KB, which differs between targets. A distributed build must include the notices of what it links. `cargo about` only sees crates, so `license.html` would miss all of them. Adding the whole file is the simple choice. Two things to know:

* It lists FFmpeg under the texts of the GPL, versions 2 and 3, because LiveKit joins every license file of a project. The FFmpeg inside the libraries for Linux x86_64, macOS arm64 and Windows x86_64 says “LGPL version 2.1 or later” of itself.
* It omits WebRTC’s `PATENTS` file, and the characters in it are escaped for HTML.

Today’s Linux build links WebRTC, Abseil, BoringSSL with Fiat, libsrtp, libyuv, libc++ and libc++abi, going by its symbols. All of these have permissive licenses.

**Codecs.** The current shim links none. The test binary has no symbols of FFmpeg, OpenH264, libvpx, libaom, dav1d or Opus. The archives contain them, so this changes when tracks and media need codecs:

| | Linux | macOS | Windows | Android |
| --- | --- | --- | --- | --- |
| H.264 encoder, OpenH264 | Yes | Yes | Yes | No |
| H.264 decoder, FFmpeg | Yes | No, uses VideoToolbox | Yes | No |
| AAC decoder, FFmpeg | Yes | No | Yes | No |
| H.265 enabled | Yes | Yes | Yes | Yes |

* **FFmpeg.** Linked statically, the LGPL asks for its notice, its source, and a way to relink with a changed copy. An open source Servo can meet that. A closed product that embeds Servo would have more to do.
* **H.264 and H.265 patents.** The licenses above give no rights to the patent pools. WebRTC’s `PATENTS` covers Google’s own patents only. Cisco is known to pay for the OpenH264 binaries that it distributes itself, which these are not. Its terms could not be read from here, so check them.
* **What to do.** Give the factories only Opus, G.711, VP8, VP9 and AV1, so that the linker leaves out FFmpeg and OpenH264, and check the symbols in CI. Ask upstream or a lawyer before adding H.264. Two WPT pages need H.264 or H.265 profiles.

## CI

The build script needs the archive and compiles the shim even for `cargo check`, so a job that only checks types saves little. `servo-webrtc` does not depend on SpiderMonkey, which keeps a full test cheap.

A step in the `verify` job of `servo.yml` runs `scripts/servo_webrtc.py` on pull requests, on the series that the job has already replayed. `ubuntu-latest` has clang 21.1.8, so no other compiler is downloaded. FreeType’s development files come from Ubuntu’s archive, because a dependency of the media crates needs them.

The script looks for changed patches that touch `components/webrtc` or the media crates that it uses, and does nothing if there are none. It then tests every stack of pending entries that holds a changed one. Stacks are tested apart because they can conflict until they are rebased. `rtclibtransports` is always included while it is pending, because the feature does not compile before it. After the entries land, a changed patch in the series tests the end of the series. If the feature is missing there, Cargo fails and says so.

| Cost | Amount | How it is known |
| --- | --- | --- |
| Build, cold, with the download | 86 s | Measured on 4 cores here, with Rust 1.97 |
| Tests | 8 s | The same |
| Archive, each run | 156 MB, 4 s | The same |
| Crates and Git sources | 1.2 GB unpacked, 6 s | The same |
| Build directory | 2.2 GB | The same |
| Cache | None | Restoring one would take about as long as it saves |

On GitHub, the step took 2 minutes and 52 seconds for one stack on [#451](https://github.com/jonathanKingston/browser-engine-experiments/pull/451), with Rust 1.99.1. Cargo built for 1 minute and 42 seconds of that, and the tests took 8 seconds. The whole `verify` job took 16 minutes, most of it to replay the series, so its limit is now 30. Here, a second stack added about 25 seconds. The repository is public, and GitHub’s documentation says that standard runners are free there.

The same test on macOS took 13.5 minutes on the runner’s 3 cores: 8.6 to replay the series and 4.6 to build and test, of which Cargo took 2.9. It would need a job of its own. Run it by hand when the archive or the build script changes.

It would catch a patch that breaks the shim, the driver or their tests. It would not catch a page that breaks, a build with the feature of the whole browser, or anything on macOS. The stages between `rtctransports` and `rtclibtransports` still do not compile with the feature, so it tests the end of each stack and not each stage.

## Not checked

* The whole browser on macOS, any WPT page there, and how much the release binary grows.
* Linking and running on Linux arm64 and macOS x86_64.
* A build with GStreamer.
* Whether the archives can be reproduced from LiveKit’s scripts.
* Cisco’s terms for OpenH264, and FFmpeg’s own checklist for the LGPL. Both sites were out of reach.
