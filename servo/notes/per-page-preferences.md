# Different compatibility preferences per page

This is a spike. Nothing here is a stage or a pending entry. It asks whether the `compat_*` preferences in [differences from specifications](specification-differences.md) could have a different value on some pages. Today each one applies to the whole browser.

**Status on 25 December 2026.** The shared table has landed as `compattable`. The overrides have not, and nothing on main reads `site_compat_overrides`. The prototype patches and the test script are not on main. The links below point at the last commit of the closed [pull request 442](https://github.com/jonathanKingston/browser-engine-experiments/pull/442). They were written for stage 1290, so the overrides would have to be rewritten on the current table. The counts of switches below are from that stage too.

They can, at little cost. The recommendation:

* Set overrides **per top-level site**, and let one **page** use one set of values: the top-level document, all its frames and its dedicated workers.
* Replace the separate preferences by one table with a file per switch. New switches then stop conflicting, with or without overrides.

Two prototype patches were built and tested on stage 1290, `dropwdframepaint`. They also apply after stage 1299, `opfssync`, but were not built there. Apply them in this order:

1. [`shared-table.patch`](https://github.com/jonathanKingston/browser-engine-experiments/blob/94e061eb2ed186a768aa3f2fa08209823b0cfdfc/servo/notes/per-page-preferences/shared-table.patch) moves all 16 landed switches into the table. It is useful alone.
2. [`site-overrides.patch`](https://github.com/jonathanKingston/browser-engine-experiments/blob/94e061eb2ed186a768aa3f2fa08209823b0cfdfc/servo/notes/per-page-preferences/site-overrides.patch) adds the overrides. Two switches use them: `compat_window_bars_enabled` in script and `compat_prefetch_default_src_enabled` in the network code. The other 14 still ignore them.

## Where the switches are read

The 16 landed switches are read in 18 places. None is read in layout, in Stylo or in the generated bindings.

| Switch | Read in | Page known there from |
|---|---|---|
| `compat_forget_refused_credentials_enabled` | net, `http_network_or_cache_fetch` | The request |
| `compat_opaque_blob_enabled` | net, `is_blob_url_with_opaque_origin` | The request of both callers |
| `compat_prefetch_default_src_enabled` | net, `convert_request_to_csp_request` | The request. **Converted** |
| `compat_removed_frame_unload_enabled` | constellation, `handle_remove_iframe_msg` | The pipeline of the parent |
| `compat_service_worker_security_error_enabled` | script, `ServiceWorkerGlobalScope::reject_redirected_script` | The worker, not the page that registers it |
| `compat_window_bars_enabled` | script, `BarProp::Visible` and `WindowProxy::open` | The window and the source document. **Converted** |
| `compat_empty_copy_enabled` | script, `handle_clipboard_action` and `is_clipboard_command_enabled` | The document |
| `compat_text_fragment_hyphen_enabled` | script, `TextDirective::parse` | Needs a new argument |
| `compat_text_fragment_reveal_enabled`, `compat_text_fragment_same_document_enabled` | script, `Document` | The document |
| `compat_beacon_mixed_content_enabled` | script, `Navigator::SendBeacon` | The global |
| `compat_blank_document_pagehide_enabled` | script, `create_a_new_browsing_context_and_document` | The new window |
| `compat_drag_target_enabled` | script, `DragAndDrop::change_target` | The document of the target |
| `compat_javascript_url_target_policy_enabled` | script, `can_navigate_to_javascript_url` | The target global |
| `compat_media_stream_load_event_enabled` | script, `HTMLMediaElement` | The element |
| `compat_style_error_event_enabled` | script, `update_a_style_block` | The element |

The four pending switches are all read in script: `compat_drop_dragend_enabled`, `compat_drop_html_enabled`, `compat_link_header_prefetch_enabled` and `compat_link_header_modulepreload_enabled`. `LinkProcessingOptions` holds a request client, which carries the values.

Two differences use the preference of their whole feature instead, `layout_css_scroll_driven_animations_enabled` and `dom_media_recorder_enabled`. These should stay process-wide. The first is also a Stylo static preference, which the CSS parser reads, and both decide which interfaces exist.

## Which scope

| Scope | Problem |
|---|---|
| Document | A page and its frames could disagree. A setting for `a.example` would not reach the frames it embeds, and would change `a.example` inside other pages |
| Tab | Lost when the page opens in another tab, and wrong after navigating to another site. Shared and service workers do not belong to a tab |
| Site | Nothing says which value a cross-site frame uses, unless it is the site of the top-level page |

Hence the site of the top-level page. Shared workers and the CORS cache in Servo already use that as a key. An embedder that wants a temporary override for one tab can add it on top later, for documents and dedicated workers only.

| What | Follows |
|---|---|
| Top-level document | Its own site, after redirects. A sandboxed document uses the site of its URL |
| Frames, also cross-origin and nested, and after they navigate | The top-level page |
| Popup with an opener | The opener while it shows the initial `about:blank`, then its own site |
| Popup without an opener | The defaults, then its own site |
| Dedicated workers and worklets | The global that creates them |
| Shared workers | The page that creates them. Servo keeps separate ones for each top-level site, so pages that share one normally agree |
| Service workers | Their own site, from the scope. One worker can serve frames in pages of several sites |

A request uses the values of its client. The request for a document itself has no such client yet, so it uses those of its frame's page or, at top level, of the site in the first URL. After a cross-site redirect that is the old site.

A document keeps its values for as long as it exists, also in the session history. Changing the list affects the next load or reload. A frame added later still agrees with its page. A switch without an override follows the process-wide preference at once, as today.

With `--multiprocess` nothing new has to be shared. The list is a string preference, so each content process already gets it. Script looks the values up and sends them to the constellation with the final URL of the document. The constellation passes them to frames in other processes. The network code runs in the main process and reads them from the request.

## Storing the switches

Each switch is now a file such as `components/config/compat/compat_window_bars_enabled.md`, which holds the description. A build script turns the file names into an enum. All switches are on by default. The values are bits of one integer, so there can be 64 before it needs to grow.

What stays the same: `--pref NAME=false`, preference files, WebDriver, `navigator.servo` and the default values. The checkbox on `servo:preferences` finds the switches by their prefix and needs no list.

What changes:

* Rust code reads `compat!(NAME)` instead of `pref!(NAME)`. An embedder that sets a field of `Preferences` has to use `set_value()` or `preferences.compat.set()`.
* A new switch adds one file. On branches that each add one of two pending switch names, Git reported conflicts in `prefs.rs` and `preferences.html` before, and none with the table.
* The pending entries that add a switch would need a small rewrite.

Overrides are in one new preference:

```sh
--pref 'site_compat_overrides=a.example compat_window_bars_enabled=false; 127.0.0.1 compat_empty_copy_enabled=false'
```

Sites are registrable domains or IP addresses, without a scheme. Unknown names are ignored without a warning. So are overrides of the 14 switches that are not converted yet.

## Cost of a lookup

Optimized build, Linux x86_64 with 4 cores, best of five runs of 5 million reads:

| Lookup | 1 thread | 4 threads at once |
|---|---:|---:|
| `pref!()`, which takes a read lock | 12.9 ns | 307 ns |
| `compat!()`, process-wide | 1.1 ns | 1.1 ns |
| Values of the page | 1.1 ns | 1.1 ns |

The tight loop exaggerates the contention, and no switch is on a hot path. The point is that a lookup per page does not cost more than today. Finding a site in a list of 100 took 4 µs. That happens for each request for a top-level document and once when the document is made. Each global, request client and pipeline grows by 16 bytes.

## Tests

[`pages.py`](https://github.com/jonathanKingston/browser-engine-experiments/blob/94e061eb2ed186a768aa3f2fa08209823b0cfdfc/servo/notes/per-page-preferences/pages.py) drives one browser over WebDriver, with three local sites. For each page it reads `BarProp.visible` in a removed frame and checks whether a prefetch reaches the server. All 24 checks pass, also with `--multiprocess`:

* Two pages of different sites open at once, read in turn, twice
* Cross-origin frames two levels deep, in both directions, and a frame that navigates to a third site
* Navigation between sites, back, and redirects in both directions
* A sandboxed page (prefetch only), a blank popup, and the popup after it navigates
* Changes to the list and to the process-wide preferences while pages are open

Without the patches, the checks that expect an override fail.

For workers, a build with [`trace.patch`](https://github.com/jonathanKingston/browser-engine-experiments/blob/94e061eb2ed186a768aa3f2fa08209823b0cfdfc/servo/notes/per-page-preferences/trace.patch) logs the value that the network code sees. Dedicated, nested, shared and service workers all follow the table above, in both process modes. No worker runs a converted switch, so this shows the values and not a change in behavior.

`--pref` and the checkbox gave the same results on builds with and without the patches.

On 692 WPT pages, mostly about Content Security Policy, windows and workers, the baseline passes 479 pages and 9,193 subtests. The only difference is one subtest that the patched build passes, in `navigation-unload-same-origin-fragment.html`. That page changes between runs: in five more it passed three times before and once after. No override was set in these runs.

The unit tests of the config crate and the 19 service worker tests of the network crate pass. So does the `crown` rooting lint.

```sh
python3 servo/notes/per-page-preferences/pages.py BINARY single
python3 servo/notes/per-page-preferences/pages.py BINARY multi
WORKERS=1 LOG=trace.log python3 servo/notes/per-page-preferences/pages.py TRACE_BINARY single \
  --pref dom_serviceworker_enabled=true --pref dom_indexeddb_enabled=true
```

## Existing problem with `--multiprocess`

A change on `servo:preferences` stays in the content process of that page. After ticking the checkbox, a page of another site still used the old values, with and without the patches. The code sends preference changes from the main process to content processes, but not the other way. It also skips the processes of shared and service workers. This affects every preference on that page, not only these switches, and overrides changed there would have the same problem. It was not tested on the unpatched pin.

## Effort for all switches

| Step | Size |
|---|---|
| Shared table | Done: 38 files, 284 lines added and 129 removed. 16 of the files are the descriptions |
| Overrides and two switches | Done: 25 files, 224 lines added and 10 removed |
| Other script switches: 11, read in 12 places | One line each, and a new argument for the hyphen switch. The service worker one needs a decision: it runs in the worker, but the page sees the error |
| Other network switches: 2 | One line each, plus an argument for `opaque_blob` |
| Constellation: 1 | One line, using the pipeline of the parent |
| Pending switches: 4 | A file each, and one line per read |
| Tests | Most of the work. Each switch needs a page that shows the difference in one tab and not in the other |

That could be three stages: the table, the overrides, then the remaining switches. The table is worth landing first even if the overrides are not wanted. It touches every read, so it is easiest right after a batch of switches has landed.

A switch that decides whether an interface or attribute exists would need more. The values are set just after a window is made, and the bindings only look up process-wide names. No `compat_*` switch does that today.

## Not tested

* The other 14 switches with an override
* Popups without an opener, worklets, and `data:`, `blob:` and `file:` pages at top level
* Real domains: the sites were `localhost` and two IP addresses, so registrable domains were not exercised
* Two pages that share a shared worker across a change of the list. The worker keeps its first values
* A service worker that is running while the list changes
* An embedder API or a page for editing overrides. Neither exists
* macOS, Windows and Android, private windows, and the full WPT run
