# WebExtensions

**Not supported.** Servoshell cannot install an unpacked WebExtension or run its content scripts in an isolated world. This dashboard item tracks those two capabilities together. It has no score. The WPT extension pages exercise browser APIs and do not establish this capability. Speedometer measures a different workload.

## What Servo provides

I checked the [applied series through `quietprocessexit`](https://github.com/jonathanKingston/browser-engine-experiments/blob/a8ce7c77c00878e8b0ab4c4e0b9298cf8492b649/servo/pins.json) (stage 3054, Servo tree `53a65a71ab139a364ce246f0e994597c4c656fb9`), the [Servo pin](https://github.com/servo/servo/tree/158dd1a9887feeb86dae5d533e8e57273a1ee848) and [upstream](https://github.com/servo/servo/tree/fb54e9269549513ea3f3c17cded1c465a562503c). The following path is common to all three.

* [Servoshell](https://github.com/servo/servo/blob/158dd1a9887feeb86dae5d533e8e57273a1ee848/ports/servoshell/desktop/app.rs#L269-L282) reads files in sorted order with `--userscripts`. A [UserScript](https://github.com/servo/servo/blob/158dd1a9887feeb86dae5d533e8e57273a1ee848/components/shared/embedder/user_contents.rs#L93-L109) carries an ID, source and optional filename. The [content manager](https://github.com/servo/servo/blob/158dd1a9887feeb86dae5d533e8e57273a1ee848/components/servo/user_content_manager.rs#L12-L49) can share scripts between views. Changes take effect on a new load.
* Binding the [head element](https://github.com/servo/servo/blob/fb54e9269549513ea3f3c17cded1c465a562503c/components/script/dom/html/document_structure/htmlheadelement.rs#L59-L64) queues evaluation on the [page’s own Window](https://github.com/servo/servo/blob/fb54e9269549513ea3f3c17cded1c465a562503c/components/script/dom/userscripts.rs#L12-L34). Servo’s [embedding test](https://github.com/servo/servo/blob/fb54e9269549513ea3f3c17cded1c465a562503c/components/servo/tests/user_content_manager.rs#L45-L80) reads that global back. [WebView evaluation](https://github.com/servo/servo/blob/fb54e9269549513ea3f3c17cded1c465a562503c/components/servo/webview.rs#L797-L814) has no choice of world. [Load notifications](https://github.com/servo/servo/blob/fb54e9269549513ea3f3c17cded1c465a562503c/components/shared/embedder/lib.rs#L851-L864) cannot schedule a script before the first page script for each frame.

The developer prototype reads a local manifest and lists matching declarations. It neither installs an extension nor evaluates JavaScript. The embedder can own package validation, enablement and the list of allowed origins. Servo would need to bind each approved script to an extension identity, frame and committed document, give it a separate JavaScript global with access to the shared DOM, run it at the requested phase and discard it on navigation or disablement.

## Local fixture and evidence

The [unpacked fixture](../bench/webextensions/extension/manifest.json) requests no APIs. Its scripts only record DOM attributes on a loopback fixture. Serve [the page](../bench/webextensions/page.html) at the paths below in a fresh test profile. Run once without the extension and again with the same fixture loaded. Confirm loading before interpreting a missing marker.

| Check | Expected result and source | Evidence here |
|---|---|---|
| Manifest | Use [Chromium’s dictionary](https://github.com/chromium/chromium/blob/a21ce95c24ce3964416f09ae1862f53f319eb4d0/extensions/common/api/content_scripts.webidl#L11-L74), [Gecko’s schema](https://github.com/mozilla-firefox/firefox/blob/5915073492e4988f04ba48c9ee94d985e729e56a/toolkit/components/extensions/schemas/manifest.json#L785-L855) and [WECG’s WebIDL enums](https://github.com/w3c/webextensions/blob/85c53c649556e9e95ef0549a38944e4301aee87c/specification/index.bs#L326-L351) for field shapes and values. | The prototype accepts this manifest. Schema agreement alone says nothing about execution. |
| Match and exclude | At `http://127.0.0.1:43197`, `/fixture/match.html` qualifies. `/fixture/excluded.html`, `/elsewhere.html` and the matching child frame do not. See [WECG’s selection steps](https://github.com/w3c/webextensions/blob/85c53c649556e9e95ef0549a38944e4301aee87c/specification/index.bs#L399-L411). | The dry run agrees. The exact port is a local restriction. [Chromium checks the port](https://github.com/chromium/chromium/blob/a21ce95c24ce3964416f09ae1862f53f319eb4d0/extensions/common/url_pattern.cc#L894-L911). Check port support separately in other browsers. |
| Path case | The [WECG draft](https://github.com/w3c/webextensions/blob/85c53c649556e9e95ef0549a38944e4301aee87c/specification/index.bs#L250-L252) describes case-insensitive matching. [Chromium’s matcher](https://github.com/chromium/chromium/blob/a21ce95c24ce3964416f09ae1862f53f319eb4d0/extensions/common/url_pattern_set.cc#L224-L231) defaults to case-sensitive matching. | The prototype excludes `/Fixture/match.html`. Record a difference separately until measured. |
| Timing | Look for `data-events="SEI"` from start, end and default idle, `data-before-page="S"` and a body at end. Compare [Chromium’s timing definitions](https://github.com/chromium/chromium/blob/a21ce95c24ce3964416f09ae1862f53f319eb4d0/extensions/common/api/extension_types.json#L97-L113) with [Gecko’s test](https://github.com/mozilla-firefox/firefox/blob/5915073492e4988f04ba48c9ee94d985e729e56a/toolkit/components/extensions/test/xpcshell/test_ext_contentscript.js#L31-L51). | Unmeasured. Save ready states rather than require the same idle instant across browsers. |
| Isolation | The page and the content scripts should share the attributes. Each should see the other’s ordinary global marker as `undefined`. See [WECG’s isolated worlds](https://github.com/w3c/webextensions/blob/85c53c649556e9e95ef0549a38944e4301aee87c/specification/index.bs#L185-L209). | Unmeasured. This is a narrow observable check of two names. |
| Document lifetime | Follow the fragment link, then reload and navigate away and back. Expect no extra markers on a fragment change and a fresh sequence on each new document. [Chromium’s fragment test](https://github.com/chromium/chromium/blob/a21ce95c24ce3964416f09ae1862f53f319eb4d0/chrome/browser/extensions/content_script_apitest.cc#L273-L289) is a precedent. | Unmeasured. Treat restored documents separately. |

On Linux, Debian Chromium `156.0.8078.79` loaded the control page. Browser policy blocked loading the unpacked fixture. Firefox and branded Chrome were unavailable. No comparison result was assigned. Record a result only with the exact browser build, fixture revision, successful loading, URLs, frame and per-document observations. Keep blocked or unrun cases separate from failures.

## DOM-free navigation experiment

The [fixed package](../bench/webextensions/dom-free/manifest.json) is a separate test input. It has one MV3 declaration for the exact loopback URL and no permissions. The port belongs to the test harness. No portable match-pattern support is implied. The host read both files, rejected any byte mismatch and used the bundled copy of [start.js](../bench/webextensions/dom-free/start.js). The script checks for unexpected bindings, returns 42 and installs a callback whose first result must be 1.

The Linux test used the [historical gridaxes tree](../history/d7997db411/pins.json) `50f1f440d05e44692584a5977276ed642be1298d` plus a local testbinding patch, yielding tree `a20511301482bc24aa0733881d8491e7aaeafeaf`. The WebView test executable had SHA-256 `68c0c0f7ce019e2180fccd47951e454c5b6ee7262c1688b7b189d6ba1135d1f4`. That experimental runtime and binary are outside this change. The package alone cannot reproduce a browser run.

The host armed a single navigation after an explicit grant. Before HTML parsing, the test hook checked the committed URL, origin, document state, response opt-in and policy. It ran the script in a dedicated non-system JavaScript realm and joined its thread before parsing continued. The first page script saw no global marker, callback or prototype marker. The extension had no DOM access.

The first version checked document policy too early and incorrectly ran on a response with CSP. The corrected hook also checked the response headers. Two corrected runs each produced these results across 14 top-level loads.

| Cases | Loads | Observed |
|---|---:|---|
| Armed match, including a fresh start after the CSP control | 2 | Callback returned 1 each time. |
| No grant, wrong path, unarmed return, revoked grant, other port, disabled package | 6 | No callback. |
| Three setup pages followed by matching responses without opt-in, with report-only CSP or with enforced CSP | 6 | No callback. Enforced CSP also blocked the page script. |

The zero-callback cases test the host’s denial paths. This experiment supplies no evidence for shared DOM access, persistent worlds, general installation or background worker APIs. It leaves the readiness check unscored.
