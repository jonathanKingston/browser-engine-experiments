# Web Locks

Notes for `weblocksthread`, `weblocksorigins`, `weblocks`, `weblocksworkers` and `weblocksnames`, which add `navigator.locks` behind `dom_web_locks_enabled`.

## Source

Upstream tracks the API in [servo/servo#44777](https://github.com/servo/servo/issues/44777). The unfinished draft [servo/servo#47981](https://github.com/servo/servo/pull/47981) by xbwwj set the layout: a lock thread beside the storage threads. [A commit by Goddv](https://github.com/Goddv/servo/commit/fe984769b839bdd16c1e2a7e1b4288c8418f0524) follows that layout and completes it. `weblocksthread` and `weblocks` adapt that commit. Drop these stages when either lands upstream, after checking the differences below.

| Difference | Reason |
|---|---|
| The constellation opens each connection and checks its origin. | A content process could otherwise name any origin. |
| A lock belongs to a connection and is released when the connection closes. | This also covers a crashed process, which sends no message. |
| A document whose locks or lock requests are open, or whose worker has any, is not kept for back/forward navigation. | A page that cannot run would block the others. |
| Names keep unpaired surrogates. | `DOMString` replaces them, so different names could collide. |

## Matched pair

The pair compares `opaqueorigins` and `weblocksnames` on 1,267 pages on Linux x86_64: all of `web-locks` and `scheduler`, the IDL harness pages, and controls that include `workers`, `dom/abort` and `html/webappapis`. It ran three times. The saved comparison is the second round.

In every round `web-locks` went from 6 to 80 passing pages of 91, gaining 34 window, 14 dedicated worker, 13 shared worker and 13 service worker pages. It gained 430 assertions, and `workers` gained two. The second and third rounds lost no page or assertion, and the only loss in the first is listed below.

Chrome and Firefox passed 77 `web-locks` pages that Servo did not. 73 of them now pass, and one more gain is outside that set. The four left are the `context=shared-worker` and `partitioned-web-locks` pages below.

Three results are not counted:

* `/html/webappapis/user-prompts/print-during-unload.html` failed in the first and third rounds, and in the third without these stages. Servo has no `window.print()`, so the page passes only when a navigation beats the error message. In 61 more runs of each build it passed 26 times without these stages and 20 with them.
* `/html/webappapis/dynamic-markup-insertion/document-write/iframe_005.html` passed in the first round with these stages and failed in every other run. In 24 more runs of each build it passed 18 times without these stages and 14 with them.
* `/workers/dedicated-worker-in-shared-worker-inflight.https.window.html` and `dedicated-worker-in-shared-worker-tree-teardown.https.window.html` now time out, in every repeat, instead of failing at once. They use locks to see when a worker ends. Servo drops the last message a shared worker posts before `self.close()`, with and without these stages, and the pages wait for it. The first gains two assertions.

## Still failing

| Page | Reason |
|---|---|
| `bfcache/contention.https.window.html`, three `context=shared-worker` variants | Chrome and Firefox evict a cached page when another page wants a lock its shared worker holds. Servo keeps the page. Never keeping such a page would lose `bfcache/sharedworker-multiple.tentative.https.html`. |
| `bfcache/held.tentative.https.html`, `bfcache/release-across-thread.tentative.https.html` | They expect a page that holds a lock to be kept and evicted only on contention. Firefox fails both. |
| `clientids.https.html` | Needs the service worker and the lock manager to report the same client ID. Each has its own. Chrome fails it too. |
| `partitioned-web-locks.tentative.https.html` | Servo's storage keys are not partitioned by top-level site. Chrome and Firefox pass it. |
| `storage-buckets.tentative.https.any.*`, four variants | Servo has no storage buckets. No browser passes them. |

## Checks outside WPT

| Check | Result |
|---|---|
| Kill the content process of a page or a shared worker that holds a lock | The waiting page in the other process gets the lock. |
| Panic, close or navigate a page whose nested worker holds a lock, in one process and several | The locks are released. |
| Take and query the same name on `127.0.0.1` and `localhost` | Neither sees the other. |
| Redirect 40 frames to another origin that asks for a lock at once, while the page floods the constellation with messages, in several processes | No frame was refused in 128 runs. Before the constellation handled the waiting script messages first, some were refused in 10 of 64 runs. |
| Empty, NUL, emoji, very long and unpaired surrogate names | Kept distinct and returned unchanged. |
| 10,000 names, then 10,000 requests for one name | About 0.5 and 1.2 seconds. Nothing was left over. |

## Limits

The constellation learns the final URL of a redirected navigation from the content process. Servo follows cross-site redirects in the same process, so a compromised process could misreport that URL and reach the locks of the origin it names.

An `about:blank` popup whose opener has gone away is refused a connection when no other document of its origin is left in the process.

## Landing beside other stages

These stages conflict with `tasksignal` and `posttask` in `abortsignal.rs`. Keep both additions and one copy of `AbortSignal::remove`. A Linux build with both sets gave the same page results on all 209 `web-locks` and `scheduler` pages as the separate builds.

When a stage adds or removes a receiver in the constellation's `Select`, check the lock receiver's index and the process offset after it. The compiler does not.
