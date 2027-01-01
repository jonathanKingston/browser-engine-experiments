# Two messages in one background worker

The [synthetic MV3 package](messaging/manifest.json) has a worker and an
action popup. It requests no permissions and has no content script or host
access. This checks an ordinary runtime API that the [web service worker
control](WORKER.md) does not exercise.

On a browser that supports this fixture, use a clean disposable profile and
explicitly load just the `messaging` directory as an unpacked extension.
Confirm loading and open the action popup once. Leave it open for the result.
Start each trial with a fresh worker. A browser that cannot load the fixture
has no messaging result.

The popup waits for the first reply before sending the second request.
One listener records the first tag, removes itself and declines to reply.
The other echoes both tags with a worker-local counter. Either listener
may run first, so only the second reply checks the observer's state.
Expect `PASS first/1 second/2 observed first`. A restart between messages
resets the counter and must fail this warm-worker check.

## Offline test

Run from the repository root with Node.js 18 or newer on the path.

```sh
python3 -m unittest discover -s tests -p test_webextension_messaging.py -v
```

The [offline dispatcher](check_messaging.cjs) runs the popup and worker
scripts on separate Node threads. The first send waits for top-level
listener registration. The second uses the same execution. Each execution
owns its channel and accepts at most one pending request.

Both listener orders and namespace spellings must work. A retained observer,
a new worker between sends or a mismatched tag must fail the popup check.
The test also stops a worker with a queued send and stops another after
dispatch but before accepting its reply. A closed channel rejects new work.
The driver waits for each thread to exit.

This models the fixed fixture only. Native delivery needs a browser-owned
extension execution and a same-extension sender. The web worker control
routes DOM messages to a web registration and supplies neither identity.
Browser installation and native cold wake remain unverified.
