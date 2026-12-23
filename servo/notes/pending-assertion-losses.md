# Assertions lost by recent patches

[The pending patches together](pending-together.md) left three groups of lost assertions without a cause. Each group has one patch that exposed it. Three builds of the series through `rtcdatachannels` found them: one without `cellrebuild`, one without `locationvalueof`, and one with `opaqueorigins`. None of the three old passes showed working behaviour, and all three bugs are also in the unpatched pin.

| Page | Exposed by | Fix |
| --- | --- | --- |
| `nested-query-containers.html`, eight assertions | `cellrebuild` | `cellbaseline` |
| `cross-origin-objects.html`, two assertions | `locationvalueof` | `enumerablekeys` |
| COEP `require-corp.https.html`, one assertion | `opaqueorigins` | `navigationcorp` |

## Table cells

The inner container is a table cell whose contents have size containment. Its baseline is below its own bottom edge. A table row took the largest ascent and the largest descent of its cells, both starting from zero, so the row grew to reach the baseline. The cell became 5px high instead of 2px.

The old pass was an accident. A container query rebuilt the cell in place as an ordinary block, which has no row to align in. `cellrebuild` made it a cell again.

On the unpatched pin, a cell with a baseline-aligned box of `height: 0` is 15.55px high. Chromium gives 0. `cellbaseline` uses the largest actual values, which can be negative. Small pages match Chromium for overflow, padding, `rowspan`, vertical writing modes, collapsed borders and changes from script. These still differ, as they do on the pin:

* two cells whose baselines are both above them
* a row in which every cell is empty

## Cross-origin objects

`locationvalueof` gives `location` a `valueOf` that is not enumerable, as the specification asks. `for…in` listed it anyway, and the test then called it on a cross-origin object. The proxy handler that `Location` and `HTMLCollection` share asked SpiderMonkey for hidden properties and symbols. That trap must only return enumerable names.

On the unpatched pin, `Object.defineProperty(location, "hid", {value: 1})` makes `hid` appear in `for…in` and `Object.keys()`. It does not in Chromium. `Object.assign` still copies enumerable symbols, because it uses a different trap.

`NodeList` lists hidden properties too. It has its own trap and is not fixed here.

## Redirected frames

The test loads a frame through a cross-site redirect that has no `Cross-Origin-Resource-Policy` header. The frame reports over a `BroadcastChannel`, and the test passes if nothing arrives.

The old pass was false. With `postMessage` instead, the message arrives on the unpatched pin, both with and without an embedder policy on the parent. So the frame always loaded, and only its report was lost. The constellation compared the sender’s origin with the URL from before the redirect and dropped the message. `opaqueorigins` fixed that comparison.

The check itself was missing. HTML checks every response of a frame navigation, including redirects, against the origin and embedder policy of the document that contains the frame. The initiator can be another document, so `navigationcorp` attaches the container’s settings where each frame navigation reaches its container. Net then checks each response before script sees it or its redirect target. A blocked response becomes a network error.

It needs `embedderpolicy` and `cachecorp`, so it follows `compatworkers`, the end of that pending chain. Local pages cover:

* direct responses and chains of redirects
* a link with a target, `location` set from outside, and going back to a blocked entry
* a frame that loads again after a blocked one
* `data:` and `blob:` frames and pop-ups, which must still load

It does not:

* compare the embedder policy of the frame with that of its parent. The three failures left in `require-corp.https.html` need this.
* check the redirects of an `<object>`. Its first request picks the kind of content and follows redirects itself. The final document is checked.
* send reports

## Results

Each build ran twice, in alternating order, with four test processes. These changes repeated in both runs. The rooting lint passes for `navigationcorp`, which is the only one of the three that changes `components/script`.

| Patch | Pages | Assertions gained | Assertions lost |
| --- | ---: | ---: | ---: |
| `cellbaseline` | 1,678 | 16 | 0 |
| `enumerablekeys` | 673 | 2 | 0 |
| `navigationcorp` | 595 | 8 | 5 |

`cellbaseline` also gains the whole `nested-query-containers.html` page. Eight of the 16 use `display: table` and failed before `cellrebuild` too.

The five assertions that `navigationcorp` loses are each a whole page, in `anonymous-iframe/embedding.tentative.https.window.html`. They expect `<iframe credentialless>` to be exempt from the check. Servo ignores that attribute and loaded the frame with credentials, so those passes were false. Chrome passes all five, Safari two and Firefox none. They can return when Servo supports the attribute.

`navigationcorp` also ran over 1,624 pages, twice per build with ten processes. That added service workers, navigation, resource timing and `Cross-Origin-Opener-Policy`. Other pages changed there, so all 39 ran four more times per build, and three of them ten more times. Only the same 13 assertions changed every time. One of the runs lost a browser process at startup and skipped 156 pages. A complete run replaced it.

`cellbaseline`, `enumerablekeys` and the 1,624-page run used the series through `rtcdatachannels`, stage 1031. The 595-page comparison of `navigationcorp` was run again after `svgimagesize`, stage 1210, on top of the pending chain through `compatworkers`. The same 13 assertions changed. All three patches were also built together there, and the pages they change gave the same results.
