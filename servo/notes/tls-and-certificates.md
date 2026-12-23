# TLS and certificates

Can the dashboard's "TLS and certificates" check be measured? Yes. `scripts/servo_tls.py` opens 49 local pages in each browser and takes about a minute per browser. Six are controls that every browser must pass. The figure is the number of the other 43 where Servo does what Chrome does.

| Browser | Matches Chrome | Protects less | Protects more |
|---|---:|---:|---:|
| Servo with the series, through `svgcsstransform` | 27 of 43 | 2 | 14 |
| Servo without it, at the pin `875075355` | 27 of 43 | 2 | 14 |
| Firefox 162.0.2 | 39 of 43 | 1 | 3 |
| Chrome for Testing 159.0.8154.112 | 43 of 43 | | |

The four ran together on Linux x86_64 on 23 December 2026, and a second run gave the same outcome for every case in every browser. [`results/tls.json`](../results/tls.json) holds every outcome, with each browser's own error and the protocols and ciphers it offers.

Servo is stricter than Chrome far more often than it is weaker. It stopped every case that Chrome stops, except a revoked certificate. Eight of its 16 differences come from one broken button. Repairing only that would bring the figure to 33: seven cases would match, and an expired certificate on an HSTS host would no longer.

## Where Servo differs

| Case | Servo | Chrome | Firefox | Decided by |
|---|---|---|---|---|
| Expired, not yet valid, self-signed, another host's name, name only in the subject, untrusted root, missing intermediate | block | pass | pass | rustls refuses the certificate. Servo's button to pass the error doesn't work. |
| Exception for one host, used on another | block | pass | pass | The same button |
| Missing intermediate, with its address | block | load | pass | rustls doesn't fetch intermediates |
| Revoked, with a stapled answer | **load** | block | block | rustls leaves the answer unchecked |
| 1024-bit RSA key | block | load | load | rustls takes no RSA key under 2048 bits |
| 512-bit RSA key | block | pass | block | The same |
| TLS 1.2 with ECDHE and AES-CBC, SHA-1 | block | load | load | rustls has no CBC ciphers |
| TLS 1.2 with RSA key exchange, AES-GCM and AES-CBC (two cases) | block | load | load | rustls has no RSA key exchange |
| HTTP under a preloaded top-level domain | **http** | https | https | Servo's preload lookup |

`load` shows the page. `pass` shows an error with a button that then shows the page. The script presses the button and counts it only when the page appears. `block` leaves no way past.

- **The button.** "Allow certificate temporarily" sends an `XMLHttpRequest` to `chrome:allowcert`. The error page has an opaque origin, so this is a cross-origin request, and `main_fetch` in `components/net/fetch/methods.rs` refuses any such scheme but HTTP and HTTPS. The page reloads with the same error. This is [servo/servo#34685](https://github.com/servo/servo/issues/34685), and [#36946](https://github.com/servo/servo/pull/36946) is open to fix it.
- **An exception isn't tied to a host.** `CertificateErrorOverrideManager` in `components/net/connector.rs` keeps the certificate alone. With the request repaired by hand, on both builds, an exception for one host also let the same certificate through on another. Chrome and Firefox ask again. The case "Exception for one host, used on another" will show this as `load` once the button works.
- **An exception also passes HSTS.** The page offers the button on an HSTS host too, where Chrome and Firefox offer none, and the repaired request opened the site. That case matches Chrome only because the button is broken.
- **Preloaded top-level domains.** `is_host_secure` in `components/net/hsts.rs` starts at the registrable domain. The list has `app` and `dev`, but Servo never looks them up, so `http://` stays `http://` on every site there that isn't listed itself.
- **Old servers.** The three TLS 1.2 cases are the ones most likely to stop a real site. A server with only those ciphers opens in Chrome and Firefox and not in Servo.

## What decides each outcome

rustls 0.23.48 with rustls-webpki 0.103.17 decides which certificates, protocols and ciphers are good. It accounts for every refusal under "Certificates" and "Protocols and ciphers". It offers TLS 1.2 and 1.3 and nine ciphers, all ECDHE or TLS 1.3 with AES-GCM or ChaCha20. Chrome and Firefox offer 15, and the other six are the CBC and RSA key exchange ones above. On Linux, rustls-platform-verifier adds the system's roots and the file given in `--certificate-path`.

Servo's own code shows the error page, keeps exceptions, and does all of HSTS and mixed content. All eight mixed content cases match Chrome, and seven of the eight HSTS cases do.

## What a user can see

- An error page with the text "client error (Connect)", the button above, "Go back", and the certificate in base64. It doesn't say what is wrong, which host was asked for, or who issued the certificate. The real reason, such as `InvalidCertificate(Expired)`, only goes to the log. A failure other than the certificate, such as an old protocol, gives a plain page with the same text and no button. A bad RSA key does too.
- servoshell has no padlock, no "not secure" label and no certificate viewer.
- By its source, `--devtools` sends the protocol, cipher and key exchange group of each request to Firefox's network panel. `SecurityInfo` in `components/devtools/actors/network_event.rs` leaves the certificate's fields empty, although `net` passes the whole chain.
- `--ignore-certificate-errors` accepts everything, for the whole run. `--certificate-path` adds roots. Both work, and they are the only ways past an error.
- The embedding API has no call for certificate errors, so another browser built on Servo can't do better without changing it.

## Does the series change anything?

No. All 49 outcomes, Servo's errors and the ciphers it offers are the same with and without the series.

The series changes `connector.rs`, but only for connection limits, WebSockets over HTTP/2 and WebTransport. `webtransporthashes` adds a second certificate check, used only for WebTransport with `serverCertificateHashes`. A few patches, such as `beaconmixed` and `sandboxedblob`, touch mixed content for beacons, blobs and workers, which aren't cases here. `upgradeheader` changes which requests carry `Upgrade-Insecure-Requests`.

The comparison is with the unpatched Servo pin, built the same way. A nightly would say how current Servo does, but its host, `download.servo.org`, is refused in this environment.

## Running it

```sh
python3 scripts/replay_servo.py --out .runs/servo --build --jobs 4
python3 scripts/servo_tls.py --browser servo=.runs/servo/servo/target/release/STAGE \
    --browser chrome=/usr/bin/google-chrome --browser firefox=/usr/bin/firefox --report run.json
python3 scripts/servo_tls.py --summary run.json
python3 scripts/servo_tls.py --save STAGE run.json
```

It needs `openssl`, `certutil` from `libnss3-tools`, `chromedriver` and `geckodriver`. Everything else is made for the run in a temporary folder: a root, the certificates under it and their keys, and one local server for each kind of certificate or cipher. Nothing leaves the machine and no key is kept. `--only HSTS` runs some of the cases.

Each case gets a new browser process and an empty profile that trusts the run's root. A valid page has to open first, because Chrome sometimes started without the root in early runs, when two copies of the script ran at once. The script starts the browser again if that happens. `--save` refuses a run whose controls failed.

`tests/test_servo_tls.py` opens the same servers with Python's TLS client and checks that each certificate is wrong in the way its name says.

The slow part is building Servo, which took 17 minutes on four cores for the unpatched pin. The [Servo sites workflow](../../.github/workflows/servo-sites.yml) is the natural place to repeat this, as it already builds the newest stage and fetches a nightly, Chrome and Firefox. It would need one more step.

## Limits

- The root is local. Chrome has further rules for public roots, such as Certificate Transparency, shorter lifetimes and 2048-bit keys, and none of them are tested here. A 1024-bit key that loads here may not load on a public site.
- Triple DES and RC4 are gone from OpenSSL. Those two servers refuse every client as a server with only those ciphers would refuse one that offers neither, and none of the browsers offers them.
- Revocation covers stapled answers and a local OCSP server. Chrome's and Firefox's own revocation lists come from their vendors and can't be tried offline. Chrome didn't ask the OCSP server, Firefox did, and Servo has no such request.
- Expired, revoked and not yet valid are relative to the time of the run, so the result doesn't age.
- Only Linux was tried. On macOS and Windows, rustls-platform-verifier asks the system, so certificate outcomes there can differ, revocation above all.
- The cases are the ones badssl.com is known for, made here instead of served from its source, which wasn't fetched. Client certificates, certificate pinning, small Diffie-Hellman groups and Encrypted Client Hello were left out. DHE isn't offered by any of the three, so its group size doesn't matter.
