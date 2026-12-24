from http.server import ThreadingHTTPServer
import importlib.util
from pathlib import Path
import re
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

PATH = Path(__file__).resolve().parents[1] / "servo/bench/seven.py"
SPEC = importlib.util.spec_from_file_location("seven", PATH)
seven = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seven)


class SevenTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), seven.Pages)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path):
        with urlopen(f"http://127.0.0.1:{self.server.server_address[1]}/{path}") as response:
            return response.headers["Content-Type"], response.read()

    def test_every_path_the_page_requests_is_served_with_its_type(self):
        page = seven.PAGE.read_text()
        paths = re.search(r"const paths = \[(.*?)\];", page)[1].replace('"', "").split(", ")
        self.assertEqual(set(paths), set(seven.resources()))
        self.assertEqual(self.get("xhtml.2"), (
            "text/xml", b"<html xmlns='http://www.w3.org/1999/xhtml'><body><strong/>Invalid</strong></body></html>"))
        self.assertEqual(self.get("svg.xml")[0], "image/svg+xml")
        # One byte for each character, as in the Blob variant, so this is not valid UTF-8.
        self.assertEqual(self.get("empty.xml"), ("application/xml;charset=utf-8", b"<root><bad>\xe9</bad><after/></root>"))
        self.assertEqual(self.get("seven.html?http"), ("text/html; charset=utf-8", seven.PAGE.read_bytes()))
        with self.assertRaises(HTTPError):
            self.get("missing.xml")


if __name__ == "__main__":
    unittest.main()
