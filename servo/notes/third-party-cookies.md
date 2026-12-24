# Third-party cookies

Servo withholds cookies from third-party contexts. The preference `network_third_party_cookie_blocking_enabled` controls it and is on by default. With it off, every context gets the same cookies, as before.

| Entry | What it does |
|---|---|
| `cookiecontext` | Tells the cookie store who asks. Changes nothing by itself. |
| `partitionedcookies` | Keeps cookies with the `Partitioned` attribute in a jar for each top-level site. |
| `thirdpartycookies` | Withholds all other cookies from third-party contexts. |
| `storageaccesspermission` | Adds the `storage-access` permission. |
| `storageaccesscookies` | Gives a frame its cookies back through the Storage Access API. |
| `storageaccessdefault` | Turns that API on by default. |

They need `storagekeysites` and the entries it stands on, which record the sites of a document's ancestors.

## What counts as third-party

The rule is the one that `storagekeysites` uses for storage. A use of cookies is third-party if the site of the URL, or of any document above it, differs from the site of the top-level document. A site includes the scheme.

- A frame of `a.example` inside a frame of `b.example` on a page of `a.example` is third-party.
- A subresource goes with the document that asks for it. That document counts as an ancestor.
- The navigation of a frame goes with the ancestors that the new document will have, so the site that started the navigation does not matter.
- Each request of a redirect chain is judged by its own URL.
- A popup is a top-level document, whoever opens it.
- An `about:blank` or `srcdoc` frame has the origin and the ancestors of a child of its creator.
- A document with an opaque origin, such as a sandboxed frame, has no site in common with anything. Its requests are third-party.
- A worker has the context of its owner. That includes a service worker that passes on a navigation with `fetch(event.request)`.
- A navigation preload request has the context of the new document.

`document.cookie`, `CookieStore`, HTTP requests, `Set-Cookie` headers and WebSocket handshakes all follow this. `cookieStore.set()` rejects in a context where the cookie would be ignored. The embedder's own cookie calls count as top-level.

## Why block, and not partition everything

Both approaches stop a cookie from following someone across sites. Blocking with `Partitioned` as the exception was chosen for two reasons. A site has to ask for a partitioned cookie, so no login state silently splits into one copy for each embedder. And a withheld cookie can be given back later through the Storage Access API without merging two jars.

## Is it a departure from the specifications?

No, so the preference has an ordinary name and no row in the [list of differences](specification-differences.md). [RFC 6265bis](https://www.ietf.org/archive/id/draft-ietf-httpbis-rfc6265bis-20.html#name-third-party-cookies) recommends a policy for third-party cookies "that is as restrictive as compatibility constraints permit", and lets a browser enforce a cookie policy. Fetch leaves out the `Cookie` header if the user agent is configured to disable cookies for the request.

## Partitioned cookies

A cookie with `Partitioned` and `Secure` belongs to one partition. Its key is the top-level site and whether the context is third-party. The second part keeps a frame of `a.example` inside `b.example` from sharing a jar with the page of `a.example` around both. Without `Secure` the cookie is ignored. So is one below a top-level document with an opaque origin, because its partition could never be found again.

- A partitioned and an unpartitioned cookie with the same name are two cookies. Setting or deleting one leaves the other alone. `cookieStore.delete(name)` deletes both.
- The limit of 150 cookies for each registrable domain applies to each partition separately. Otherwise, a page could evict the cookies that a site has elsewhere by embedding it.
- Clearing the data of a site removes its cookies in all partitions, and the cookies that other sites have in partitions of it.
- The key is saved in `cookie_jar.json`. Cookies saved by an earlier build have none and load as before. An earlier build that reads a newer file ignores the key, and treats the partitioned cookies in it as ordinary ones.
- With the preference off, new cookies ignore the attribute, and those that were saved with a partition stay hidden.

## Storage access

A third-party frame starts without access. `document.requestStorageAccess()` decides in this order:

1. A frame with the site of the top-level document gets access without a question, even with another site in between.
2. A state of the `storage-access` permission is used if there is one.
3. Without a state, the frame needs transient user activation, and is refused if it has none.
4. With activation, Servo asks the embedder, as it does for geolocation. No answer counts as a refusal.

Nothing is granted by default or by a heuristic. The specification would also allow a browser to grant access without asking, and discourages it.

With access, the document sees its unpartitioned cookies next to the partitioned ones. Its requests carry them only to its own origin, and no longer after one cross-origin redirect. A WebSocket has another port, so there only the scheme and host have to match. A worker's script is loaded with the access of its owner, but the worker itself has none. Revoking the permission ends the access at once.

A document keeps the access when it navigates itself within its origin. The specification compares the URLs of the navigation with each other but not with the document that navigates, which would hand the access to another origin. WPT expects what Servo does. One WPT page also wants a document to keep the access when a same-site parent navigates it. The specification does not have that, so Servo doesn't do it.

The permission belongs to the pair of top-level and embedded site. A page that queries it sees `prompt` instead of `denied`, as the specification asks. Like Servo's other permissions, it is not saved and is not shared between script threads. A new document in the same thread does find it, which other permissions don't do yet.

### On by default

`storageaccessdefault` turns the API on in the default configuration, because cookies are withheld there. `dom_storage_access_enabled` still turns it off. Then a frame has no way to ask, and stays without its unpartitioned cookies.

- Servoshell on the desktop opens a dialog with the origin of the frame and the buttons Allow and Deny. The page waits for the answer.
- An embedder that doesn't implement `request_permission` refuses, because an unanswered request is a refusal. Headless, Android and OpenHarmony servoshell do that.
- With the blocking preference off, the methods resolve without a question, because nothing is withheld. A user who turns only that off gets no dialogs.

[`storage-access.py`](../cookies/storage-access.py) checks this without the experimental features that WPT always enables. It covers a granted, denied and unanswered request, no click, sandboxed frames with and without the token, an insecure page, and blocking turned off. All eight cases pass with one content process and with several. The dialog was tried by hand on a virtual display, with both answers in both modes.

## Results

All 3,372 pages of these directories, the sandboxing pages included, ran on the entries' base at stage 1504 with one content process:

| Directory | Before | `cookiecontext` | All entries | All, preference off |
|---|---:|---:|---:|---:|
| `/storage-access-api/` | 81 | 81 | 120 | 109 |
| `/cookies/` | 1,113 | 1,113 | 1,114 | 1,113 |
| `/cookiestore/` | 635 | 635 | 635 | 635 |
| `/service-workers/` | 3,120 | 3,119 | 3,121 | 3,120 |
| `/fetch/` | 12,055 | 12,055 | 12,052 | 12,054 |
| `/websockets/` | 1,697 | 1,697 | 1,696 | 1,697 |
| `/html/anonymous-iframe/` | 20 | 20 | 20 | 20 |
| All pages | 21,900 | 21,901 | 21,940 | 21,928 |

The numbers are passing assertions. "Before" is `partitionedcaches`. One line of its unit test `components/storage/tests/cache_storage.rs` has changed since, which no page can notice. The entries apply to stage 1522 with that change, but have not been built there. Between `cookiecontext` and all entries, 47 are gained and 8 lost. Of these, 44 gains and three losses are due to the entries:

- 39 gains are in `/storage-access-api/`, three in `/cookies/`, one is the third-party part of the service worker page for partitioned cookies, and one is a page that sets the `storage-access` permission.
- All three losses expect a cookie on another site to be stored, which is what blocking stops. Two are the `;domain=not-web-platform.test` cases of `/cookies/prefix/__secure.header.https.html`, and one is `/websockets/cookies/cross-origin-cookie-set.html`.

The other five losses come and go. Each page ran six more times on all four:

- `redirect-keepalive` loses two. It timed out in four of the six repeats without the entries, and in two with them.
- The page with duplicate `Content-Disposition` headers also failed once without the entries.
- `h1-parsing` failed once, and passed all 24 repeats.
- `srcdoc-lifecycle-crash` waits for a promise that [may never settle](storage-access.md#a-promise-that-may-never-settle). It timed out in all 24 repeats.

Two pages outside these directories fail since then, `stateful-client-bounce` and `stateless-client-bounce` in `/nav-tracking-mitigations/`. They return early in a browser that allows cookies on other sites. Now they go on, and need bounce tracking mitigations, which Servo does not have.

With the preference off, the gains in `/storage-access-api/` come from the permission, which WebDriver can now set. No loss there is due to the entries.

Most of what still fails in `/storage-access-api/` needs access to other stores or the Storage Access Headers. Four assertions need `PermissionStatus.name`, which Servo does not have for any permission.

With several content processes, the 404 pages of [the multiprocess check](multiprocess.md#checking-a-batch) agree with one process. `update-not-allowed` timed out in one of the two runs, as it did before at stage 1299. The tab test gives the expected results except for `device-ids`, which also fails without the entries, because `sharedids` came after stage 1504. At stage 1299, the `/storage-access-api/` and `/cookies/` pages matched one process too. Nine `/cookiestore/` pages timed out there at a cookie without a name, with and without the entries. That is the known [upstream bug](multiprocess.md).

### The local page

[`third-party-cookies.sub.https.html`](../cookies/third-party-cookies.sub.https.html) checks what WPT misses: nested frames, redirects through another site, `about:blank` and sandboxed frames, workers, navigations that a service worker handles, the limit for each partition, and WebSockets. All 17 checks pass, with one content process and with several. Without the entries, or with the preference off, 16 fail, because they expect blocking.

To run it, copy the directory to `cookies/local` in a separate WPT checkout, and run `/cookies/local/third-party-cookies.sub.https.html` there with a new manifest. The pinned manifest doesn't have it.

## What a compromised content process can do

The content process tells the network process in which context a request is made. Nothing checks that. A compromised process can claim to be a top-level document, and then read and set the cookies of any site, as it already could. It can ask for the cookies of any URL, including `HttpOnly` ones, because the network process does not know which process sends a message or what it hosts. The constellation has a trustworthy record of each document's ancestors, but isn't asked. Blocking therefore protects against pages, not against a process that an attacker has taken over.

Closing that needs a separate channel for each content process, with the sites it may use fixed by the constellation. That is worth doing for all of `CoreResourceMsg`, not only for cookies.

## Limits

- Until the pending [`SameSite` entries](samesite-cookies.md) land, `SameSite` is not enforced, and a cookie with `SameSite=Lax` that also has `Partitioned` is stored from a third-party frame. With them, storage access only gives back cookies with `SameSite=None`.
- The HTTP cache is not partitioned by this, and HTTP authentication is still sent.
- The limit of 10 KiB for each partition that the `Partitioned` draft suggests is missing.
- `cookieEnabled` stays true in a third-party frame, because partitioned cookies work there.
- The Storage Access Headers and access to stores other than cookies are missing. So is WebDriver's Set Storage Access command. FedCM and Permissions Policy, which the algorithm also consults, are not in Servo.
