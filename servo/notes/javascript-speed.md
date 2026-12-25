# Why Servo's JavaScript is slower than Firefox's and Chrome's

Servo and Firefox 153.8 use the same SpiderMonkey, so Firefox shows what that engine can do. Of Servo's gap to Chrome in JetStream 3, about 40% is in how Servo builds and uses SpiderMonkey. The rest is SpiderMonkey itself.

Three causes on Servo's side were found. Fixing all three gained 12% in both rounds and closed about half of the gap to Firefox. The fixes were a trial: none is in the series as a patch, and WPT has not been run on them.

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

After each job, `run_a_script` calls `perform_a_microtask_checkpoint`. That collects the global of every document, and then finds that a checkpoint is running already. Returning first, and keeping the root of the global from one job to the next, takes `doxbee-promise` from 33.6 to 42.3 in five rounds. Firefox has 59.6.

### 3. Garbage is swept on the page's thread

SpiderMonkey only sweeps on a helper thread if a collection is incremental. Servo has `js_mem_gc_incremental_enabled` off, because it has [no pre-barriers yet](https://github.com/servo/servo/issues/7621). If script runs between the slices of a collection, the collection can miss a live object and corrupt memory.

`js_mem_gc_incremental_enabled=true` with `js_mem_gc_incremental_slice_ms=99999` marks and sweeps in one slice, so no script runs between them. The log of a run of `splay` and `pdfjs` shows that. `splay` goes from 103 to 171, and `pdfjs` from 87 to 109, in three rounds.

A slice limit is a time and not a promise: a collection that takes longer than 99 seconds would still be split, and so might one that something else interrupts. That needs a look before these become defaults.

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

JetStream is in the first table and shows no loss. The links are medians of 100 each, between small local pages at 25 addresses of `127.0.0.0/8`, in a new browser every 25 links. So the new process costs about 15 ms per new site. On a real page the network and the page's own work are far larger. Speedometer is the median of four rounds of five iterations. It was 3 to 7% lower with a process per site in each of them, but 4% higher in a single trial round before. So the loss is about 4% at most, and not certain. With the three fixes and one process, the median was 6.29. [The multiprocess note](multiprocess.md) has memory and start-up.

## What to do next

1. Use the Clang library. It comes with the patched SpiderMonkey.
2. Make a patch of the microtask fix. It is a few lines in `script_thread.rs` and `job_queue.rs`.
3. Make a patch of the two garbage collection settings, after a WPT run with debug assertions. Pre-barriers would allow true incremental collection.
4. Leave out profile-guided optimization for now.

The rest needs work on SpiderMonkey itself, mostly on promises.

## Not checked

* WPT with any of the fixes.
* An Arm processor, macOS, or an AMD processor. The first cause can't affect Arm.
* Real sites over a network in both modes.
