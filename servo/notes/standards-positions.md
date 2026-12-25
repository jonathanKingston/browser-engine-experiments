# Vendor positions and WPT

**The positions can be graphed against WPT, and they hardly limit either browser.** Features that Mozilla opposes account for 374 of the 15,703 pages Firefox fails. Features that WebKit opposes account for 512 of Safari's 27,058. Passing everything else would put Firefox at 99.7% and Safari at 99.6%.

The more useful figure is lower. If each browser passed only the pages of features that it already ships or that its vendor supports, Firefox would go from 87.3% to 93.9% and Safari from 78.1% to 86.4%.

| Of 123,550 pages | Firefox | Safari |
|---|---:|---:|
| Passes today | 107,847 (87.3%) | 96,492 (78.1%) |
| Fails, already ships the feature | 4,119 (3.3%) | 6,369 (5.2%) |
| Fails, supports the feature | 4,056 (3.3%) | 3,928 (3.2%) |
| Fails, no position found | 6,210 (5.0%) | 16,006 (13.0%) |
| Fails, undecided on the feature | 944 (0.8%) | 243 (0.2%) |
| Fails, opposes the feature | 374 (0.3%) | 512 (0.4%) |
| **Passes today, already ships or supports** | **116,022 (93.9%)** | **106,789 (86.4%)** |
| **Ceiling: everything not opposed** | **123,176 (99.7%)** | **123,038 (99.6%)** |

The runs are Firefox 162.0 and Safari 27.2 from [`browsers.json`](../results/browsers.json), without the tentative pages, as on the rest of the dashboard. The positions were read on 25 December 2026.

## Reading the figures

- **WPT says little about opposed features.** Many never got tests, or the tests are tentative: 330 more opposed pages for Mozilla and 229 for WebKit. WPT has dropped its tests for others, such as Topics, Shared Storage and Protected Audience.
- **No position is not opposition.** Of the pages in that row, 1,153 of Firefox's and 8,596 of Safari's are from test262. JavaScript features rarely go through these repositories.
- **A ceiling is not a forecast.** 5,151 of the pages pass in none of Chrome, Firefox, Safari and Ladybird.
- **A position can be out of date.** Mozilla's is still neutral on speculation rules, from 2022. WebKit's is neutral on `scrollbar-gutter`, which Safari ships.

## The rules

A position is "supports" for Mozilla's `positive` and WebKit's `support`, and "opposes" for `negative` and `oppose`. "Undecided" is `neutral`, `defer` or `blocked`.

Each page that a browser fails goes in one group:

1. A position on the page's feature decides. When several cover the page, opposed wins, then undecided, then supported.
2. Without one, the page counts as shipped when `web-features` says that the tested version supports the feature.
3. Otherwise there is no position.

Requests are linked to pages by the feature id or caniuse entry they give, by a specification address that `web-features` or a WPT `META.yml` file also gives, or through the other vendor's request for the same proposal. When requests name directories, only the longest path counts. So Mozilla's support for the `<geolocation>` element stands beside its opposition to the wider `<permission>` element.

[`position-links.json`](../position-links.json) replaces those links where they were wrong. The usual fault is a small change that gives the address of a whole specification. An entry with no links covers no page.

## What it misses

- 178 of Mozilla's 566 positions and 91 of WebKit's 265 match a page. The rest have no page of their own, or no address that leads to one. I looked for pages by hand for the opposed and undecided ones. I did not for every supported one, so the "supports" row is a lower bound.
- A feature's pages in shared directories aren't found. For example, a permissions policy test for Web Bluetooth isn't counted as opposed.
- WebKit opposes sensors under the title "Gyroscope, Accelerometer, Magnetometer, Orientation, Motion". I applied that to the Generic Sensor APIs, not to device orientation events, which Safari ships on iOS.

## Repeating it

`python3 scripts/servo_positions.py` prints both tables from the saved copy. To refresh that copy, get a checkout of WPT at the pin and an unpacked `web-features` package. [The Baseline note](baseline-features.md#repeating-it) has the commands for both. The WPT checkout only needs its `META.yml` files.

```sh
python3 scripts/servo_positions.py --save .runs/wpt package
```

Then read the changes to [`standards-positions.json`](../results/standards-positions.json), which has one request to a line. A new opposed or undecided request may need an entry in `position-links.json`.
