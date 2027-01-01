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

The unit test runs the popup and worker scripts in separate Node contexts
with an in-memory event model. It checks both listener orders and namespace
spellings, then confirms that a retained observer, a fresh worker or an
incorrect reply tag fails the check. This validates the fixture only.
Browser installation, native delivery and cold wake remain unverified.
