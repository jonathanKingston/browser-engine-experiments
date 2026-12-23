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

## Measurements

The release builds of `querytransition` and `linkdownload` ran 2,228 WPT pages with the same settings: every page about downloads, attachments and their sandbox, and controls for fetch, XHR, beacons, service workers, links, frames, history and the Navigation API. The runs were on Linux x86_64 without WPT's HTTP/3 server, because the machine has no IPv6. Then every page that changed ran four more times on both builds.

32 assertions on 14 pages never pass without the patches and pass in all five runs with them. There is no crash.

| Pages | Assertions gained |
|---|---:|
| `download-referrerpolicy` and its two variants | 16 |
| `a-download-click` and its `-404` and `-redirect-to-javascript` variants, `area-download-click` | 4 |
| `iframe_sandbox_*_download_*` | 7 |
| `fetch/metadata/generated/element-a` and `element-area` | 4 |
| `navigation-api/ordering-and-transition/anchor-download` | 1 |

The saved comparison holds one run of each build and also shows changes on `beacon-basic`, `stale-image`, `stale-script`, `window-open-204`, `the-history-interface/001`, `fetch-request-body-cancel` and `send-redirect`. These vary between runs of the same build. The one lost assertion is on `stale-script`. In 15 more runs it failed five times without the patches and four times with them.

Pages about downloads that still fail:

- 18 `header-origin*` and `header-referrer*` pages test link pings.
- Four `fetch-event-download*` pages load a worker script that is missing from the pinned WPT revision.
- `resource-timing/iframe-with-download` and `back-204-205-download` fail as before. In the first, the frame still gets a timing entry. In the second, the page is unloaded before a response without content.
- The WebDriver BiDi pages did not run.

WPT cannot see a saved file. `servo/bench/downloads.py` runs servoshell headless with a local server and checks the names and bytes on disk:

```sh
python3 servo/bench/downloads.py .runs/servo/servo/target/release/linkdownload
```

Its 55 cases cover hostile, empty and long names, cross-origin links, sandboxed frames, existing files and symbolic links, a connection that breaks off, navigating away, stopping or closing the page during a download, exiting, and files of 1 GB. They pass by default, with `--multiprocess --temporary-storage`, and with permanent storage. Unit tests in `net`, `servo` and servoshell cover the API, canceling, the pauses and the names.

The comparison was made on `querytransition`, the end of the series at the time. The patches also apply after `svgimagesize`, but no WPT pages ran there.
