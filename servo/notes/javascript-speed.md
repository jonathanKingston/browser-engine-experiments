# Why Servo's JavaScript is slower than Firefox's and Chrome's

Servo and Firefox 153.8 use the same SpiderMonkey, so Firefox shows what that engine can do. Of Servo's gap to Chrome in JetStream 3, about 40% is in how Servo builds and uses SpiderMonkey. The rest is SpiderMonkey itself.

Three causes on Servo's side were found. Fixing all three in a trial build gained 12% in both rounds and closed about half of the gap to Firefox. The library this project publishes avoids the first, and the entries `nestedcheckpoint` and `backgroundsweep` fix the other two.

## JetStream 3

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

Clang's code is right. [The library this project publishes](spidermonkey.md) is compiled with Clang, so a build with the patched SpiderMonkey should not have the fault. That library was not measured. macOS builds use Clang too.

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

## WPT

Both entries were compared on 7,665 pages that use promises, collections, workers, frames and the like. No page got worse because of them. With `nestedcheckpoint` 3 pages differed, and with `backgroundsweep` 4. All of them are pages whose result also changes between runs without the patch: `redirect-keepalive.https.any.html`, `clients-get.https.html` and `iframe-loading-lazy-reload-location-reload.html`, which the saved comparison lists as lost, each failed at least once in six runs without `backgroundsweep` too.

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

## Not checked

* The speed of the published library, and of the two entries together with it.
* An Arm processor, macOS, or an AMD processor. The first cause can't affect Arm.
* Real sites over a network in both modes.
