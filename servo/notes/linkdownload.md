# Links with a `download` attribute

[`linkdownload.patch`](linkdownload.patch) is held back. It makes Servo treat a click on an `a` or `area` with `download` as a download, not a navigation. Servo has no embedder API to save the file, so the response is read and dropped. Without the patch the link opens the file, which is more useful until saving works.

It is not a pending entry, so it cannot land by accident. It applies on top of `linkping`, whose `auditing` module it uses.

## What it does

* It returns early if the element cannot navigate, or if the document's sandbox blocks downloads.
* It sends the pings, then fires the `navigate` event with the suggested filename. A page can cancel the download there.
* It sends the request with the `download` initiator, and records it in resource timing.
* It removes the older code in `follow_hyperlink` that put the filename in the `navigate` event of an ordinary navigation.

## Before it can land

* Hand the response to the embedder in `DownloadFetchListener`, with the suggested filename. The attribute's filename only counts for some origins and headers.
* Handle responses that turn into downloads because of `Content-Disposition`. The patch only covers the attribute.
* Measure it again.

## Results

On top of the `html/semantics` batch that ends at `javascriptbaseurl`, the patch gains 10 of 257 link and download pages and loses none. Two more gained with an earlier version of the batch, `element-a` and `element-area`. Leaving the patch out gives up these 12 pages:

* `/fetch/metadata/generated/element-a.https.sub.html`
* `/fetch/metadata/generated/element-area.https.sub.html`
* `/html/semantics/embedded-content/the-area-element/area-download-click.html`
* `/html/semantics/embedded-content/the-iframe-element/iframe_sandbox_anchor_download_allow_downloads.tentative.html`
* `/html/semantics/embedded-content/the-iframe-element/iframe_sandbox_anchor_download_block_downloads.tentative.html`
* `/html/semantics/links/downloading-resources/download-referrerpolicy-navigate-event.html`
* `/html/semantics/links/downloading-resources/download-referrerpolicy-overrides-document-policy.html`
* `/html/semantics/links/downloading-resources/download-referrerpolicy.html`
* `/html/semantics/text-level-semantics/the-a-element/a-download-click-404.html`
* `/html/semantics/text-level-semantics/the-a-element/a-download-click-redirect-to-javascript.html`
* `/html/semantics/text-level-semantics/the-a-element/a-download-click.html`
* `/navigation-api/ordering-and-transition/anchor-download.html`

Both builds ran on Ubuntu 24.04 x86_64 with the dummy media backend.
