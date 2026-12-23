import base64
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_pictures import SIGNATURE, compare, decode, encode, save


def png(width, rows, filters, step=3, depth=8, interlace=0):
    """Encode rows of RGB or RGBA bytes, filtering each row as asked."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    raw, above = b"", bytes(width * step)
    for row, kind in zip(rows, filters):
        line = bytearray()
        for i, value in enumerate(row):
            left = row[i - step] if i >= step else 0
            corner = above[i - step] if i >= step else 0
            paeth = min((left, above[i], corner), key=lambda v: abs(left + above[i] - corner - v))
            predicted = (0, left, above[i], (left + above[i]) // 2, paeth)[kind]
            line.append((value - predicted) & 255)
        raw += bytes([kind]) + line
        above = row
    header = struct.pack(">IIBBBBB", width, len(rows), depth, 2 if step == 3 else 6, 0, 0, interlace)
    # Two IDAT chunks, as a larger file has.
    data = zlib.compress(raw)
    return (SIGNATURE + chunk(b"IHDR", header) + chunk(b"IDAT", data[:5]) +
            chunk(b"IDAT", data[5:]) + chunk(b"IEND", b""))


class PictureTests(unittest.TestCase):
    rows = [bytes((x * 37 + y * 91 + c * 53) % 256 for x in range(4) for c in range(3))
            for y in range(5)]

    def test_every_row_filter_decodes(self):
        self.assertEqual(decode(png(4, self.rows, range(5))), (4, 5, self.rows))
        self.assertEqual(decode(encode(4, 5, self.rows)), (4, 5, self.rows))

    def test_alpha_is_dropped(self):
        rows = [bytes(v for x in range(4) for v in (*row[3 * x:3 * x + 3], 200 + x)) for row in self.rows]
        self.assertEqual(decode(png(4, rows, [4, 3, 2, 1, 0], step=4)), (4, 5, self.rows))

    def test_other_formats_are_refused(self):
        for options in ({"depth": 16}, {"interlace": 1}):
            with self.assertRaisesRegex(ValueError, "8-bit"):
                decode(png(4, self.rows, [0] * 5, **options))
        with self.assertRaisesRegex(ValueError, "Not a PNG"):
            decode(b"GIF89a")

    def test_differences_are_counted_and_located(self):
        changed = [bytearray(row) for row in self.rows]
        changed[1][3 * 2 + 1] ^= 2  # One channel of (2, 1).
        changed[3][3 * 1:3 * 1 + 3] = bytes(255 - v for v in changed[3][3:6])  # All of (1, 3).
        largest = max(abs(255 - 2 * v) for v in self.rows[3][3:6])
        summary, picture = compare((4, 5, changed), (4, 5, self.rows))
        self.assertEqual(summary, {"pixels": 2, "of": 20, "largest": largest, "box": [1, 1, 2, 3]})
        self.assertEqual([y for y, row in enumerate(picture) if b"\xff\0\0" in row], [1, 3])
        same, _ = compare((4, 5, self.rows), (4, 5, self.rows))
        self.assertEqual(same, {"pixels": 0, "of": 20, "largest": 0, "box": None})
        with self.assertRaisesRegex(ValueError, "sizes"):
            compare((4, 4, self.rows[:4]), (4, 5, self.rows))

    def test_a_raw_log_gives_three_pictures_for_each_reftest(self):
        changed = [bytearray(row) for row in self.rows]
        changed[4][0] = (changed[4][0] + 1) % 256
        shots = [{"url": url, "hash": "", "screenshot": base64.b64encode(data).decode()}
                 for url, data in (("/a/test.html?x=1", png(4, changed, [1] * 5)),
                                   ("/a/ref.html", png(4, self.rows, [4] * 5)))]
        log = [{"action": "test_start", "test": "/a/test.html?x=1"},
               {"action": "test_end", "test": "/a/test.html?x=1", "status": "FAIL",
                "extra": {"reftest_screenshots": [shots[0], "==", shots[1]]}},
               {"action": "test_end", "test": "/a/passed.html", "status": "PASS"}]
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.log"
            raw.write_text("".join(json.dumps(row) + "\n" for row in log))
            out = Path(directory) / "pictures"
            self.assertEqual(save(raw, out), [{
                "test": "/a/test.html?x=1", "status": "FAIL", "reference": "/a/ref.html",
                "pixels": 1, "of": 20, "largest": 1, "box": [0, 4, 0, 4]}])
            names = [f"a_test.html_x_1.{kind}.png" for kind in ("difference", "reference", "test")]
            self.assertEqual(sorted(path.name for path in out.iterdir()), names)
            self.assertEqual(decode((out / names[2]).read_bytes())[2], [bytes(row) for row in changed])
            self.assertEqual(decode((out / names[0]).read_bytes())[2][4][:3], b"\xff\0\0")


if __name__ == "__main__":
    unittest.main()
