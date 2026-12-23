"""Save the reftest screenshots in a wptrunner raw log and count the pixels that differ."""
import argparse
import base64
import json
from pathlib import Path
import re
import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def decode(png):
    """Read an 8-bit RGB or RGBA PNG without interlacing, as WebDriver screenshots are.

    Returns the width, the height and one bytes object of RGB values per row.
    """
    if png[:8] != SIGNATURE:
        raise ValueError("Not a PNG file")
    position, header, data = 8, None, b""
    while position < len(png):
        length, kind = struct.unpack(">I4s", png[position:position + 8])
        body = png[position + 8:position + 8 + length]
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            data += body
        position += length + 12
    if not header or header[2] != 8 or header[3] not in (2, 6) or header[6]:
        raise ValueError("Expected an 8-bit RGB or RGBA PNG without interlacing")
    width, height = header[:2]
    step = 3 if header[3] == 2 else 4
    stride = width * step
    raw = zlib.decompress(data)
    if len(raw) != height * (stride + 1):
        raise ValueError("Unexpected amount of PNG data")
    rows, above = [], bytes(stride)
    for start in range(0, len(raw), stride + 1):
        kind, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        if kind == 2:
            line = bytearray((value + up) & 255 for value, up in zip(line, above))
        elif kind in (1, 3, 4):
            for i in range(stride):
                left = line[i - step] if i >= step else 0
                up = above[i]
                if kind == 1:
                    predicted = left
                elif kind == 3:
                    predicted = (left + up) // 2
                else:
                    corner = above[i - step] if i >= step else 0
                    estimate = left + up - corner
                    distances = abs(estimate - left), abs(estimate - up), abs(estimate - corner)
                    predicted = (left, up, corner)[distances.index(min(distances))]
                line[i] = (line[i] + predicted) & 255
        elif kind:
            raise ValueError(f"Unknown PNG filter {kind}")
        above = bytes(line)
        rows.append(above if step == 3 else bytes(
            value for i, value in enumerate(above) if i % 4 != 3))
    return width, height, rows


def encode(width, height, rows):
    """Write rows of RGB bytes as a PNG file."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    raw = b"".join(b"\0" + bytes(row) for row in rows)
    return (SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def compare(test, reference):
    """Count the pixels that differ, the largest difference in one channel and their bounding box.

    The first two are the numbers of a WPT fuzzy tolerance. Also returns the reference
    faded to grey with each differing pixel in red.
    """
    width, height, rows = test
    if (width, height) != reference[:2]:
        raise ValueError("The screenshots have different sizes")
    count = largest = 0
    left, top, right, bottom = width, height, -1, -1
    picture = []
    for y, (ours, theirs) in enumerate(zip(rows, reference[2])):
        faded = bytearray()
        for x in range(width):
            a, b = ours[3 * x:3 * x + 3], theirs[3 * x:3 * x + 3]
            if a == b:
                faded += bytes([(sum(b) // 3 + 2 * 255) // 3]) * 3
                continue
            count += 1
            largest = max(largest, *(abs(p - q) for p, q in zip(a, b)))
            left, top, right, bottom = min(left, x), min(top, y), max(right, x), max(bottom, y)
            faded += b"\xff\0\0"
        picture.append(faded)
    box = [left, top, right, bottom] if count else None
    return {"pixels": count, "of": width * height, "largest": largest, "box": box}, picture


def screenshots(raw_log):
    """Yield each reftest result that kept its screenshots: the test, its status and the PNG files."""
    with open(raw_log) as lines:
        for line in lines:
            row = json.loads(line)
            if row.get("action") != "test_end":
                continue
            items = [item for item in row.get("extra", {}).get("reftest_screenshots", [])
                     if isinstance(item, dict)]
            if len(items) == 2:
                yield row["test"], row["status"], [
                    (item["url"], base64.b64decode(item["screenshot"])) for item in items]


def save(raw_log, out):
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for test, status, pngs in screenshots(raw_log):
        name = re.sub(r"[^A-Za-z0-9._-]", "_", test.strip("/"))
        files = [out / f"{name}.{kind}.png" for kind in ("test", "reference", "difference")]
        for path, (_, png) in zip(files, pngs):
            path.write_bytes(png)
        decoded = [decode(png) for _, png in pngs]
        summary, picture = compare(*decoded)
        files[2].write_bytes(encode(decoded[0][0], decoded[0][1], picture))
        results.append({"test": test, "status": status, "reference": pngs[1][0], **summary})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_log", type=Path, help="file written by servo_wpt.py --raw-log")
    parser.add_argument("--out", type=Path, required=True, help="directory for the PNG files")
    args = parser.parse_args()
    try:
        results = save(args.raw_log, args.out)
    except (KeyError, TypeError, ValueError, OSError, zlib.error) as exc:
        parser.exit(1, f"Could not read the screenshots. {exc}\n")
    for row in results:
        print(json.dumps(row))
    if not results:
        print("No reftest kept its screenshots. wptrunner keeps them only for an unexpected result.")


if __name__ == "__main__":
    main()
