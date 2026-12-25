# Features being removed

Some WPT tests cover features that a browser plans to remove. This list shows which gaps to leave alone. The tests stay in every score. The dashboard leaves out the 19 whose names say they are tentative, which include every test of the `unload` permissions policy.

[`removals.json`](../removals.json) names the features and their tests. The [dashboard](https://jonathankingston.github.io/browser-engine-experiments/#removals) shows how Servo does on them, using its estimate. The counts below are from the full run at stage 1210, `svgimagesize`.

| Feature | Plan | Tests | Servo passes | Of those Chrome and Firefox both pass |
| --- | --- | ---: | ---: | ---: |
| XSLT | [Chrome](https://chromestatus.com/feature/4709671889534976) planned to turn it off for most users in 158 and for everyone in 176 | 29 | 14 | 13 of 13 |
| The `unload` event | [Chrome](https://chromestatus.com/feature/5579556305502208) has it [off by default since 155](https://developer.chrome.com/blog/unload-deprecated-in-chrome), unless a site opts back in, and aims to remove it | 32 | 19 | 11 of 14 |
| The `unload` permissions policy | Part of the same change: it lets a site opt back in | 17 | 0 | None |
| Setting `document.domain` | [Chrome](https://chromestatus.com/feature/5428079583297536) deprecated it but has set no date, and its entry was last updated in 2023 | 16 | 14 | 14 of 15 |
| The CSS `overlay` property | [Chrome](https://chromestatus.com/feature/5103791907143680) proposed removing it, with no date | 18 | 8 | 8 of 8 |
| Fenced frames | [Chrome](https://chromestatus.com/feature/6366274495053824) proposed removing them from 156 | 9 | 4 | 4 of 4 |
| **All** | | **121** | **59** | **50 of 54** |

Leaving all 121 out would move Servo's pass rate in that run from 81.44% to 81.47%. On the pages that Chrome and Firefox both pass, it would stay at 92.78%.

Servo has no XSLT, and it is left out on purpose: this project will not add it. The 14 tests it passes only check for a crash.

## What this means for our patches

- **Leave alone:** XSLT, fenced frames and the ten `overlay` tests that only Chrome passes.
- **Events in removed frames:** the pending `frameunload` patch in [#343](https://github.com/jonathanKingston/browser-engine-experiments/pull/343) fires `pagehide`, `visibilitychange` and `unload` when a frame is removed. The specification doesn't, and [Chrome plans to stop](https://chromestatus.com/feature/5754395122860032) for frames that can script their parent. The patch has a preference, `compat_removed_frame_unload_enabled`. Check it again when Chrome's change ships.

## How the list was made

I read the 152 feature deprecations on [Chrome Platform Status](https://chromestatus.com/features) on 23 December 2026. I kept the ones that are still planned or under way and have tests in the pinned WPT revision. I matched the tests by name and folder, then read the `unload` tests whose names alone didn't settle it.

- **Only Chrome publishes a list like this.** Removals that only Firefox or Safari plan can be missing. Chrome says [both also plan to remove XSLT](https://developer.chrome.com/docs/web-platform/deprecating-xslt).
- **Helpers aren't counted.** Many tests set `document.domain` or listen for `unload` to test something else.
- **No tests left:** WPT has already dropped its tests for Topics, Shared Storage, Protected Audience, Attribution Reporting and Private Aggregation.
- **Left out:** the `block-all-mixed-content` directive has 116 tests that use it, but Chrome lists its removal as having no active development.

To refresh the list, read the feature deprecations again, edit `removals.json` and change its `checked` date. A test in `tests/test_servo_dashboard.py` fails if a listed page isn't in the pinned WPT revision.
