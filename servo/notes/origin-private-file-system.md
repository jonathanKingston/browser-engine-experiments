# Origin private file system

The stages are `opfsstorage`, `inheritedstorage`, `opfsdirectories`, `opfsiteration`, `opfsgetfile`, `filesliceend`, `opfswritable`, `messageerrorsource`, `opfsclone` and `opfssync`, in that order. They add `navigator.storage.getDirectory()` and the handles of the [File System specification](https://fs.spec.whatwg.org/) behind `dom_origin_private_file_system_enabled`, which the experimental configuration turns on. Upstream Servo had no patch for this on 22 December 2026. [servo/servo#43314](https://github.com/servo/servo/issues/43314) asks for it.

## Results

Pages were compared before and after on Linux x86_64, with all ten stages in one build. Each patch was also compiled on its own. Each build ran the list three times. The saved pair is the first run of each.

| Pages | Count | Passed before | Passed after |
|---|---:|---:|---:|
| `/fs/`, `/file-system-access/`, `/storage/`, `/IndexedDB/`, `/FileAPI/` | 1,116 | 927, 925, 928 | 1,003, 1,004, 1,003 |
| Controls for messages, inherited origins and service workers | 444 | 205, 205, 205 | 207, 207, 207 |

* 77 file system pages gained a pass in all three runs, including the 15 in service workers. Chrome and Firefox both pass 98 pages in `/fs/`, `/file-system-access/` and `/storage/`. Servo passed 22 of them and now passes all 98.
* `inheritedstorage` also fixed two `BroadcastChannel` pages, `inherited-origin.window.html?urlType=blank` and `?urlType=srcdoc`.
* No page that passed every baseline run failed any run with the stages.
* `IndexedDB/idbtransaction-oncomplete.any` is unstable on both builds. Two read-only transactions race, and the test expects the first to finish first. In the three runs, the shared worker page passed twice before and never after. In ten more runs of its four variants on each build, 4 of 40 failed before and 6 of 40 after. The shared worker page failed once before and never after.
* Three `FileSystemObserver.https.tentative.any` pages went from `OK` to `ERROR`. They used to fail at `getDirectory()`. Now they go further and need `FileSystemObserver`, which is missing. They lost no passing assertion.

35 pages in `/fs/` and `/file-system-access/` still fail. They need `move()`, `remove()`, `getUniqueId()`, `FileSystemObserver`, lock modes, storage buckets, the back/forward cache, or the file pickers and their permission methods. Chrome and Firefox do not both pass any of them.

## Where the files are

The client storage thread keeps one file system for each storage key, next to its IndexedDB data. SQLite holds the tree of names. The contents of each file are in a file on disk whose name is a random UUID.

* Script can only name an entry through a value in a SQL query. No name becomes part of a path. Empty names, `.`, `..` and names with a separator get a `TypeError`.
* A request has no origin. Its connection does, and the constellation checks that when the connection opens. The next section says what that check misses. An open file also belongs to the connection that opened it.
* The content process never opens a file. `getFile()` registers the contents with the file manager inside the main process, and script gets an id that only works for its origin. There is no message that lets a content process register a path.
* Opaque origins get a `SecurityError`. Private browsing and `--temporary-storage` use the temporary directories that storage already deletes on exit.
* Contents that a crash leaves without an entry are deleted when the file system is next opened.

`inheritedstorage` changes a security check. The constellation compared the origin that script claims with the origin of the pipeline’s URL, so it refused every `about:srcdoc` and `about:blank` document. It now looks up the parent or creator itself, and accepts its origin only if both documents share an event loop. That process already has the origin. It does not trust the origin in `LoadData`, which a content process can choose.

## What the origin check does not stop

The check holds for pages, because script cannot change what Servo sends. It does not hold for a content process that an attacker has taken over. A build whose content process lied was run with `--multiprocess` against a second origin. When accepted, it could list the names and sizes of the other origin’s files. Reading their contents failed, because the file manager also checks the origin.

| What the content process lies about | With `inheritedstorage` | With `opaqueorigins` |
|---|---|---|
| The pipeline that sends the message | Accepted | Accepted |
| The URL of a new iframe | Accepted | Accepted |
| The creator of an `about:blank` iframe | Refused | Accepted |
| The final URL of its own document | Refused | Accepted |

The first two also satisfy the check in the pin, by reading it. All script threads share one channel to the constellation, and each message names its own pipeline. The constellation needs to know which event loop sent a message. This affects all storage. The comment on the check points to [servo/servo#11722](https://github.com/servo/servo/issues/11722).

`inheritedstorage` does nearly the same job as the pending `opaqueorigins`. It will be dropped, and the other stages rebased onto `opaqueorigins`, once that batch has been measured.

## Checks outside WPT

Unit tests in `servo-storage` cover names, locks, quotas, atomic replacement, files left after a crash, ownership of open files, separation of origins and a tree 1,500 directories deep. A test in `servo-net` covers slices.

A page tried `..`, `../x`, `/etc/passwd`, `CON`, `tree.sqlite`, a NUL, a lone surrogate and a name of 100,000 characters for files and directories. It also tried empty, 30 MB and 9 GB files, and sizes over the quota. A second origin saw none of the files and got `messageerror` for a handle. A sandboxed frame got a `SecurityError`. Files were still there after a restart, including with `--multiprocess` and in a profile that the baseline build had created. `--temporary-storage` left nothing behind.

## Known gaps

* `move()`, `remove()`, `getUniqueId()`, lock modes, `FileSystemObserver`, storage buckets and the pickers for the user’s own files are not implemented.
* Shared and service workers open their storage connection through the document that created them. The constellation refuses it once that document is gone. This also affects other storage.
* All file operations of an origin run on the client storage thread. A large write delays its other requests.
* The quota counts the space that other storage used when the file system was opened, not its growth since then.
* A stream that a page abandons keeps its lock until the page goes away.
* A `File` from before an in-place write by a sync access handle reads the new bytes. It should fail with a `NotReadableError`.
* The comments cite steps that come from the tests and earlier knowledge of the specification. They have not been checked against its current text.
* macOS and Windows have not been tested. Private browsing has only been tested through the shared temporary directory code.

* The pending service worker entries, `workerready` and those with it, change some of the same lines. With both sets, only `opfsgetfile` needs merging by hand, because each set adds a value to what `new_resource_threads` returns. That combination has not been built or tested. The results above do not need those entries.

Two older bugs in blobs also affect these files. The blob URL of a slice cannot be fetched, and a slice of a slice can read past the end of the first one. Both also happen with blobs in memory on the baseline.
