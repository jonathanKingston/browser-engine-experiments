# Navigating and observing WebDriver browsing contexts

This pending experiment extends the [context tree in Skim #945](https://github.com/jonathanKingston/skim-engine/pull/945).
A Classic client requests `webSocketUrl: true` to use the session's BiDi socket.
The experiment depends on the same [loopback prerequisite](../pending/wdloopback/note.md).
The [context commands](../pending/wdbidicontexts/note.md) and
[focus ordering](../pending/wdfocusorder/note.md) form one measured batch.
The active build and its full WebDriver results are unchanged.

## What the commands do

The server uses the existing WebView and browsing context IDs for
[`create`, `activate`, `close`, `navigate` and `reload`](https://w3c.github.io/webdriver-bidi/#module-browsingContext).
The command addresses its supplied context. Activating a tab preserves the selected
Classic window handle. The shell creates the tab and the constellation reports when
its first document is available. The navigation wait follows the pipeline that
started the load. A same-document fragment change gets a separate navigation ID.

Each WebSocket owns its [subscriptions](https://w3c.github.io/webdriver-bidi/#module-session).
Subscribing to `contextCreated` reports the existing matching contexts.
A top-level subscription includes its child frames. Overlapping subscriptions
deliver each event once. The server checks a list of subscription IDs before
removing any. A command awaiting a load leaves the socket free to answer
`session.status`. The fixture holds an image until it sees `domContentLoaded`
and a successful status reply, then releases it and checks the load event.
Classic `pushState` and `replaceState` calls also exercise `historyUpdated`.

## Focused Linux comparison on 1 January 2027

All three builds use stage 3213 (`texsuboffset`), Servo `158dd1a9887feeb86dae5d533e8e57273a1ee848`
and WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. Replaying `wdloopback`
on that stage gives Servo tree `908605578ac8fbbc1f67a94379d8ad0a1a834061`.
The release builds used process-per-site, dummy media, RTC and one WPT worker.
The context tree, intermediate and combined binaries were built with Skim
`7f542a05`, `c9797466` and `76b6340a` respectively. The engine inputs and
runner match the review base `c44dea18`.
The [paired results](../pending/wdfocusorder/focused.json.gz) preserve the
same 40 complete test files and every assertion on each build. Each comparison
starts at the tree from #945. The intermediate result below records what
happened before the keyboard fix.

| Pending stage | Servo tree | Native binary SHA-256 |
| --- | --- | --- |
| `wdbiditree` | `17341437b81409c820f0cc128dd471abf139a560` | `5a90fd115d17573545247a4aa165215ddf1096ff59a62c8110394b4c63ca05d7` |
| `wdbidicontexts` | `5008193006df823ec9719a695cae4873f961214f` | `72de912440f1514888355bde733f379d9c6e6e07c8b0f6e9e82d3e1076135ef5` |
| `wdfocusorder` | `ca7563de34cb78da5f2224efdfe42175a645eeb4` | `963e2ebd9535312ff7c471719370d7837c895d6b805d7c148a2f242edbceff22` |

| WPT scope | Files with getTree | Files with both patches | Assertions with getTree | Assertions with both patches |
| --- | ---: | ---: | ---: | ---: |
| BiDi browsing contexts | 0/25 | 13/25 | 2/229 | 192/229 |
| BiDi session | 1/7 | 3/7 | 1/102 | 79/102 |
| All selected BiDi | 1/32 | 16/32 | 3/331 | 271/331 |
| Classic Send Keys and timeouts | 7/8 | 7/8 | 91/92 | 91/92 |

The control stopped during setup for 122 assertions that needed
`browsingContext.create` and eight that needed `session.subscribe`. All 130 ran
through setup with the two patches. Of those, 107 passed and 23 failed later.
A further 161 failures became passes. No passing assertion was lost between
the two endpoints.

The 60 remaining BiDi failures reached unsupported commands or events.
Twenty-two needed `script.evaluate`, seven needed `script.callFunction`,
18 needed `browser.createUserContext`, 12 subscribed to `log.entryAdded`
and one subscribed to the script module.

### Frame retirement

The browser reports a removed subtree once, with its children. It sends the
snapshot before replacing the active document, even when the old document
stays in session history. In an earlier build, closing a parent produced three
events and cross-origin frame navigation could miss the destruction event.
Two alternating diagnostic pairs reproduced both failures on that build.
The updated build passed all six checks across the two repeats, including
same-origin navigation. These repeats do not enter the table.

### Why the batch includes a Classic fix

The intermediate build passed 271 of 331 BiDi assertions and 90 of 92 Classic
assertions. The new failure was occurrence 1 of
`test_send_keys_to_element_in_frame[cross_origin]` in
[iframe.py](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/classic/element_send_keys/iframe.py#L26).
The HTTP command succeeded, but the input was empty. On fresh local pages
the race appeared on both the context tree and the intermediate build.
A parent received `keydown` while the child received `keyup`. The page could
already report that its input had focus when the first character was missing.

Script now requests the activity check over the channel that carries the
focus change. The constellation replies directly to WebDriver, leaving Script
available for page handlers. WebDriver waits for this acknowledgement before
dispatching input. It uses the existing five-second readiness limit and leaves
session timeouts unchanged. A removed target or lost reply channel yields
`no such window`. An expired wait yields `timeout`.

| Alternating checks on local pages | First key | Previously focused | Redirected by a page handler |
| --- | ---: | ---: | ---: |
| Context tree | 93/96 | 24/24 | 23/24 |
| Context commands | 91/96 | 24/24 | 23/24 |
| Context commands, second comparison | 95/96 | 24/24 | 24/24 |
| Context commands with ordered focus | 96/96 | 24/24 | 24/24 |

The focused WPT result changed only for that iframe assertion and its file
after the ordering fix. Both frame origins passed. The remaining Classic
failure in both endpoints is occurrence 1 of
[`test_document_element_is_interactable`](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/classic/element_send_keys/interactability.py#L47).
After a successful Send Keys command on the plain root, the body remained
active. The [pinned metadata](https://github.com/servo/servo/blob/158dd1a9887feeb86dae5d533e8e57273a1ee848/tests/wpt/meta/webdriver/tests/classic/element_send_keys/interactability.py.ini)
already records that failure. The comparison keeps it as a failure.

## Reproduce the session checks

Set `control` and `candidate` to the corresponding release binaries and `wpt` to
the pinned checkout. Use a Python environment with the Servo test dependencies.

```sh
python3 -m unittest discover -s tests -p 'test_webdriver_bidi_contexts.py'
python3 -m unittest discover -s tests -p 'test_webdriver_frame_keys.py'
python3 servo/bench/webdriver-bidi.py "$control" --wpt "$wpt"
python3 servo/bench/webdriver-bidi.py "$candidate" --wpt "$wpt"
python3 servo/bench/webdriver-bidi-contexts.py "$control" --wpt "$wpt" --control
python3 servo/bench/webdriver-bidi-contexts.py "$candidate" --wpt "$wpt"
python3 servo/bench/webdriver-frame-keys.py "$candidate"
python3 servo/bench/webdriver-frame-keys.py "$candidate" --reverse
```

The [fixture](../bench/webdriver-bidi-contexts.py) checks seven unknown commands
on the control, two sockets in one Classic session, validation errors, overlapping
subscriptions, ordered navigation events, frame replacement and closure. The
independent second socket witnesses events after the first unsubscribes.
The [keyboard fixture](../bench/webdriver-frame-keys.py) changes focus on a
fresh page for each case. Run it on the intermediate and final binaries
in both orders. A missing or misdirected key makes the check fail.

## Limits and upstream work

The experiment supports the default user context. In headless mode a window
request can open a tab. Multiple native windows, page prompts, cache-bypassing
reloads, other event modules, external embedders and macOS still need separate
work. The shell and constellation have to handle the new command variants.
The 40 files cannot establish full BiDi or Classic compatibility.

[Servo #45266](https://github.com/servo/servo/pull/45266) has overlapping tab and
subscription commands. At [the draft revision reviewed here](https://github.com/xbwwj/servo/blob/6e1264a88a8aa42cbc73c9c02d3511e2e83a2c97/components/webdriver_server/README.md),
the create handler still returns an empty context ID, and the draft lists
navigation, reload and subscription triggers as unfinished. Recheck upstream
when rebasing and remove equivalent parts as they land.
