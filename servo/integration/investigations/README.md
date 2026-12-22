# Linux download and object investigations

**Keep #83 and #84 on hold.** The focused WPT results and isolated reductions
below are independent of the [full Linux run](../full/README.md). Use the
[original focused ledger](../linux/regressions.tsv) for the scored outcomes.
Integration owns each open case here.

Three fresh browser sessions per probe on each of [three frozen executables](../linux/builds.json)
produced [45 sets of observations](observations.json.gz). The [hashes](evidence.json)
cover the normalized archive and the original JSON files. No diagnostic page
runs inside the pinned WPT tree.

## Download activation

The [referrer-policy WPT](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/links/downloading-resources/download-referrerpolicy-navigate-event.html)
ended in ERROR on 1/7 baseline, 1/7 intermediate and 5/7 integrated attempts.
The remaining attempts timed out. None returned a subtest result. The increase
on the final build remains open. It cannot be classified from one retry.

* [Link activation](download.html) with an empty 200 response or ordinary HTML
  replaced the source and lost its callback in all nine sessions, just like
  the ordinary link. Canceling the navigation made no request. Returning 204
  made one. Both controls preserved the source document throughout.
* [The resume control](resume.html) ran the [pinned WebDriver resume script](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/testharness_webdriver_resume.js#L5)
  against a sentinel on the source page. It succeeded before activation.
  Changing either the policy or the link relation in the navigate handler
  then serving an empty 200 response reproduced the exact exception
  `TypeError: window.__wptrunner_process_next_event is not a function`
  on the destination in **18/18 trials**. Cancellation and 204 kept the
  callback working in 18/18 controls. No Referer was observed on these
  requests. This reproduces the exception, leaving the WPT error versus
  timeout split unexplained.
* [Scripted activation](anchor.html) tested both anchor and area elements
  with an empty and a nonempty download attribute. Every conditional trial
  saw four navigate events with a null `downloadRequest`. The [separate WPT](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/navigation-api/navigate-event/navigate-anchor-download.html)
  asserts equality before canceling, so the mismatch bypasses cancellation.
  Our diagnostic observed one request in 9/9 sessions versus none for
  unconditional cancellation. The original page was still current at the
  650 ms check in both cases. This reduction did **not** reproduce a browser
  crash. Preserve the 4/4 CRASH outcomes per binary. The executor also maps
  [socket timeouts to CRASH](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorwebdriver.py#L1266-L1288).

In Servo tree `dc3432754b3ece127ba8870b8ee8e12261bc8e3b`,
`components/script/dom/html/links/htmlhyperlinkelementutils.rs` lines 645–657
leave download activation unfinished and call `follow_hyperlink` in
`relations.rs`. Both files have identical blobs on stage 564. This is a
pre-existing activation defect. A fix needs [HTML download processing](https://html.spec.whatwg.org/multipage/links.html#downloading-hyperlinks),
including snapshotting policy before dispatch, filename propagation,
cancellation and a download fetch that preserves the active document.
Suppressing the fetch or installing a callback on the destination would
invalidate the test.

## #83 document loader

Private input [fd988dd7](https://github.com/jonathanKingston/browser-engine-experiments/commit/fd988dd7b31ebbe44081ac905e7e7109aa82a9ae)
was adapted to retain the existing raster handler. The [local HTTP controls](timing.html)
separate two problems.

| Case | Integrated object, three sessions | Image control, nine sessions across all builds |
|---|---|---|
| Direct 404 | Entry at error, responseStart zero despite positive requestStart | Same |
| Redirect without timing permission | startTime earlier than fetchStart by 122–146 ms, rounded | Same ordering |
| Redirect with timing permission | redirectEnd later than fetchStart by 3.09–5.59 ms | Same ordering |
| HTML with no-store | Two GETs per load | Outside this control |
| Cacheable HTML | One GET per load | Outside this control |

The two earlier builds delivered zero object timing entries at error. The
integrated build reaches timestamp assertions on all three
`resource-timing/object-not-found-*` pages. The image comparison isolates
shared [Resource Timing](https://www.w3.org/TR/resource-timing/#sec-performanceresourcetiming)
behavior. In `components/net/http_loader.rs` lines 1273–1282 the redirect
resets fetch start, then selects the original redirect start. Lines 1376–1385
assign redirect end after recursive fetch. In
`components/shared/net/resource_fetch_timing.rs` lines 182–195 the failed
timing check clears redirect fields but leaves the prior start time.
The response-start setter exists without a call site in this tree. Both
network files are identical between baseline and candidate. Validate any
network fix against both initiators.

The duplicate HTML fetch is separate. In
`components/script/dom/html/embedded_content/htmlobjectelement.rs`, the
background request around line 252 obtains representation metadata. The
document path starts child navigation with the URL again around line 334.
A fix needs to transfer the response while retaining navigation, cancellation
and generation checks. Do not assume a cache hit will hide the extra fetch.

## #84 getters and child lifetime

Private input [54cee852](https://github.com/jonathanKingston/browser-engine-experiments/commit/54cee852e9ce4f4c39019320623be22ae7a270e7)
provides the getter. The [separate stage 566 comparison](https://github.com/jonathanKingston/browser-engine-experiments/tree/7bdb7ad0e3d5d36ba94bb829dff1221a8dbfc556/linux-replay)
also reaches the PNG and SVG assertions. Keep its results separate.

**Invalid PNG.** The earlier branch without the raster handler timed out.
With stages 502 and 530 retained, all four focused integrated attempts finished
and failed the `pagehide` assertion. In [the lifetime control](objects.html),
a malformed data URL, a hidden then shown element with an HTTP image, and
a continuously visible element with the same HTTP image all retained the
child synchronously. All nine cases had no child and visible fallback at
error. None fired `pagehide`. Direct child navigation fired it before load
in 3/3 trials. Removal fired it in 0/3.

`HTMLObjectElement::remove_document` calls `destroy_child_navigable`.
[Object processing](https://html.spec.whatwg.org/multipage/iframe-embed-object.html#the-object-element)
uses [child destruction](https://html.spec.whatwg.org/multipage/document-sequences.html#destroy-a-child-navigable).
HTML specifies the event during [unload](https://html.spec.whatwg.org/multipage/document-lifecycle.html#unload-a-document).
The pinned assertion expects the event on replacement. Only Chrome passes
among the four reference products. Keep this specification question open.
Do not synthesize the event in the getter or change the expectation.

**SVG resize.** The [test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/svg/coordinate-systems/outer-svg-resize-001o.html)
gets 100 instead of 200 initially. Its two subsequent values happen to
match the file's intrinsic dimensions. In every object trial on the integrated
build and all nine iframe trials the parent and child viewport resized from
200 × 100 to 160 × 80. Fixed attributes and explicit CSS kept the SVG root
at 100 × 50. Percentage and viewBox-only controls tracked the viewport. A
diagnostic percentage override on the fixed root immediately gave 160 × 80
and tracked a further change to 240 × 120.

[SVG viewport sizing](https://svgwg.org/svg2-draft/coords.html#ViewportSpace)
and the shared iframe result point to the root presentation hints. The
[isolated draft](embedded-svg.patch) limits the change to dimension hints
on the document root in a nested SVG browsing context. It leaves the DOM
attributes and author style priority intact. It applied cleanly in a private
index and passed the repository rustfmt check for both files. **No build
or WPT verification yet.** The [queue entry](queue.json) records both trees
and the [51 controls](controls.txt). Use one separate build after the frozen
run, then compare against the same integrated executable. Check intrinsic
sizing, inline and standalone SVG, author CSS, percentage dimensions, nested
frames and all lost assertions before considering adoption.

## Replay the reductions

Run the [driver](driver.py) on Linux from this directory, with the replay
checkout and pinned WPT checkout as absolute paths. Supply a new output
directory. Each invocation uses a temporary profile and loopback servers.

```sh
mkdir "$results"
for probe in download resume anchor timing objects
do
  for attempt in 1 2 3
  do
    for stage in clampbutton iframesvg zerometrics
    do
      python3 driver.py "$servo" "$stage" "$probe" \
        "$results/$stage-$probe$attempt.json" --wpt "$wpt"
    done
  done
done
```

In the live run, `probes/first-attempt` retains one additional intermediate
download WebDriver timeout before observations were returned.
`probes/initial-object` retains the integrated pilot before the getter guard
was added for earlier binaries. Neither is counted in the 45 completed
sessions. From the repository root, run
`python3 -m unittest discover -s tests -p test_servo_investigations.py`
to verify the archived results.

## Auto-sized SVG object after the first matched shard

The integrated build lost the
[CSS2 replaced-intrinsic-002 reftest](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/CSS2/normal-flow/replaced-intrinsic-002.xht)
against stage 564. The page covers the SVG with a 150 × 150 green block.
An oversized object can leave its red image visible outside that block.

A separate [layout probe](intrinsic.html) produced [nine additional sessions](intrinsic.json.gz).
Run the driver above with the probe name `intrinsic`. The reduction measures
the object box and child in an HTML block layout. The WPT is an inline XHTML
reftest, so the geometry by itself cannot establish an exact pixel match.

* Both earlier binaries displayed fallback in all three sessions each. Their
  object boxes were 150 × 22 and 180 × 22 in the two containers.
* In all three integrated sessions an unsized SVG produced a 300 × 150 object
  in **both** containers. A fixed 100 × 50 SVG produced a 300 × 150 outer box
  as well. An explicit 100% object width gave a 150 × 150 box. The iframe
  control remained 300 × 150 on all builds.

[#83's layout plumbing](../patches/14-objectchild.patch#L1886-L1905) forwards
both child identifiers to `as_iframe`. Servo's `components/layout/replaced.rs`
lines 258–263 supply empty natural sizes, so lines 771–795 use the
[default replaced size](https://www.w3.org/TR/CSS22/visudet.html#inline-replaced-width).
The earlier pass may have masked missing SVG support. Keep this URL loss
open. Review how embedded SVG supplies natural sizing independently of the
child-root presentation hint draft. The pending controls now include all
five replaced-intrinsic tests and three subgrid baseline neighbors.
