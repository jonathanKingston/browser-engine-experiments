import json
from pathlib import Path
import socket
import ssl
import sys
import tempfile
import unittest
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_tls
from servo_score import PINS
from servo_tls import (CASES, SITES, Case, Server, check, client_hello, counts, encode, load, logged, save, settle,
                       summary)


def report(**outcomes):
    """A report where every browser passes the controls and ends each other case with one outcome."""
    return {"date": "2026-12-23", "platform": "Linux x86_64", "browsers": {name: name.title() for name in outcomes},
            "offers": {name: {"versions": ["1.3"], "ciphers": []} for name in outcomes},
            "cases": [{"group": case.group, "name": case.name, **({"control": case.expect} if case.control else {}),
                       "visits": {name: {"outcome": case.expect or outcome} for name, outcome in outcomes.items()}}
                      for case in CASES]}


class Reports(unittest.TestCase):
    def test_counts_by_how_a_browser_differs_from_chrome(self):
        data = report(servo="block", chrome="pass", firefox="load")
        cases = sum(not case.control for case in CASES)
        found = counts(data)
        self.assertEqual(found["cases"], cases)
        browsers = found["browsers"]
        self.assertEqual((browsers["chrome"]["matches"], browsers["chrome"]["weaker"]), (cases, 0))
        self.assertEqual((browsers["servo"]["matches"], browsers["servo"]["stricter"]), (0, cases))
        self.assertEqual(browsers["firefox"]["weaker"], cases)
        self.assertEqual(sum(size for _, size in browsers["servo"]["groups"].values()), cases)
        self.assertIn(f"| servo | Servo | 0 of {cases} | 0 | {cases} | 0 |", summary(data))

    def test_counts_a_crash_as_neither_weaker_nor_stricter(self):
        row = counts(report(servo="crash", chrome="block"))["browsers"]["servo"]
        self.assertEqual((row["matches"], row["weaker"], row["stricter"]), (0, 0, 0))
        self.assertGreater(row["failed"], 0)

    def test_rejects_reports_that_say_nothing(self):
        check(report(servo="block", chrome="block"))
        with self.assertRaisesRegex(ValueError, "servo and chrome"):
            check(report(servo="block"))
        with self.assertRaisesRegex(ValueError, "Missing or unknown"):
            check(report(servo="odd", chrome="block"))
        missing = report(servo="block", chrome="block")
        missing["cases"].pop()
        with self.assertRaisesRegex(ValueError, "in order"):
            check(missing)
        broken = report(servo="block", chrome="block")
        broken["cases"][0]["visits"]["chrome"]["outcome"] = "pass"
        with self.assertRaisesRegex(ValueError, "chrome ended Valid RSA certificate with pass, not load"):
            check(broken)

    def test_saves_and_loads(self):
        with tempfile.TemporaryDirectory() as temp:
            raw, saved = Path(temp, "run.json"), Path(temp, "tls.json")
            self.assertIsNone(load(saved))
            data = report(servo="block", chrome="block")
            raw.write_text(encode(data))
            self.assertEqual(json.loads(raw.read_text()), data)
            stage = PINS["patches"][-1]["name"]
            save(saved, stage, raw)
            self.assertEqual(load(saved), {"stage": stage, **data, "counts": counts(data)})
            with self.assertRaisesRegex(ValueError, "No stage"):
                save(saved, "missing", raw)

    def test_the_saved_run_has_every_case(self):
        load()


class Cases(unittest.TestCase):
    def test_every_case_has_its_own_name_and_a_known_site(self):
        self.assertEqual(len({(case.group, case.name) for case in CASES}), len(CASES))
        for case in CASES:
            self.assertEqual(case.control, bool(case.expect), case.name)
            for site, *_ in case.steps:
                self.assertIn(site, SITES)

    def test_names_outcomes(self):
        hsts = Case("HSTS", "", ())
        image = Case("Mixed content", "", (), sub="image")
        self.assertEqual(settle(hsts, {"outcome": "load", "scheme": "http"}, []), {"outcome": "http"})
        self.assertEqual(settle(hsts, {"outcome": "block", "error": "x"}, []), {"outcome": "block", "error": "x"})
        self.assertEqual(settle(image, {"outcome": "load", "scheme": "https"}, []), {"outcome": "block"})
        self.assertEqual(settle(image, {"outcome": "load", "scheme": "https"}, ["http"]), {"outcome": "http"})
        with self.assertRaisesRegex(RuntimeError, "did not load"):
            settle(image, {"outcome": "block"}, [])

    def test_names_errors(self):
        self.assertEqual(servo_tls.reason("Error Code: SEC_ERROR_X.", ""), "SEC_ERROR_X")
        self.assertEqual(servo_tls.reason("", "unknown error: net::ERR_X\n  (Session info)"), "ERR_X")
        start = "WARN  net::http_loader] network error: Error(Connect, Custom { kind: Other, error: Custom { error: "
        self.assertEqual(logged(start + "InvalidCertificate(UnknownIssuer) } })\n"),
                         "InvalidCertificate(UnknownIssuer)")
        expired = "InvalidCertificate(ExpiredContext { time: UnixTime(1), not_after: UnixTime(2) })"
        self.assertEqual(logged(f"{start}{expired} }} }})\nmore\n"), "InvalidCertificate(Expired)")
        self.assertEqual(logged("nothing"), "")


class Servers(unittest.TestCase):
    """Check with Python's own TLS client that each certificate is wrong in the way its name says."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name)
        cls.log = {"hello": [], "sub": []}
        cls.servers = {name: Server(site, cls.log) for name, site in SITES.items()}
        cls.ports = {name: server.port for name, server in cls.servers.items()}
        servo_tls.certificates(cls.folder, cls.ports["good"])
        for server in cls.servers.values():
            server.start(cls.folder)
            cls.addClassCleanup(server.socket.close)

    def connect(self, site, **options):
        context = ssl.create_default_context(cafile=self.folder / "root.pem")
        context.set_ciphers("ALL:COMPLEMENTOFALL:@SECLEVEL=" + str(options.pop("level", 0)))
        for name, value in options.items():
            setattr(context, name, value)
        with socket.create_connection(("127.0.0.1", self.ports[site]), 10) as plain:
            with context.wrap_socket(plain, server_hostname=f"{site}.tls.test") as connection:
                return connection.version(), connection.cipher()[0]

    def fails(self, site, **options):
        with self.assertRaises(ssl.SSLError) as caught:
            self.connect(site, **options)
        return getattr(caught.exception, "verify_message", None) or caught.exception.reason

    def test_certificates(self):
        for site in ("good", "ecdsa", "revoked"):
            self.connect(site)
        self.assertEqual(self.fails("expired"), "certificate has expired")
        self.assertEqual(self.fails("future"), "certificate is not yet valid")
        self.assertEqual(self.fails("selfsigned"), "self-signed certificate")
        self.assertIn("Hostname mismatch", self.fails("wronghost"))
        self.assertEqual(self.fails("untrusted"), "self-signed certificate in certificate chain")
        self.assertEqual(self.fails("incomplete"), "unable to get local issuer certificate")
        self.assertEqual(self.fails("aia"), "unable to get local issuer certificate")
        self.assertIn("invalid CA certificate", self.fails("notca"))
        self.assertIn("unsuitable certificate purpose", self.fails("clientonly"))
        self.assertEqual(self.fails("constrained"), "permitted subtree violation")
        # These are sound apart from their strength.
        for site in ("sha1", "rsa1024", "rsa512"):
            self.connect(site)
            self.assertRegex(self.fails(site, level=2), "too (weak|small)")

    def test_protocols_and_ciphers(self):
        self.assertEqual(self.connect("tls13")[0], "TLSv1.3")
        for site in ("tls12", "cbc", "cbc256", "staticrsa", "staticrsacbc", "dhe", "null"):
            self.assertEqual(self.connect(site), ("TLSv1.2", SITES[site].ciphers))
        with self.assertWarns(DeprecationWarning):
            self.assertEqual(self.connect("tls10", minimum_version=ssl.TLSVersion.TLSv1)[0], "TLSv1")
            self.assertEqual(self.connect("tls11", minimum_version=ssl.TLSVersion.TLSv1)[0], "TLSv1.1")
        self.assertIn("PROTOCOL_VERSION", self.fails("tls10", minimum_version=ssl.TLSVersion.TLSv1_2))
        self.assertIn("HANDSHAKE_FAILURE", self.fails("rc4"))

    def test_serves_both_schemes_and_logs_what_pages_fetch(self):
        port = self.ports["good"]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/?hsts=max-age%3D3600", timeout=10) as answer:
            self.assertEqual(answer.headers["Strict-Transport-Security"], "max-age=3600")
            self.assertIn(b"<title>Reached</title>", answer.read())
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/sub?run=one&kind=script", timeout=10) as answer:
            self.assertEqual(answer.headers["Content-Type"], "text/javascript")
        self.assertIn(("one", "http"), self.log["sub"])

    def test_reads_what_a_client_offers(self):
        context = ssl.create_default_context()
        context.maximum_version = ssl.TLSVersion.TLSv1_2
        context.set_ciphers("ECDHE-RSA-AES128-GCM-SHA256")
        out = ssl.MemoryBIO()
        client = context.wrap_bio(ssl.MemoryBIO(), out, server_hostname="offer.tls.test")
        with self.assertRaises(ssl.SSLWantReadError):
            client.do_handshake()
        self.assertEqual(client_hello(out.read()),
                         {"name": "offer.tls.test", "versions": [0x0303], "ciphers": [0xC02F]})
        self.assertEqual(servo_tls.names_of([0xC02F, 0x0005, 0xFEFE]),
                         ["ECDHE-RSA-AES128-GCM-SHA256", "RC4-SHA", "0xFEFE"])


if __name__ == "__main__":
    unittest.main()
