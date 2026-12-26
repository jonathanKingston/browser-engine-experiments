# Patches to SpiderMonkey

The entries whose names start with `js` and `wasm` patch [SpiderMonkey 153.8.0](https://github.com/servo/mozjs/tree/a60148537b7e5726722918e1a2769578dd0e84b4), the copy that Servo's `mozjs_sys` crate compiles. Each patch is one change, so it can go upstream or away on its own. The ones that Firefox already has name their source.

## Building

Compiling SpiderMonkey takes about seven minutes on four cores. `scripts/replay_servo.py` downloads a finished library instead, if `servo/mozjs-library.json` exists and has one for exactly these patches and this system. It checks the SHA-256 hash, and the tree of the patched source has to match. There is only a library for Linux on x86_64. Everywhere else, and after any change to a patch, the build compiles SpiderMonkey. That needs Clang 19 or newer and Python.

The library holds object code, and the headers and bindings that `mozjs_sys` makes. The workflow [`mozjs-library.yml`](../../.github/workflows/mozjs-library.yml) builds it whenever a patch to SpiderMonkey changes on `main`, and publishes it as a release named after the tree of the patched source. A release is never replaced. Then

```sh
python3 scripts/mozjs_library.py --record
```

downloads it and writes its URL and hash to `servo/mozjs-library.json`. That file is a normal change with a pull request, so a library is only used after its hash is on `main`. Until then, builds compile SpiderMonkey. `python3 scripts/mozjs_library.py --build DIR` makes the same library locally.

A library is only as trustworthy as the machine that made it. The release links to the run that did. Set `"tree"` to another value to compile the source instead.

A sanitizer build always compiles SpiderMonkey, because the sanitizer has to see its code.

## Checks

All of test262 was run in a small program that links the engine, without modules. Before the patches 63,871 tests pass and 1,550 fail. After them 64,472 pass and 949 fail, and none is lost. 953 are skipped in both runs. The module tests ran in Servo, with the pages from WPT.

## Deferred modules

`import defer` has two halves. SpiderMonkey parses it, tracks which modules a deferred one waits for, and evaluates the module when a property of its namespace is read. Servo loads the files. Servo also had its own steps to link and evaluate the module of an `import()`, which did not know the phase. `jsdynamicimportdefer` removes them and lets the engine do it, once Servo has loaded every dependency.

## Start functions of WebAssembly

`WebAssembly.instantiate()` runs the start function of a module in a task of its own. SpiderMonkey starts that task, so Servo pushes no entry settings object for it. A start function that calls `window.open()` with a relative URL then used the URL of the wrong page. `wasmentry` adds `JS::GetOutermostScriptedGlobal`, which returns the global of the outermost JavaScript function on the stack. Servo asks for it only if it has no entry of its own.

## Eras of the Islamic calendars

`Intl.DateTimeFormat` with `era` showed the year 600 as -22 AH. The data in ICU has the name of the era before the Hijrah, but the code has one era for these calendars. `islamiceras` adds the second one to ICU, and that year is 23 BH now. Dates after the Hijrah don't change. `Temporal` doesn't use this code.

## What still fails

| Pages | Cause |
|---:|---|
| 34 | `tco-*`: proper tail calls. The language requires them, but only Safari has them. |
| 37 | The test harness. It fails a page on `unhandledrejection`, unless the `load` event has ended the test first. HTML queues the rejection first. See [the notes on test262](atomics.md#pages-still-failing). With [a fixed wrapper](../harness/README.md#unhandled-rejections-in-test262) they pass. |
