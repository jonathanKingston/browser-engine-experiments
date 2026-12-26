# Why Servo's JavaScript is slower than Firefox's and Chrome's

Servo and Firefox 153.8 use the same SpiderMonkey, so Firefox shows what that engine can do. Of Servo's gap to Chrome in JetStream 3, about 40% is in how Servo builds and uses SpiderMonkey. The rest is SpiderMonkey itself.

Five causes on Servo's side were found. With all of them fixed, Servo scores 111 where Firefox scores 126. The library this project publishes avoids the first, and four entries fix the rest: `nestedcheckpoint`, `backgroundsweep`, `clientresults` and `microtaskbatches`.

## JetStream 3

### With everything fixed

Round seven of the series, with this project's SpiderMonkey library, a process per site and the four entries. The rounds ran in turn on one machine.

| Browser | Round 1 | Round 2 | Round 3 | Mean |
|---|---:|---:|---:|---:|
| Without `clientresults` | 104.1 | failed | 101.5 | 102.8 |
| With all four | 115.2 | 111.8 | 106.0 | 111.0 |
| Firefox 153.8 | 127.6 | 125.3 | 124.3 | 125.7 |

The failed run stopped with `too much recursion`. That is [a race in SpiderMonkey](#a-race-that-looks-like-too-much-recursion), and has nothing to do with the entries.

### The first three causes

Higher is better. The rounds of one table ran in turn on one machine, whose own speed moves by 10 to 20%. Compare only within a table.

| Browser | Round 1 | Round 2 |
|---|---:|---:|
| Servo, one process | 74.6 | 65.0 |
| Servo, a process per site | 75.2 | 67.1 |
| Firefox 153.8 | 96.3 | 88.5 |
| Chrome 159 | 145.7 | 143.8 |

| Browser | Round 1 | Round 2 | Mean |
|---|---:|---:|---:|
| Servo, one process | 82.3 | 70.8 | 76.3 |
| With the three fixes | 92.1 | 79.0 | 85.3 |
| With the three fixes and a profile-guided SpiderMonkey | 85.8 | 86.8 | 86.3 |
| Firefox 153.8 | 98.5 | 90.5 | 94.4 |

The means are geometric. Tests that only compute run as fast in Servo as in Firefox. Single tests aren't steady: `earley-boyer` scored between 118 and 284 in three runs with the fixes, so two rounds can't show whether one test lost or gained a little.

After the fixes, the tests furthest behind Firefox are `doxbee-promise`, `doxbee-async`, `source-map-wtb`, `babylon-wtb` and `splay`. On the promise tests Firefox is itself 4 to 11 times slower than Chrome.

## The causes

### 1. The library for Linux is compiled with GCC

The `mozjs_sys` crate downloads a library that GCC 11.4 compiled. In `mozglue/misc/SIMD_avx2.cpp`, GCC turns the last call of `memchr8AVX2` and its siblings into a jump, and leaves out the `vzeroupper` instruction. The upper halves of the processor's AVX registers then stay in use. On this Intel processor, code that mixes old and new vector instructions runs slowly in that state, and SpiderMonkey's compiled code does. All 40 samples of a running page had the registers in that state.

The nine tests furthest behind Firefox score 34.8 as shipped, and 50.0 with that one file from Clang. `gbemu` goes from 44 to 134, and Firefox has 99.

Clang's code is right. [The library this project publishes](spidermonkey.md) is compiled with Clang, so a build with the patched SpiderMonkey should not have the fault. With it, `gbemu` scores 148 and `pdfjs` 167. A build that compiled the same SpiderMonkey with GCC scored 47 and 69. So `replay_servo.py` picks Clang on Linux when it compiles SpiderMonkey, unless `CC` or `CXX` is set. macOS builds use Clang too.

### 2. Every promise job asks for a new checkpoint

After each job, `run_a_script` calls `perform_a_microtask_checkpoint`. That roots the global of every document, and then finds that a checkpoint is running already. `nestedcheckpoint` looks first.

The gain depends on how many documents are open. These are medians of nanoseconds for one `then()` in a long chain:

| Other documents | Before | After |
|---:|---:|---:|
| 0 | 584 | 598 |
| 5 | 593 | 458 |
| 20 | 891 | 547 |

Each row is from five or six rounds, and the rows ran at different times, so compare only across. `await` takes the same time in both. JetStream shows little of it: `doxbee-promise` went from 36.5 to 40.7 in one set of four rounds and from 28.5 to 28.6 in another, and `doxbee-async` didn't gain.

The trial build also kept the root of the global from one job to the next. That gained nothing that could be measured, so it isn't in the patch.

### 3. Garbage is swept on the page's thread

SpiderMonkey only sweeps on a helper thread if a collection is incremental. Servo has `js_mem_gc_incremental_enabled` off, because it has [no pre-barriers yet](https://github.com/servo/servo/issues/7621). If script runs between the slices of a collection, the collection can miss a live object and corrupt memory.

`backgroundsweep` turns incremental collections on, and gives a slice 49 days to finish. So marking and sweeping happen in one slice, as before, and only the last step runs beside script: a helper thread frees what is already known to be dead. With the final patch, in four rounds beside a build without it, `splay` went from 88 to 146 and `pdfjs` from 44 to 60. The preference `js_mem_gc_off_thread_sweeping_enabled` turns it off.

Why it needs no pre-barriers:

* Between slices, script can run while a helper thread clears old mark bits, before marking starts, and while it frees dead objects, after all marking is done. In `GCRuntime::incrementalSlice`, only the time limit can end a slice in between.
* If the heap grows too fast, SpiderMonkey finishes the collection without a limit, as it did before.
* Every finalizer in Servo's own code still runs on the page's thread. All its classes have `JSCLASS_FOREGROUND_FINALIZE`, and its proxies return false from `finalizeInBackground`. The one callback that can run on the helper thread frees the memory of a WebGPU buffer. It only drops an `Arc`, and was written for that.
* Compacting, which moves objects, is off.

It was checked in a build with AddressSanitizer and the debug assertions of Servo and SpiderMonkey, with thresholds of 1 MB so that it collects far more often:

* [A page](../bench/collections.html) made elements, frames, workers and buffers for 40 and 70 seconds, dropped most of them, and checked that the rest hadn't changed. There was no error and no damaged object. SpiderMonkey's log has more than 300 incremental collections, and none of them stopped between the start of marking and the end of sweeping.
* 1,199 WPT pages had no memory error. One failed an assertion in `selector_dependencies`, which reads the page for layout without saying so to the assertion. That is not related to collections, and an ordinary build has no such assertion.

### 4. Closed documents are never freed

The service worker manager keeps a callback for each client. That callback held a root for the document's `ServiceWorkerContainer`, and so for the whole window and everything its scripts had made. In upstream Servo that only happens to a page that uses the service worker API. In this series every document of a secure origin has a client from the start, since `clientids`, so no closed one was freed while its process ran.

JetStream loads each test in a new frame. The heap grew from 84 to 800 MB over a run, and each collection had to mark all of it, which took up to 320 ms where Firefox needs about 35. `clientresults` drops the root when the document goes away. In a set of tests that ends with `splay`, the heap then stays at 335 MB, where it was 615 MB. The whole benchmark gains 8%.

### 5. Every promise job enters the realm again

For each job Servo entered the realm of the page and pushed the settings objects, which takes longer than many jobs do. Firefox runs the jobs that follow right away, as long as they need the same global objects. `microtaskbatches` does the same. A job that fails, one from user input, or one for another global still goes the long way. In four rounds `doxbee-async` went from 74.9 to 85.1 and `doxbee-promise` from 47.7 to 56.1. A plain chain of `then()` takes the same time as before.

## Finished workers

A page kept the handle of every worker thread it had started until it went away. The system keeps the stack of an ended thread until something takes the handle back. So each finished worker left two memory mappings and part of its stack behind. After about 32,000 workers the process reached the limit of 65,530 mappings, and scripts failed with `out of memory`. With `finishedworkers`, a page that had started more than 24,000 workers has about 330 mappings. JetStream's `bomb-workers` starts 2,080, so its score hardly depends on this.

## A race that looks like too much recursion

Now and then a JetStream run stops with `InternalError: too much recursion` in `bomb-workers` or `validatorjs`. A page that starts the workers of `bomb-workers` again and again fails once in about 200,000 workers. A debugger showed that nothing recurses: the regular expression engine gave up at a stack depth of 24 kB.

The function `JSContext::resetJitStackLimit` writes the limit to one field, reads it back, and writes it to a second field. A helper thread that asks for an interrupt sets the first field to the highest number, to stop compiled code. If it does so in between, the second field gets that number too. Every regular expression then thinks that the stack is full, until the next interrupt. Firefox's newest code has a fix for exactly this, with a comment that names the race. SpiderMonkey 153.8, which Servo uses, doesn't have it. `stacklimitrace` makes the same change. With it, 690,000 workers ran without a failure, where about three were to be expected. It changes SpiderMonkey, so the library has to be built again.

## Servo's settings next to Firefox's

SpiderMonkey has many settings, and Servo's were compared with those of Firefox's content processes. Batches of jobs were one difference. The others:

* **Compiled code stays writable in Firefox.** SpiderMonkey can keep the memory of compiled code read-only, and make it writable only while it changes it. Firefox turns that off in content processes, and Servo leaves it on. Turning it off gained about 7% in one set of six rounds, on ten tests that compile a lot, and 3% in a shorter one. Over the whole of JetStream it gained 2.4% in seven rounds, and one of the seven was slower. It stays as it is, which is a decision about security: a script that can already write to any memory could then replace compiled code directly. Firefox's content processes run in a sandbox. Servo's don't by default. `--sandbox` turns one on, but only on x86-64 Linux and on Intel Macs.
* **Firefox collects single zones.** That gained 3% in the same tests, which is within the noise.

## WPT

`nestedcheckpoint` and `backgroundsweep` were compared on 7,665 pages that use promises, collections, workers, frames and the like. No page got worse because of them. With `nestedcheckpoint` 3 pages differed, and with `backgroundsweep` 4. All of them are pages whose result also changes between runs without the patch: `redirect-keepalive.https.any.html`, `clients-get.https.html` and `iframe-loading-lazy-reload-location-reload.html`, which the saved comparison lists as lost, each failed at least once in six runs without `backgroundsweep` too.

`clientresults`, `microtaskbatches` and `finishedworkers` were compared on the same pages, one after the other. With all three, no page got worse than without them. In the runs in between, one page each time did: `shared-stylesheet-image-cache-bypass-strict-first.html` with `microtaskbatches`, and one subtest of `webtransport/close.https.any.html` with `clientresults`. Both also fail now and then without the patches: the first once in 7 runs, and a subtest of the second once in 24.

## What helped little or not at all

* Profile-guided optimization, trained on Speedometer 3 and SunSpider and not on JetStream: about 6% on the nine tests, and 1% on the whole benchmark, which is less than the noise. It adds a training step to every build of the library.
* Marking on several threads, another memory allocator for C++, and letting the heap grow further between collections: no gain beyond the noise.

## One process or one per site

The same build ran with and without `--multiprocess`.

| | One process | A process per site |
|---|---:|---:|
| Link to a new site, to the first frame | 23 ms | 38 ms |
| Link within the site, to the first frame | 11 ms | 13 ms |
| Speedometer 3 | 5.89 | 5.63 |

JetStream is in the first table and shows no loss. The links are medians of 100 each, between small local pages at 25 addresses of `127.0.0.0/8`, in a new browser every 25 links. So the new process costs about 15 ms per new site. On a real page the network and the page's own work are far larger. Speedometer is the median of four rounds of five iterations. It was 3 to 7% lower with a process per site in each of them, but 4% higher in a single trial round before. So there may be a loss of about 4%, and it isn't certain. With the three fixes and one process, the median was 6.29. [The multiprocess note](multiprocess.md) has memory and start-up.

## What is left

* Pre-barriers would allow true incremental collection. That shortens pauses. In the trial `splay` was as fast with it as with `backgroundsweep`, and `pdfjs` a little faster.
* Profile-guided optimization isn't worth its upkeep for now.
* The rest needs work on SpiderMonkey itself, mostly on promises.

## Promises after the fixes

With all the fixes, tests of promises and async functions are the furthest behind Firefox. In two rounds, `doxbee-async` scored 70 against 120, `async-fs` 50 against 70 and `doxbee-promise` 59 against 80.

In a profile of `doxbee-async`, 86% of the time is in native code, and nearly all of that is SpiderMonkey's own. Servo's Rust code takes 4%, so little is left to gain there. No single function stands out, but many tiny ones, such as `NativeObject::setFixedSlot` with 6%, are not inlined. An earlier build of SpiderMonkey that was optimized with a profile, as Firefox's is, went from 53 to 60 on this test. It gained only about 1% over the whole suite, so it isn't used.

## Not checked

* The published library and one compiled with GCC in the same run. The scores above come from two runs.
* An Arm processor, macOS, or an AMD processor. The first cause can't affect Arm.
* Real sites over a network in both modes.
