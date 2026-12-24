# Origin private file system

The stages are `opfsstorage`, `opfsdirectories`, `opfsiteration`, `opfsgetfile`, `filesliceend`, `opfswritable`, `messageerrorsource`, `opfsclone` and `opfssync`, in that order. They add `navigator.storage.getDirectory()` and the handles of the [File System specification](https://fs.spec.whatwg.org/) behind `dom_origin_private_file_system_enabled`, which the experimental configuration turns on. Upstream Servo had no patch for this on 22 December 2026. [servo/servo#43314](https://github.com/servo/servo/issues/43314) asks for it.

## Results

Pages were compared before and after on Linux x86_64, with all nine stages in one build. The build before has every stage through `dropwdframepaint`. Each patch was also compiled on its own, one stage earlier. The rooting lint reports nothing with or without the stages. Each build ran the list three times. The saved pair is the first run of each.

| Pages | Count | Passed before | Passed after |
|---|---:|---:|---:|
| `/fs/`, `/file-system-access/`, `/storage/`, `/IndexedDB/`, `/FileAPI/` | 1,116 | 928, 928, 928 | 1,005, 1,005, 1,005 |
| Controls for messages, inherited origins and service workers | 444 | 334, 335, 335 | 333, 334, 335 |

* 77 file system pages gained a pass in all three runs, including the 15 in service workers. Chrome and Firefox both pass 98 pages in `/fs/`, `/file-system-access/` and `/storage/`. Servo passed 22 of them and now passes all 98.
* No page that passed every baseline run failed all three with the stages. `/service-workers/service-worker/fetch-event-within-sw.https.html` failed two of them. The cause is another page: `fetch-cors-exposed-header-names.https.html` never removes its worker for `resources/simple.html`, which then wins over the worker of any later page in the same browser. With that page first, `fetch-event-within-sw.https.html` fails three times out of three on both builds. In a new browser, it passes eight times out of eight on both. `fetch-event.https.html` is affected in the same way.
* `static-router-fetch-event.https.html` in the same folder failed one of three runs on both builds.
* `IndexedDB/idbtransaction-oncomplete.any` was unstable on both builds in earlier rounds, but not in this one. Two read-only transactions race, and the test expects the first to finish first.
* Three `FileSystemObserver.https.tentative.any` pages went from `OK` to `ERROR`. They used to fail at `getDirectory()`. Now they go further and need `FileSystemObserver`, which is missing. They lost no passing assertion.

Five earlier rounds, on stages `serviceworkers`, `workerimports`, `webtransportstats` and `svgimagesize`, gained the same 77 pages.

35 pages in `/fs/` and `/file-system-access/` still fail. They need `move()`, `remove()`, `getUniqueId()`, `FileSystemObserver`, lock modes, storage buckets, the back/forward cache, or the file pickers and their permission methods. Chrome and Firefox do not both pass any of them.

## Where the files are

The client storage thread keeps one file system for each storage key, next to its IndexedDB data. SQLite holds the tree of names. The contents of each file are in a file on disk whose name is a random UUID.

* Script can only name an entry through a value in a SQL query. No name becomes part of a path. Empty names, `.`, `..` and names with a separator get a `TypeError`.
* A request has no origin. Its connection does, and the constellation checks that when the connection opens. The next section says what that check misses. An open file also belongs to the connection that opened it.
* The content process never opens a file. `getFile()` registers the contents with the file manager inside the main process, and script gets an id that only works for its origin. There is no message that lets a content process register a path.
* Opaque origins get a `SecurityError`. Private browsing and `--temporary-storage` use the temporary directories that storage already deletes on exit.
* Contents that a crash leaves without an entry are deleted when the file system is next opened.

## The origin check, and what it does not stop

The batch needs `opaqueorigins`, which lets the constellation find the origin that an `about:srcdoc` or `about:blank` document inherits. Without it those documents are refused storage.

The check holds for pages, because script cannot change what Servo sends. It does not hold for a content process that an attacker has taken over. A build whose content process lied was run with `--multiprocess` against a second origin. In each accepted case below, it could list the names and sizes of the other origin’s files. Reading their contents failed, because the file manager also checks the origin.

| What the content process lies about | Result |
|---|---|
| The pipeline that sends the message | Accepted |
| The URL of a new iframe | Accepted |
| The creator of an `about:blank` iframe | Accepted |
| The final URL of its own document | Accepted |

The first two also satisfy the check in the pin, by reading it. All script threads share one channel to the constellation, and each message names its own pipeline. An earlier version of this batch followed creators only within one event loop. That refused the last two but not the first two, so it was dropped. The constellation needs to know which event loop sent a message. This affects all storage. The comment on the check points to [servo/servo#11722](https://github.com/servo/servo/issues/11722).

## Checks outside WPT

Unit tests in `servo-storage` cover names, locks, quotas, atomic replacement, files left after a crash, ownership of open files, separation of origins and a tree 1,500 directories deep. A test in `servo-net` covers slices.

These checks ran on stage `webtransportstats`, with the same added and removed lines. A page tried `..`, `../x`, `/etc/passwd`, `CON`, `tree.sqlite`, a NUL, a lone surrogate and a name of 100,000 characters for files and directories. It also tried empty, 30 MB and 9 GB files, and sizes over the quota. A second origin saw none of the files and got `messageerror` for a handle. A sandboxed frame got a `SecurityError`. Files were still there after a restart, including with `--multiprocess` and in a profile that the baseline build had created. `--temporary-storage` left nothing behind.

## Known gaps

* `move()`, `remove()`, `getUniqueId()`, lock modes, `FileSystemObserver`, storage buckets and the pickers for the user’s own files are not implemented.
* Shared and service workers open their storage connection through the document that created them. The constellation refuses it once that document is gone. This also affects other storage.
* All file operations of an origin run on the client storage thread. A large write delays its other requests.
* The quota counts the space that other storage used when the file system was opened, not its growth since then.
* A stream that a page abandons keeps its lock until the page goes away.
* A `File` from before an in-place write by a sync access handle reads the new bytes. It should fail with a `NotReadableError`.
* The comments cite steps that come from the tests and earlier knowledge of the specification. They have not been checked against its current text.
* macOS and Windows have not been tested. Private browsing has only been tested through the shared temporary directory code.

Older bugs in slices of blobs also affected these files. The pending entries from `blobsliceurl` to `blobslicestream` fix them:

* The blob URL of a slice could not be fetched (`blobsliceurl`), and would have had the type of its parent (`blobslicetype`).
* A slice of a slice could read past the end of the first one, and its negative offsets counted from the wrong end. `slice()` did this (`blobslicerange`), and so did the file manager once the first slice had been read (`blobslicenested`).
* A slice that had been read reported the wrong size (`blobslicesize`).
* `stream()`, `arrayBuffer()`, `bytes()` and `FileReader` returned the whole file for a slice of a file on disk (`blobslicestream`).

All but the last also happened with blobs in memory. The [slice checks](../bench/blob-slices.html) compare every way to read a slice with a slice of a string, for blobs in memory and files on disk. Serve the page from localhost, and add `?long` for a file that is read in several chunks.
