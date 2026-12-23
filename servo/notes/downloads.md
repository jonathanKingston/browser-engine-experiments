# Downloads

Servo had no way to give a file to its embedder. A link with a `download` attribute navigated to the file. A navigation to a response with `Content-Disposition: attachment` stopped after the headers, so the page stayed and the file was lost without a message.

Three patches change this. `downloadoffer` adds the embedder API and connects attachments to it. `downloadsave` saves files in servoshell. `linkdownload` connects links with a `download` attribute.

## The API

`WebViewDelegate::request_download` gets a `DownloadRequest` with the URL after redirects, a suggested filename, the MIME type and the size, if the server gave them. The embedder answers now or later:

- `accept()` returns a `Download`. Read it with `next_chunk()` or as an `io::Read`, on a thread that can block. `received_bytes()` and `size()` give the progress. The end of the data means that the file is complete. A `DownloadError` means that it is not.
- `canceller()` returns a handle that cancels from another thread. Dropping the `Download` cancels too.
- `deny()` refuses the download.
- Dropping the request without an answer cancels it, logs an error and reports `ServoError::DownloadNotHandled` with the URL. This is what an embedder without support gets, so a lost file is never silent.

`ServoDelegate::request_download` gets the downloads of a `WebView` that closed before its response arrived.

The decision is made in `net`, after redirects, service workers and the response's own headers. From then on the fetch belongs to the embedder. Navigating away, `window.stop()` and closing the page do not end it. A page cannot tell whether a download was accepted, failed or was canceled.

A body from the network goes through a bounded channel. At most about 512 KiB plus eight chunks wait for the embedder, and then the connection pauses. Such a body is not put in the HTTP cache.

### Names

The name comes from the header, the attribute or the URL, in the order of the [specification](https://html.spec.whatwg.org/multipage/#as-a-download). The attribute counts only for same-origin, `blob:` and `data:` URLs, and for an attachment without a name of its own. Other cross-origin files are called `download`.

`net` then makes the name safe on every platform. It replaces path separators and the characters that Windows refuses, and removes control and invisible formatting characters, leading dots, and trailing dots and spaces. Windows device names get a leading underscore. `.lnk`, `.desktop` and similar files that a file manager acts on get the extension `.download`. Names are cut to 200 bytes and keep their extension. An empty result becomes `download`, with an extension for common types.

The specification also asks for a matching extension when the name has a different one than the type. That is left out, because many servers send a generic type.

### Sandboxed frames

A link or navigation from a frame without `allow-downloads` cannot download. The same applies to a target frame or a response with that sandbox. Such an attachment is dropped as before.

## servoshell

Files go to the user's folder for downloads, or to `--download-dir`. No page can choose the folder. There is no prompt, like in the default settings of other browsers.

Data is written to a new file with the extension `part`. When it is complete, servoshell reserves the final name and renames the file. If a name is taken, the next is `name (1).txt`. Both steps create files exclusively, so they never replace a file or follow a symbolic link. A download that fails or is canceled leaves nothing. Eight downloads run at once and others wait. Exiting cancels them and removes the incomplete files.

A bar in the window lists each download with its site, progress and a button to cancel or dismiss it.

## Limits

- The bodies of `blob:`, `data:` and `file:` URLs, cached responses and responses from a service worker are in memory before the download starts, as for any other fetch in Servo. Only bodies from the network stream.
- A download cannot be resumed. A killed or crashed servoshell leaves a `.part` file.
- A response without a `Content-Length` that ends early looks complete.
- A waiting download keeps its connection. Servo allows six per origin, so several paused downloads from one site can delay its other requests. Other browsers have the same limit for HTTP/1.1.
- A page can start any number of downloads without a click. Only the number that run at once is limited.
- `window.open()` and `target=_blank` leave an empty window behind when the response is an attachment.
- An attachment in `<object>` or `<embed>` is not offered. Neither is a response with a type that Servo cannot show but no attachment header. [servo/servo#40210](https://github.com/servo/servo/issues/40210) covers the second case.
- The request of a `download` link uses the mode `no-cors`, as specified. A cross-origin file with `Cross-Origin-Resource-Policy: same-origin` therefore fails.
- servoshell does not mark files as coming from the internet, which macOS and Windows use for warnings.
- WebDriver BiDi has download events and commands. Servo has no BiDi server.

Everything here ran on Linux. The code for Windows and macOS is untested. Android and OpenHarmony have no folder that servoshell can use, so it refuses the download and logs that. The bar was checked by hand in a window under Xvfb, where its Cancel button stopped a transfer and removed the incomplete file. No test covers the bar.

