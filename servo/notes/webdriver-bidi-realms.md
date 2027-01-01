# Window realms, script results and console events

This pending experiment extends the [context and focus batch](webdriver-bidi-contexts.md).
It uses the existing Classic session that negotiated `webSocketUrl`.
No active stage or historical WebDriver result changes.

## Behavior

The [script commands](https://w3c.github.io/webdriver-bidi/#module-script) list
active window realms, evaluate expressions and call functions with arguments
passed by value. A realm belongs to a document. Fragment navigation preserves
the realm, while changing the document replaces it. Commands addressed to a
realm are checked against the current pipeline before script executes.

A pending promise uses a callback. Other commands can still use the same
socket while it settles. Destruction of the target ends the wait. The
experimental script wait has a 30-second limit, independent of Classic
session timeouts.

A BiDi observer enables console reporting in Script. Each connection can
subscribe to [console entries](https://w3c.github.io/webdriver-bidi/#module-log).
It keeps at most 100 undelivered entries. The fixture checks that a second
connection can subscribe late and receive its buffered message exactly once.

## Focused results on Linux

Both sides use active stage 3213 (`texsuboffset`) with the same four pending
prerequisites. The candidate adds `wdbidiwindowrealms`. Both release builds
used dummy media, RTC and process-per-site. Servo is pinned to
`158dd1a9887feeb86dae5d533e8e57273a1ee848` and WPT to
`c154e12b61df783fb65da501f1b414c4a35db3bb`.

| Last pending patch | Servo tree | Binary SHA-256 |
| --- | --- | --- |
| `wdfocusorder` | `ca7563de34cb78da5f2224efdfe42175a645eeb4` | `963e2ebd9535312ff7c471719370d7837c895d6b805d7c148a2f242edbceff22` |
| `wdbidiwindowrealms` | `8b4f05bb76d4417f65005a1d73cbb4f5ade26b8a` | `b1dd000ecd8ebeefc492a57dd147ddeb4abbd22968808092ddeb81f9a795a969` |

The [paired report](../pending/wdbidiwindowrealms/focused.json.gz) covers the
same 55 complete files and 567 assertion occurrences on each build. The
single-worker runner reused the earlier control for its original 40 files.
It ran the 15 additional files on that same binary and both groups on the
combined candidate.

| WPT scope | Files before | Files after | Assertions before | Assertions after |
| --- | ---: | ---: | ---: | ---: |
| Browsing context | 13/25 | 18/25 | 192/229 | 217/229 |
| Session | 3/7 | 5/7 | 79/102 | 94/102 |
| Script | 0/10 | 9/10 | 0/87 | 83/87 |
| Log | 0/5 | 1/5 | 0/57 | 42/57 |
| All selected BiDi | 16/47 | 33/47 | 271/475 | 436/475 |
| Classic Send Keys and timeouts | 7/8 | 7/8 | 91/92 | 91/92 |

The candidate passed 40 of the 60 previously failing BiDi assertions and
125 of the 144 additional assertions. No passing assertion was lost. The
Classic document-root active-element check remained a failure.

### Default realm selection

The first script build treated every supplied sandbox name as unsupported.
The [evaluation](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/bidi/script/evaluate/sandbox.py#L51)
and [function call](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webdriver/tests/bidi/script/call_function/sandbox.py#L51)
checks both require an empty name to reuse the default realm.
Both separately selected checks failed on the first build and passed after
the correction. In the 55 complete files, only occurrence 1 of
`test_realm[default realm]` changed between these script builds. It passed.
Named sandboxes remain unsupported. The two diagnostic checks stay outside
the table.

### Failures still present

| Missing behavior | Failing BiDi assertions |
| --- | ---: |
| Additional user contexts | 18 |
| Typed and structured console arguments, including nodes | 10 |
| Typed promise results for Date, Map, RegExp and Set | 4 |
| JavaScript error events | 4 |
| Named sandboxes | 3 |

The JavaScript error group includes two waits that expired without an
event. These failures are separate from the successful console cases.

### Additional event ordering checks

Two further WPT files stayed outside the 55-file comparison. Fragment
navigation passed 12 then 17 of 18 assertions. History updates passed 0
then 6 of 13. Neither file passed in full. Five URL update checks observed
an empty event list immediately after the script response.

On a local page, 12 calls each to `history.pushState` and
`history.replaceState` produced 24 matching history events. The client
received only 9 before the corresponding script reply. The other 15 arrived
after it. A caller inspecting its event list as soon as the script returns
can therefore miss an update. Document opening and history traversal still
need separate investigation.

## Reproduce the direct checks

Use the pinned WPT Python environment. Set `control` and `candidate` to
the binaries in the table and `wpt` to the pinned WPT checkout.

```sh
python3 -m unittest discover -s tests -p 'test_webdriver_bidi_realms.py'
python3 servo/bench/webdriver-bidi-realms.py "$control" --wpt "$wpt" --control
python3 servo/bench/webdriver-bidi-realms.py "$candidate" --wpt "$wpt"
python3 servo/bench/webdriver-bidi-contexts.py "$candidate" --wpt "$wpt"
python3 servo/bench/webdriver-bidi.py "$candidate" --wpt "$wpt"
```

The [fixture](../bench/webdriver-bidi-realms.py) exercises realm replacement,
a child frame, argument serialization, delayed and rejected promises, overlapping
subscriptions and two connections sharing the same session.

## Remaining work

This subset uses the Classic serialization path for data results. It does
not provide a complete remote-object model, object ownership, isolated
sandboxes, workers, user activation, preload scripts or JavaScript error
events. Console support is limited to the implemented methods and value types.
External embedders and macOS still require separate checks.

The [Servo draft](https://github.com/servo/servo/pull/45266) lists console
events as implemented. Its [command matrix](https://github.com/xbwwj/servo/blob/6e1264a88a8aa42cbc73c9c02d3511e2e83a2c97/components/webdriver_server/README.md)
still lists evaluation as boilerplate and lacks function calls and realm
enumeration. Recheck those implementations on every rebase and remove
overlapping code as the upstream changes land.
