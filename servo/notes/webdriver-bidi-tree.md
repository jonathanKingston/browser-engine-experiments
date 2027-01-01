# Reading the browsing context tree in a WebDriver session

[Skim #945](https://github.com/jonathanKingston/skim-engine/pull/945) adds
[`browsingContext.getTree`](https://w3c.github.io/webdriver-bidi/#command-browsingContext-getTree)
to a pending build. The caller requests `webSocketUrl: true` when creating a Classic
session. The command reads a snapshot and leaves the selected tab alone. Both builds
use the [pending loopback prerequisite](../pending/wdloopback/note.md).

The shell supplies the open WebViews. The constellation reports their fully active
contexts. The WebDriver server selects a root, applies the depth limit and uses the
Classic window handle for a top-level context. A truncated node has `children: null`.
A leaf within the limit has `children: []`.

## Focused Linux comparison on 1 January 2027

Stage 3213 (`texsuboffset`) uses Servo `158dd1a9887feeb86dae5d533e8e57273a1ee848`
and WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. The patch in #945 is
unchanged. The [saved pair](../pending/wdbiditree/focused.json.gz) contains the
11 complete files, including every repeated assertion. Both release builds ran
with process-per-site, dummy media, RTC and one WPT worker.

| Pending stage | Servo tree | Native binary SHA-256 |
| --- | --- | --- |
| `wdloopback` | `908605578ac8fbbc1f67a94379d8ad0a1a834061` | `24e15c30cf10bfe23c876bc9a40863643fe8936a5e329372eb33aad7c0f1dd7b` |
| `wdbiditree` | `17341437b81409c820f0cc128dd471abf139a560` | `5a90fd115d17573545247a4aa165215ddf1096ff59a62c8110394b4c63ca05d7` |

| WPT assertions | Loopback | With getTree |
| --- | ---: | ---: |
| BiDi get_tree/invalid.py | 0/12 | 12/12 |
| BiDi get_tree/max_depth.py | 0/5 | 2/5 |
| BiDi session status | 1/1 | 1/1 |
| Classic Send Keys and timeouts | 91/92 | 91/92 |

One additional file passed in full. Three depth tests get past context discovery
and stop at the unsupported BiDi navigation command. Both builds fail the same
Classic document-element focus assertion after Send Keys succeeds. Both iframe
cases pass on each build. The comparison changes no full-suite score.

## Reproduce the session checks

Use the matching binaries, the pinned WPT checkout and a Python environment with
the usual Servo test dependencies. Run these commands from the repository root.

```sh
python3 servo/bench/webdriver-bidi.py "$control" --wpt "$wpt"
python3 servo/bench/webdriver-bidi.py "$candidate" --wpt "$wpt"
python3 servo/bench/webdriver-bidi-tree.py "$control" --wpt "$wpt" --control
python3 servo/bench/webdriver-bidi-tree.py "$candidate" --wpt "$wpt"
```

The [local fixture](../bench/webdriver-bidi-tree.py) creates two tabs with Classic,
checks sibling and nested frame order, selects subtrees, rejects invalid requests
and checks that frame IDs disappear after navigation. It also checks that BiDi
navigation and network subscriptions still report unknown command.

## Limits

Only the default user context and same-origin frame trees were exercised here.
The opener can change after disowning or closing a window. The client window ID
uses the painter. Multiple native windows, cross-origin transitions, external
embedders handling `WebDriverCommandMsg::GetBrowsingContexts` and macOS still
need separate validation. The entry stays pending. Review
[Servo #45266](https://github.com/servo/servo/pull/45266) when rebasing and
retire this patch when upstream supplies the command.
