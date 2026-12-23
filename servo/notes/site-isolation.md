# Sandbox and site isolation

Servo gives most sites their own process in multiprocess mode, but nothing restricts those processes. The sandbox option doesn't work on Linux x86_64: the kernel ends every content process and no page loads. These are results for upstream Servo. The series doesn't change the sandbox code, and its own run is pending.

[servo_isolation.py](../../scripts/servo_isolation.py) checks both from outside the browser. On Linux x86_64, 23 December 2026:

| Build | Mode | Sites kept apart | Process protections |
| --- | --- | --- | --- |
| Series at `svgcsstransform` | `--multiprocess` | build pending | build pending |
| Series at `svgcsstransform` | `--multiprocess --sandbox` | build pending | build pending |
| Nightly of 22 December (`3ed1c03e9`) | `--multiprocess` | 5 of 6 | 0 of 5 |
| Nightly of 22 December | `--multiprocess --sandbox` | no page loads | no page loads |
| Chromium 159.0.8154.112 | default | 6 of 6 | 5 of 5 |

Servo runs everything in one process unless `--multiprocess` is given, so a default Servo has none of these.

These checks show whether a protection is in place. They don't show that it withstands an attack.

## Sites kept apart

Each check loads local pages on new sites and counts the content processes that appear.

| Second page | Series | Nightly | Chromium |
| --- | --- | --- | --- |
| Another site in another tab | pending | yes | yes |
| Another site in a frame | pending | yes | yes |
| Two more sites in two frames | pending | yes | yes |
| Same site in a sandboxed frame | pending | yes | yes |
| `https` frame in an `http` page of the same host | pending | no | yes |
| Another site in the same tab | pending | yes | yes |

A frame of the same site shares its parent's process in all three. Servo names a process by its registered domain without the scheme, so an attacker on the network who controls the `http` page shares a process with the `https` one.

## Process protections

The script reads `/proc` for each content process while a page is open.

| Every content process has | Series | Nightly | Chromium |
| --- | --- | --- | --- |
| A system call filter | pending | no | yes |
| `no_new_privs` | pending | no | yes |
| Its own network namespace | pending | no | yes |
| Its own process namespace | pending | no | yes |
| Its own file system root | pending | no | yes |

So a Servo content process has all the rights of the user who started the browser. It can open that user's files, which include Servo's saved cookies and storage, connect to the network and signal other processes. That follows from what the kernel reports. It was not tried from inside a process.

## The sandbox option

`--sandbox` uses [gaol 0.2.1](https://crates.io/crates/gaol). It does start in this container, as root and as an ordinary user: the namespaces and the empty file system root are set up. Then its filter ends the process with `SIGSYS`.

* The kernel log names system call 302, `prlimit64`, each time.
* The filter allows about 30 calls, chosen in 2015. A content process without the sandbox made 24 others from its start to loading a small page, a few of them before the sandbox would begin. They include `openat`, `clone3`, `sendmsg`, `epoll_wait` and `statx`. Current C libraries use the first two to open files and start threads, so allowing `prlimit64` alone won't be enough.
* The constellation never learns that the process ended. The browser stays open and the page never loads.
* Servo doesn't collect sandboxed processes, so each stays as a zombie. The code has a TODO for it. Each also leaves an empty `/tmp/gaol.*` directory.
* On ARM Linux the code starts the process without a sandbox, and the process then panics. This wasn't run.

## Requests for another site

From reading the pin and the series, as in [multiprocess.md](multiprocess.md#isolation): the network and storage threads act on the URL in a content process's message. Nothing compares it with the sites that the process holds. Separate processes alone therefore don't protect cookies or `localStorage` from a process that has been taken over. The series does make this check in one place: the constellation refuses a web locks connection for an origin that the process doesn't hold.

## Chrome and Firefox

* Chrome on desktop [locks each process to one site](https://chromium.googlesource.com/chromium/src/+/main/docs/process_model_and_site_isolation.md), counting the scheme. Its [Linux sandbox](https://chromium.googlesource.com/chromium/src/+/main/sandbox/linux/README.md) combines namespaces, an empty root and a system call filter. `site_per_process_browsertest.cc` tests the processes, and `security_exploit_browsertest.cc` has 151 tests of what the browser does with a content process that misbehaves.
* Firefox with Fission [uses a process type per site](https://firefox-source-docs.mozilla.org/dom/ipc/process_model.html). Its content sandbox level is [6 on Linux, 3 on macOS and 9 on Windows](https://github.com/mozilla-firefox/firefox/blob/main/browser/app/profile/firefox.js). The Linux levels add a system call filter, brokered file access, network limits and a new root, then no display server and a default refusal of `ioctl`. `security/sandbox/test` tries files and system calls from inside a content process.

The six and five checks here are ours. They are comparable between browsers, but they are not either project's test suite.

## Repeating it

The script needs Linux, `openssl` and, for Chromium, `chromedriver`. A run takes about ten seconds:

```sh
python3 scripts/servo_isolation.py path/to/servoshell --name "$stage" \
  --out "servo/results/isolation/$stage.json"
python3 scripts/servo_isolation.py path/to/chrome --browser chromium --name "$version" \
  --out "servo/results/isolation/chromium-$version.json"
```

Run it as an ordinary user. Chromium's sandbox refuses to start as root. Only root can read the signal that ended a sandboxed Servo process, so it is `unknown` in the saved results. Both runs of each browser agreed.

Every step uses new site names. Chromium keeps a process for a while after its page closes and uses it again for the same site, which made two checks fail in earlier versions of the script. A page that doesn't load counts as not measured, not as a failure.

## Not checked

* Reaching files, sockets, other processes or another site's data from inside a content process. That needs test code inside Servo, as Chrome and Firefox have. It would be the stronger measurement, and should come once the sandbox starts.
* Whether responses that a page may not read reach its process. Servo has no opaque-response blocking.
* Workers' processes, macOS, Windows, and Firefox itself.
