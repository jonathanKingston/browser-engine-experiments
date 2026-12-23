# Origin-keyed agent clusters

A page can send `Origin-Agent-Cluster: ?1` to ask that its [agent cluster](https://html.spec.whatwg.org/multipage/origin.html#origin-keyed-agent-clusters) hold only its own origin, and not every origin of its site. Servo ignored the header and had no `window.originAgentCluster`.

## Measurements

One pair covers `messageerrorsource` and `originagentcluster`. Both builds ran 1,628 pages: the 77 origin-keyed pages, with `document.domain`, windows, frames, popups, sandboxing, history, messaging, WebAssembly, Content Security Policy and opener policy pages as controls. The runs left out `--enable-webtransport-h3` because the machine has no IPv6.

| Passing pages | Pages gained | Pages lost |
| --- | ---: | ---: |
| 1,049 to 1,120 | 71 | 0 |

All the gains are origin-keyed pages: 1 of the 77 passed before and 72 pass now. Firefox passes 70 and Chrome 34. Timeouts stayed at 89 and nothing crashed.

The 77 pages were also run with `--multiprocess` on both builds, with the same result: 1 before and 72 after.

`cross-origin-opener-policy/resource-popup.https.html` fails before and after, and lost four assertions. It is flaky: in three repeats of each build it failed 4 to 6 of its 12 assertions, and not the same ones each time.

### Pages that still fail

* `getter-special-cases/two-sandboxed-iframes.https.html` times out. It needs `parent[1]` to work through a cross-origin parent.
* `getter-special-cases/cross-origin-isolated.sub.https.html` expects isolated pages to be origin-keyed. Servo has no cross-origin isolation.
* `popups/noopener-opener-no-openee-yes-same.https.html` expects a `noopener` popup to get its own browsing context group. `noopenergroup` in #335 adds that. The choice is stored in the group, so the page should pass once both have landed.
* Both variants of `regression-1399759.https.sub.html` navigate another page's frame to `about:srcdoc`. Servo gives the new document the origin of the page that started the navigation, so that page can read it. Servo does this without these patches too. The document is empty: it does not have the frame's `srcdoc` markup.

## `messageerrorsource`

When `postMessage()` to a window fails, the specification gives `messageerror` the sender's `origin` and `source`. Servo left both empty, so a page could not answer. 38 of the origin-keyed pages wait for that answer. A broadcast channel's `messageerror` now has its `origin`. Ports and workers have neither in the specification.

## `originagentcluster`

* The constellation keeps the choice for each origin in the browsing context group. The first document of an origin decides, and later ones follow it whatever they send, including in other script threads and processes, after a navigation, and after the first document is gone.
* Only a secure context can ask. An `https` frame in an `http` page is not one. An opaque origin, such as that of a sandboxed frame, is always origin-keyed.
* The header must be one structured field boolean. `?1;a=b` counts. `1`, `"?1"`, `(?1)` and `?1, ?1` do not.
* In an origin-keyed page, setting `document.domain` still checks the value and throws for a bad one, and then has no effect.
* A `WebAssembly.Module` now stays within the origin of an origin-keyed page and its workers. Before, other pages of the site could receive it.

Servo picks a page's script thread by site before the response arrives, so an origin-keyed page still shares a thread and process with its site. The header limits what pages can reach through script. It does not isolate them from each other in memory. The specification allows this.

### Without the header

The specification keys a page by its site unless it asks for its origin, and Servo now follows that. Firefox does too. The pages that Chrome fails and Firefox passes are mostly those that expect `false` without the header, which fits a browser that keys by origin by default. We did not confirm the reason in Chrome's source. Keying by origin by default would turn off `document.domain` for every page that does not send `?0`.

### Checked by hand

Small pages on a local server covered pages of one site with and without the header, in one process and with `--multiprocess`. After every page set `document.domain`:

* two pages without the header can reach each other
* an origin-keyed page cannot reach, or be reached by, another origin of its site, whichever of them sent the header
* a module sent to another origin fails in both directions of keying, through a window, a port or a worker

With `--multiprocess`, a module sent from a worker through a port that was moved to it ends in `messageerror`, even within one origin. The build without these patches does the same.
