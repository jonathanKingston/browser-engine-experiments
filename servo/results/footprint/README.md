# Memory, start-up and size

[`scripts/servo_footprint.py`](../../../scripts/servo_footprint.py) made [`run.json`](run.json) on 23 December 2026. [The note](../../notes/memory-start-up-and-size.md) says what each figure counts, how to repeat the run and what it leaves out.

| | |
|---|---|
| Machine | Ubuntu 24.04.5 LTS in a cloud container, x86-64, 4 cores of an Intel Xeon at 2.10 GHz, 16 GB, no GPU |
| `servo` | `875075355` with the patches through `svgcsstransform`, from `replay_servo.py --build --optimized` with Rust 1.99.1 |
| `base` | `875075355` without patches, built the same way |
| `chrome` | Chrome for Testing 159.0.8154.112 |
| `firefox` | Firefox 162.0.2 |
| Samples | 10 loads of each page for memory and 30 starts, headless, each in a new browser with a new profile |

`start` rows are milliseconds from launch. The other rows are MB (millions of bytes).

Median, range of the middle 90% and runs needed

| | servo | base | chrome | firefox |
|---|---:|---:|---:|---:|
| start paint_ms | 116 (105–127, 23) | 114 (102–140, 12) | 224 (205–259, 11) | — |
| start frame_ms | 90 (81–104, 11) | 90 (81–113, 14) | 219 (194–261, 15) | 1,126 (1,018–1,302, 10) |
| start navigation_ms | 70 (60–81, more) | 68 (60–88, 18) | 130 (120–149, 18) | 867 (787–968, 10) |
| blank peak_mb | 206 (200–208, 1) | 197 (191–198, 1) | 388 (386–390, 1) | 500 (496–507, 1) |
| blank peak_private_mb | 72 (72–72, 1) | 71 (71–71, 1) | 177 (176–178, 1) | 334 (330–340, 1) |
| blank settled_mb | 206 (200–208, 1) | 197 (191–198, 1) | 388 (386–390, 1) | 498 (494–505, 1) |
| text peak_mb | 346 (342–349, 1) | 339 (334–349, 1) | 431 (429–436, 1) | 515 (513–524, 1) |
| text peak_private_mb | 197 (193–199, 1) | 198 (194–207, 1) | 220 (218–224, 1) | 349 (346–358, 1) |
| text settled_mb | 346 (338–349, 1) | 338 (334–349, 1) | 431 (429–434, 1) | 513 (510–520, 1) |
| images peak_mb | 470 (449–485, 1) | 468 (453–472, 1) | 457 (451–464, 1) | 518 (512–530, 1) |
| images peak_private_mb | 318 (297–332, more) | 324 (308–328, 2) | 245 (241–251, 1) | 352 (345–363, 1) |
| images settled_mb | 468 (444–485, 2) | 468 (453–472, 1) | 456 (450–463, 1) | 515 (508–518, 1) |
| script peak_mb | 335 (329–340, 1) | 326 (320–327, 1) | 489 (485–500, 1) | 569 (556–576, 1) |
| script peak_private_mb | 184 (181–188, 1) | 183 (180–185, 1) | 270 (268–282, 1) | 402 (390–410, 1) |
| script settled_mb | 335 (329–340, 1) | 326 (320–327, 1) | 487 (484–490, 1) | 565 (553–571, 1) |

Size in MB

| | servo | base | chrome | firefox |
|---|---:|---:|---:|---:|
| binary | 239.6 | 211.6 | 311.5 | 191.9 |
| stripped | 175.3 | 156.8 | 311.5 | 191.9 |
| beside | 2.3 | 2.3 | 99.3 | 155.8 |
| gzip | 75.3 | 67.4 | 175.0 | 129.8 |

0 of 280 samples failed
