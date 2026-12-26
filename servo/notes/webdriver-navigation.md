# Classic WebDriver navigation waits

[The frame checks](webdriver-parity.md) found that Servo echoed `pageLoadStrategy=none` and then waited for a delayed response. The pinned session code compares the quoted JSON representation of a string with unquoted names. Both `none` and `eager` select `normal` internally. The pinned [session WPT](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/classic/new_session/page_load_strategy.py) only checks the returned string.

## Wait and error behavior

The pending [patch](../pending/wdloadstrategy/servo.patch) reads the validated string directly. It follows the [WebDriver navigation targets](https://w3c.github.io/webdriver/#navigation) and uses the existing page-load deadline.

- `none` dispatches the navigation and returns without subscribing to load notifications. The next command can still see the old page.
- `eager` waits for the active top-level document to reach `interactive`. Parsing the head or finishing a child frame cannot release it. The constellation remembers the state for subsequent commands while resources are still loading.
- `normal`, also the default, waits for completion. Stops, prompts, closed windows and channel errors retain their existing paths. Expiry still returns the WebDriver `timeout` error.

The signal is specific to WebDriver. It leaves the embedder's regular page-load notifications alone. The Rust WebDriver message types change, including a status query in place of the old boolean. The in-tree servoshell uses the new types.

## Local client

Run `python3 servo/bench/webdriver-navigation.py PATH_TO_SERVO` from the repository root for each build. The [client](../bench/webdriver-navigation.py) uses loopback HTTP, temporary storage, one session per strategy and the same 600 ms page-load timeout. The server holds the chosen response until the command returns, with a separate three-second safety release that fails the check. The script case puts an iframe ahead of a parser-blocking script. The image case confirms that the document reached `interactive` while the image was held.

**14/18 → 18/18 navigations passed.** The table gives the response and elapsed milliseconds for each `POST /url`, before → after. Each measurement is one observation. The checks use ordering and document state.

| Strategy | Held document | Held script | Held image |
|---|---|---|---|
| `none` | timeout 603.0 → ok 1.3 | timeout 602.6 → ok 0.6 | timeout 612.7 → ok 0.7 |
| `eager` | timeout 601.9 → timeout 635.4 | timeout 602.4 → timeout 602.6 | timeout 607.9 → ok 11.4 |
| `normal` | timeout 603.0 → timeout 601.9 | timeout 601.8 → timeout 656.7 | timeout 640.9 → timeout 602.8 |
| default | timeout 602.3 → timeout 602.9 | timeout 601.8 → timeout 671.6 | timeout 607.3 → timeout 604.5 |

The next synchronous script in the patched `eager` session read the expected title, `interactive`, the last paragraph and `image.complete === false` before release. All pages reached `complete` after release, including the expected timeouts. All four unblocked controls succeeded on both builds. When the server released an image after a 200 ms delay, `normal` returned in 218.9 → 213.7 ms and the default returned in 225.5 → 222.6 ms. Both builds rejected relative URLs in all four sessions and rejected an unknown strategy with `invalid argument`.

## Focused WPT

[The paired report](../pending/wdloadstrategy/focused.json.gz) has the same **4/8 passing files and 71/82 passing subtests** on both builds. The passing files under `webdriver/tests/classic/` are `new_session/default_values.py`, `new_session/page_load_strategy.py`, `navigate_to/frame.py` and `navigate_to/user_prompts.py`. The eager reparse test in `navigate_to/navigate.py` also passed.

All 11 failures are unchanged. The nine `test_seen_nodes` cases in `navigate_to/navigate.py`, `back/back.py` and `forward/forward.py` got `no such element` when reading a stale element. The same-URL test saw history grow from one entry to two. In `refresh/refresh.py`, refresh lost the pushed history state. The client findings add no WPT passes.

## Exact pair

- Experiments `7c5191c90f249874339992ae40b04082a284cc1b`, stage 3054 `quietprocessexit` and that stage plus `wdloadstrategy` alone. See [all applied trees](../pending/wdloadstrategy/stage.json).
- Servo `158dd1a9887feeb86dae5d533e8e57273a1ee848`, tree `53a65a71ab139a364ce246f0e994597c4c656fb9` → `9494067df82167ae6bc99cfd5e78361597f9b847`.
- WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. One worker, headless Linux x86_64, `--process-mode process-per-site` with observed content processes, dummy media and `rtc`. Both quick release builds used Rust 1.99.1, optimization level 1, 64 codegen units and `CARGO_INCREMENTAL=0`.
- SHA-256 of the baseline executable `2ece5b1d180ed20b18d82a8e7067dd59857e5644e22a0dd2b1c6323ca5080ad1` and candidate `97d5dce6833da2f995232fe41adc28d70dc56aab6a9d5997ae78a6dc9cc8aad4`.

One run per build. No full suite, single-process, macOS, external site, other embedder or combined pending build was tested. The pin check in isolation covered the strategy match only. Both browser measurements use the applied series.
