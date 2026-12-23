# Developer tools

This spike asked whether the "Developer tools" check on the dashboard can have a figure. It can. `scripts/servo_devtools.py` tries 51 features of a browser's developer tools and checks that each answer is right.

| Panel | Unpatched pin | Series, `svgcsstransform` | Firefox 162.0.2 |
|---|---:|---:|---:|
| Console | 6 of 7 | 6 of 7 | 7 of 7 |
| Inspector | 8 of 14 | 8 of 14 | 14 of 14 |
| Network | 6 of 9 | 6 of 9 | 9 of 9 |
| Debugger | 11 of 15 | 11 of 15 | 15 of 15 |
| Storage | 0 of 6 | 0 of 6 | 6 of 6 |
| All | **31 of 51** | **31 of 51** | **51 of 51** |

**The series changes nothing here.** The same features fail on both builds for the same reasons. No patch touches `components/devtools`, its debugger script or its tests. One changes two lines in the script side, to follow a changed signature.

The figure is our own list and not a standard score. The panels hold different numbers of features, and another list would give another percentage. Use it to see change, and compare it only with the other columns.

## What was run

Servo `875075355c` on Linux x86_64 (Ubuntu 24.04, four cores), headless, with the dummy media backend and experimental web platform features on. Firefox was the release build from archive.mozilla.org.

GitHub refused the release files of `servo-nightly-builds` in this environment, so there is no column for a published nightly. The unpatched pin stands in for it. It is Servo's `main` from 21 December 2026, two days before the runs.

```sh
export RUSTUP_TOOLCHAIN=1.99.1
python3 scripts/replay_servo.py --out .runs/servo-pair --through base --build --jobs 4
python3 scripts/replay_servo.py --out .runs/servo-pair --build --jobs 4
bin=.runs/servo-pair/servo/target/release
python3 scripts/servo_devtools.py --servo base=$bin/base --servo svgcsstransform=$bin/svgcsstransform \
    --firefox firefox=PATH/firefox --repeat 3 --save
python3 scripts/servo_devtools.py --saved
```

The run takes about four minutes for the three browsers. One browser with one run of each feature takes about a minute. `--only TEXT` picks features by panel or name.

## How the script measures

Servo's devtools server speaks Firefox's remote debugging protocol. The script is a client for that protocol and needs only Python. It starts a new browser for each feature, so a crash or a pause cannot spoil the next one. The page comes from a local server.

The script sends the messages that Firefox's own tools send, then checks the effect. After "Change a rule in a style sheet", for example, it asks for the computed color of a second element that the rule matches. A reply alone doesn't count.

Firefox runs the same features as the control. It passes all 51, so a failure on Servo is not a fault in the client.

A feature counts if it works in most runs. The table marks one that sometimes fails. `servo/results/devtools.json` keeps the reason for every failed run.

## What works

- **Console:** evaluating, opening objects, errors from expressions, messages as they come and from before the tools opened, and uncaught errors with their file and line.
- **Inspector:** the DOM tree, computed styles, the box model, matching rules, an element's own style, editing attributes, following attributes that a script changes, and event listeners.
- **Network:** requests with method and status, the requests of a page load, headers both ways and the response body.
- **Debugger:** sources and their text, setting and removing breakpoints, pausing on request, resuming, stepping over, in and out, local variables, and evaluating in the paused function.

## What fails

All of these fail on both builds.

| Feature | What Servo does |
|---|---|
| Complete a name | Completes globals such as `docu`, but nothing after a dot. |
| Change a rule in a style sheet | Writes the change to the selected element's `style` attribute. Other elements that the rule matches stay as they were. |
| Add a rule, hold `:hover`, edit HTML, delete an element | Does not know the message. |
| Follow an element that a script adds | Reports changed attributes only. |
| Timing | Counts the wait for the server as sending. A server that waited 400 ms gave `send` 401 and `wait` 0. |
| Sent body | Sends a list of bytes where Firefox expects an object with the text. |
| Block a URL | Does not know the message. |
| Breakpoint with a condition | Ignores the condition and always pauses. |
| Pause at `debugger` and on exceptions | Never pauses. The debugger script has no hook for either. |
| Call stack | Names the functions, but gives line 0 for every caller. |
| Storage, all six | Has no storage support. [servo#44268](https://github.com/servo/servo/issues/44268) is open. |

Two faults outside the count:

- **Pausing in code that was started from the console breaks the connection.** `setTimeout(() => outer(21))` in the console reaches the breakpoint, but asking for the stack then panics the client's thread: `Couldn't create frame`, then `Should never look for a nonexistent actor`. It happened every time, on both builds. The script therefore starts the debugger features from the page's own code.
- **A quick answer to a DOM change can panic the same thread.** Servo tells the client about the change while it still holds the list of changes. If the client asks for the list at once, `borrow_mut` fails with `already mutably borrowed`. This happened in 1 of 24 and 1 of 50 runs of the unpatched build. It may explain [servo#47635](https://github.com/servo/servo/issues/47635), but that was not checked.

Pull requests are open upstream for editing HTML and child changes ([servo#50651](https://github.com/servo/servo/pull/50651)) and for deleting elements ([servo#48260](https://github.com/servo/servo/pull/48260)). None of the faults were fixed here.

## Firefox as the client

A headless Firefox 162 also opened its own toolbox on both builds, at `about:devtools-toolbox?type=tab&id=ID&host=127.0.0.1&port=PORT`. The `ID` is the tab's `browserId` in the answer to `listTabs`. Marionette then selected each panel and read what it showed.

- The console, the inspector with its rules and computed styles, and the network list showed the page correctly.
- The debugger listed `script.js`, set a breakpoint, paused there, showed the variables and stepped to the next line. Callers had line 0.
- The storage panel opened empty.

This was done by hand with a throwaway script, which is not in the repository. It depends on private parts of Firefox's tools, and the table above doesn't use it.

## Servo's own tests

`./mach test-devtools` starts servoshell and connects with `geckordp`, a Python client for the protocol. Servo's full CI run leaves it out. It needs a `linux-devtools` try run. It covers the console (including `console.table` and completion), sources, breakpoints, stepping and ignored sources, the inspector, requests, style sheets, tab icons and navigation. It has nothing on storage, and nothing on the faults above except completion of globals and variables in scope.

**132 tests pass and 3 are expected failures, on both builds.** The three cover scripts in `srcdoc` frames. This ran them on a saved binary:

```sh
cd .runs/servo-pair/servo
.venv/bin/python -m pytest python/servo/devtools_tests --servo-binary "$PWD/target/release/base" \
    --script-path "$PWD/python/servo" -n 4 -q
```

These tests say that what Servo has keeps working. They can't say what is missing, so they are a check to run on a batch and not a figure for the dashboard.

## WebDriver BiDi

**Servo has none of it.** Its WebDriver server refuses the `webSocketUrl` capability that starts a BiDi session, and has no WebSocket server. Upstream skips `webdriver/tests/bidi` in `tests/wpt/include.ini`. [servo#42766](https://github.com/servo/servo/issues/42766) asks for it, and [servo#45266](https://github.com/servo/servo/pull/45266) and [servo#46258](https://github.com/servo/servo/pull/46258) are open.

| Saved run | `webdriver/tests/bidi`, 449 pages | `webdriver/tests/classic`, 256 pages |
|---|---:|---:|
| Servo, `base` | 0 | 128 |
| Servo, `svgimagesize` | 0 | 170 |
| Chrome | 350 | 192 |
| Firefox | 336 | 226 |
| Safari | 0 | 28 |
| Ladybird | 159 | 180 |

All 6,754 assertions on the 449 pages end in an error in both Servo runs. This could be a dashboard row of its own, because the saved full runs already give it.

## How Chrome and Firefox test theirs

Both test the protocol and the panels separately. The counts are test files on 23 December 2026, found by name.

- **Chrome** checks the protocol with scripts that send messages to a page and compare the text that comes back: 831 files in `web_tests/inspector-protocol` and 1,302 in `web_tests/http/tests/inspector-protocol`. The panels live in their own repository, `devtools-frontend`, with 1,018 unit test files and 244 that drive the whole tool in a browser.
- **Firefox** has 2,766 `browser_*.js` files under `devtools`. Each opens a real window with a toolbox. Smaller suites use only a JavaScript shell or a plain page. Another suite connects a new Firefox to an older one, which is the closest to connecting Firefox to Servo.
- Neither publishes a score that Servo could be compared with. Both suites depend on their own browser, so they can't run on Servo as they are.

## What a repeatable figure needs

- A build of the last stage and of the pin. Both were made here in under an hour on four cores.
- A Firefox binary as the control. Its protocol changes between versions, so name the version. When Firefox stops passing all 51, fix the script first.
- A new run after each rebase, because only upstream changes the figure today.

## Not checked

- A published Servo nightly, macOS or Windows, and content processes (`--multiprocess`).
- Workers, frames, WebSocket messages, the style editor, accessibility, memory, performance and responsive design.
- Large pages. The page here has ten elements.
- How the tools feel to use. A feature can count here and still look wrong in a panel.
