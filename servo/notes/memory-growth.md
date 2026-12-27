# Memory that grows while a page is open

The desktop browser built on the series used 9.4 GB with 12 tabs on a Mac. Its main process kept growing, and so did two processes of hidden pages, by about 160 MB a minute each. Two patches limit this. A third cause is still open.

## Limit the HTTP cache by its size: `httpcachebytes`

Servo keeps responses in memory. The limit was 5,000 URLs, whatever their size, so 5,000 large files could use many gigabytes. Servo's disk cache has a limit in bytes, but it is off by default. [Upstream](https://github.com/servo/servo/blob/main/components/net/http_cache.rs) also counts URLs, as of 26 December 2026.

`network_http_cache_size` is now in bytes, 128 MB by default. An entry counts its bodies, its headers and its key. Its size is measured again when a body is complete, because the entry is stored before the body arrives. An entry larger than an eighth of the cache isn't kept, so that one large file doesn't push out everything else. Responses that are still arriving stay, even over the limit.

| Browser | Memory cache | Largest entry |
|---|---|---|
| Servo with the patch | 128 MB | 16 MB |
| [Chromium](https://chromium.googlesource.com/chromium/src/+/main/net/disk_cache/memory/mem_backend_impl.cc) | 2% of the memory, up to 50 MB | an eighth of the cache |
| [Firefox](https://github.com/mozilla-firefox/firefox/blob/main/netwerk/cache2/CacheObserver.cpp) | grows with the memory, up to 32 MB | an eighth of the cache, and 5 MB at most |

Those browsers also have a disk cache. Servo has nothing behind this one, so it gets more room.

Embedders that set the preference to a number of URLs have to change it.

## Collect the garbage of hidden pages: `hiddenpagesgc`

SpiderMonkey decides when to collect garbage by the memory it knows about. That leaves out much of what DOM objects keep in Rust, such as the body of an `XMLHttpRequest`. A page with a small heap can hold on to gigabytes that way before a collection seems worthwhile.

While every page of a script thread is hidden, the thread now collects garbage by itself. It does so 10 seconds after the pages are hidden, and then at most once a minute while they do any work. If a collection takes long, the next one waits a hundred times as long, so this takes about 1% of one core at most. A page that does nothing isn't woken. As soon as one of the pages is visible, nothing is different from before.

`js_mem_gc_hidden_pages_interval_s` sets the minute. 0 turns this off.

## Results

Both builds are at the end of the series (`blankframecanvas`), on Linux, headless, with a process per site. Each page uses new data of 2.6 MB every second. The figures are the resident memory of one process in MB, at the start, in the middle and at the end of a run.

| Page | Process | Time | Before | With both patches |
|---|---|---:|---:|---:|
| Visible, downloads a file that can be cached | main | 10 min | 219, 927, 1,722 | 234, 321, 317 |
| Hidden, reads a text with `XMLHttpRequest` | page | 15 min | 110, 1,160, 2,210 | 127, 219, 218 |
| Hidden, calls `fetch()` and ignores the body | page | 15 min | 107, 216, 160 | 124, 144, 149 |

SpiderMonkey never collected the garbage of the `XMLHttpRequest` page in those 15 minutes. Both processes used as much processor time with the patches as without, to within a second. A hidden page that does nothing used no measurable time in 100 seconds, even with a collection allowed every 20 seconds.

The 4,228 WPT pages for the network, caches, workers, history, images and scripts passed 3,862 times before and 3,859 times with both patches. Eight pages differed, in either direction. We ran those five more times on each build, and none got lastingly worse. `fetch-request-body-cancel.https.html` timed out once with the patches and then passed all five times on both builds.

Speedometer 3 shows no difference beyond noise: a median of 5.60 before and 5.54 with both patches, over five runs each. Single runs with the patches ranged more widely, from 4.87 to 5.78. `Charts-chartjs` looked 11% slower in those runs, so we ran it alone 16 more times on each build, and both averaged 7.98. These were quick builds with little optimization, on Linux, so the scores can't be compared with others.

## What still grows

- **Images.** Servo keeps every image that a page has loaded until the page goes, decoded, in the page's process and in the main process. The second patch can't help, because the image cache still holds them. A fix has to know which images CSS and `img` elements still show.
- **Visible pages.** The same `XMLHttpRequest` page grows in the foreground too. Telling SpiderMonkey how much memory these objects keep would fix both, but changes when every page collects garbage, so it needs speed measurements.
- **Workers** have their own runtimes, which `hiddenpagesgc` doesn't touch.

We don't know which of these the two hidden pages on the Mac were. We never visited their sites with an automated browser.

## Repeat it

[`run.py`](../bench/hidden-memory/run.py) starts a server and a browser, opens a page, hides it behind a new tab and prints the memory of both processes:

```sh
python3 servo/bench/hidden-memory/run.py BINARY xhr-text 1 900 hidden
```

It takes the kind of page, a number for its ports, the seconds, and `hidden` or `visible`. Preferences can follow. `Q="&cc=max-age%3D3600"` lets the browser cache the responses.
