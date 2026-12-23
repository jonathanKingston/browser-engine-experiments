# Link headers, WebAssembly modules and transferred canvases

Three gaps from [the timeout triage](timeout-triage.md) made pages wait for something that never came. All three were reproduced with small pages on stage `atomics`.

**The WPT comparison is not done yet.** The results below come from small pages only.

## `emptylinkheader`

A header such as `Link: <>; rel=preload; as=style` stopped the page's script thread on an assertion. The shared request step now returns early when there is no URL. The assertion is in Servo without our patches.

## `linkheaderprefetch` and `linkheadermodulepreload`

`Link` headers handled only `preload`. They now share the steps of the `<link>` element for `prefetch` and `modulepreload`. The HTML specification gives the header no steps for these two, so each has a preference. See [the list of differences](specification-differences.md).

A module preload obeys the page's Content Security Policy.

**Land `linkheaderprefetch` after `prefetchpolicy` in #350.** Servo's policy library never blocks a prefetch. Servo ignores prefetch headers today, so with this entry alone they would get past the page's policy, as `<link rel=prefetch>` already does. It is the last entry here so that the others don't have to wait for it.

A build with `failedfetchtiming` and `prefetchpolicy` obeys the policy. `default-src 'none'` blocks a prefetch header in the same response, whichever header comes first. `img-src 'self'` allows it, a redirect to a blocked host stops at the redirect, and a report-only policy blocks nothing. Blocked prefetches send a violation report and fire the event.

## `wasmmoduleclone`

A `WebAssembly.Module` can be cloned within its agent cluster: in the same window, to a same-origin frame, through a message port or broadcast channel, and to and from a dedicated worker, including one with a `data:` URL. Cross-site and sandboxed frames get `messageerror`. IndexedDB, `history.pushState()` and `history.replaceState()` throw a `DataCloneError`.

* The agent cluster is the event loop and the site. Servo has no `originAgentCluster`, so pages that ask for clusters keyed by origin still fail those assertions.
* Worklets have no event loop id here, so they cannot receive a module.
* `mozjs` cannot return a module to Rust, so a small C++ file repeats a few SpiderMonkey declarations. Check it when `mozjs` is updated.

Setting `onmessage` on a port delivers waiting messages at once. If the page sets `onmessageerror` on the next line, it can miss an error. Servo already did this, and it is not fixed here.

## `workerframetick`

A worker's `requestAnimationFrame()` callback never ran if the page already had an animation loop that drew nothing. The painter starts a frame when a page becomes active, and this page already was. The worker now asks for a frame when it joins. Frames drawn on a moved canvas wait for the same callback, so they could be lost too. The fault is in Servo without these patches.

## `placeholderframe` and `offscreentransfer`

The canvas element now keeps its own bitmap, which is replaced when the page or worker updates its rendering. This lets the other canvas live on another thread. Upstream tracks the transfer in [servo/servo#37882](https://github.com/servo/servo/issues/37882).

Small pages checked resizing, a size of zero, a size too large to draw, removing and dropping the element, closing and terminating the worker while it draws, a nested worker, a canvas sent to a worker and back, and `bitmaprenderer`. If the worker draws faster than the page, only its newest frame is kept.

## `htmllang` and `canvaslang`

Two of the canvas pages also need `lang` on the 2D context. Text now uses the language and direction of the canvas element, or the values an `OffscreenCanvas` had when it was made. Finding the language in script skipped HTML elements, which also broke the XPath `lang()` function.
