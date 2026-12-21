# Focused Servo comparisons

Each row compares adjacent builds on identical URLs. The runs overlap and vary in scope. Use the [full support table](progress.md) for the Ladybird comparison. Priority counts URLs that Chrome Stable and Safari Stable both pass.

| Patch | Before | After | URLs + | URLs − | Priority + | Priority − | Subtests + | Subtests − |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [selectors](focused/selectors.json.gz) | 689 / 968 (71.18%) | 774 / 968 (79.96%) | 85 | 0 | 75 | 0 | 1,522 | 0 |
| [canvas](focused/canvas.json.gz) | 85 / 113 (75.22%) | 86 / 113 (76.11%) | 1 | 0 | 1 | 0 | 6 | 0 |
| [containment](focused/containment.json.gz) | 233 / 487 (47.84%) | 302 / 487 (62.01%) | 69 | 0 | 64 | 0 | 37 | 0 |
| [sizing](focused/sizing.json.gz) | 74 / 228 (32.46%) | 164 / 228 (71.93%) | 92 | 2 | 87 | 2 | 516 | 64 |
| [orthogonal](focused/orthogonal.json.gz) | 747 / 1,332 (56.08%) | 1,064 / 1,332 (79.88%) | 321 | 4 | 293 | 4 | 33 | 0 |
| [propagation](focused/propagation.json.gz) | 90 / 165 (54.55%) | 134 / 165 (81.21%) | 44 | 0 | 44 | 0 | 0 | 0 |
| [absolute](focused/absolute.json.gz) | 1,961 / 2,394 (81.91%) | 2,009 / 2,394 (83.92%) | 48 | 0 | 45 | 0 | 92 | 4 |
| [skipping](focused/skipping.json.gz) | 499 / 802 (62.22%) | 568 / 802 (70.82%) | 69 | 0 | 65 | 0 | 180 | 20 |
| [boxreuse](focused/boxreuse.json.gz) | 343 / 473 (72.52%) | 344 / 473 (72.73%) | 1 | 0 | 1 | 0 | 0 | 0 |
| [gridtracks](focused/gridtracks.json.gz) | 172 / 228 (75.44%) | 178 / 228 (78.07%) | 6 | 0 | 6 | 0 | 0 | 0 |
| [remembered](focused/remembered.json.gz) | 178 / 228 (78.07%) | 188 / 228 (82.46%) | 10 | 0 | 10 | 0 | 70 | 0 |
| [singleaxis](focused/singleaxis.json.gz) | 315 / 546 (57.69%) | 324 / 546 (59.34%) | 9 | 0 | 0 | 0 | 20 | 0 |
| [inlineratio](focused/inlineratio.json.gz) | 974 / 1,371 (71.04%) | 994 / 1,371 (72.50%) | 20 | 0 | 19 | 0 | 14 | 0 |
| [label](focused/label.json.gz) | 251 / 297 (84.51%) | 252 / 297 (84.85%) | 1 | 0 | 1 | 0 | 2 | 0 |
| [flowratio](focused/flowratio.json.gz) | 480 / 627 (76.56%) | 493 / 627 (78.63%) | 13 | 0 | 9 | 0 | 4 | 0 |
| [griditems](focused/griditems.json.gz) | 465 / 897 (51.84%) | 489 / 897 (54.52%) | 24 | 0 | 23 | 0 | 21 | 0 |
| [counterom](focused/counterom.json.gz) | 26 / 125 (20.80%) | 37 / 125 (29.60%) | 11 | 0 | 9 | 0 | 154 | 0 |
| [ordinals](focused/ordinals.json.gz) | 321 / 530 (60.57%) | 323 / 530 (60.94%) | 2 | 0 | 2 | 0 | 23 | 0 |
| [counters](focused/counters.json.gz) | 294 / 906 (32.45%) | 427 / 906 (47.13%) | 133 | 0 | 85 | 0 | 0 | 0 |
| [symbols](focused/symbols.json.gz) | 427 / 906 (47.13%) | 479 / 906 (52.87%) | 53 | 1 | 42 | 0 | 0 | 0 |
| [descriptors](focused/descriptors.json.gz) | 80 / 125 (64.00%) | 81 / 125 (64.80%) | 1 | 0 | 0 | 0 | 0 | 0 |
| [builtin](focused/builtin.json.gz) | 480 / 906 (52.98%) | 644 / 906 (71.08%) | 164 | 0 | 135 | 0 | 0 | 0 |
| [international](focused/international.json.gz) | 644 / 906 (71.08%) | 778 / 906 (85.87%) | 134 | 0 | 5 | 0 | 0 | 0 |
| [names](focused/names.json.gz) | 778 / 906 (85.87%) | 781 / 906 (86.20%) | 3 | 0 | 0 | 0 | 37 | 0 |
| [east](focused/east.json.gz) | 781 / 906 (86.20%) | 843 / 906 (93.05%) | 62 | 0 | 52 | 0 | 0 | 0 |
| [ethiopic](focused/ethiopic.json.gz) | 70 / 82 (85.37%) | 73 / 82 (89.02%) | 3 | 0 | 2 | 0 | 0 | 0 |
| [nko](focused/nko.json.gz) | 73 / 82 (89.02%) | 74 / 82 (90.24%) | 1 | 0 | 0 | 0 | 0 | 0 |
| [countermin](focused/countermin.json.gz) | 847 / 906 (93.49%) | 857 / 906 (94.59%) | 10 | 0 | 0 | 0 | 0 | 0 |
| [cycles](focused/cycles.json.gz) | 74 / 82 (90.24%) | 75 / 82 (91.46%) | 1 | 0 | 1 | 0 | 0 | 0 |
| [disclosure](focused/disclosure.json.gz) | 75 / 83 (90.36%) | 76 / 83 (91.57%) | 1 | 0 | 1 | 0 | 0 | 0 |
| [treescope](focused/treescope.json.gz) | 76 / 82 (92.68%) | 78 / 82 (95.12%) | 2 | 0 | 0 | 0 | 0 | 0 |
| [querycontain](focused/querycontain.json.gz) | 124 / 277 (44.77%) | 126 / 277 (45.49%) | 2 | 0 | 2 | 0 | 5 | 0 |
| [querysafe](focused/querysafe.json.gz) | 95 / 338 (28.11%) | 163 / 338 (48.22%) | 68 | 0 | 61 | 0 | 373 | 3 |
| [stylequery](focused/stylequery.json.gz) | 22 / 71 (30.99%) | 52 / 71 (73.24%) | 30 | 0 | 23 | 0 | 207 | 0 |
| [queryunits](focused/queryunits.json.gz) | 3 / 27 (11.11%) | 23 / 27 (85.19%) | 20 | 0 | 19 | 0 | 53 | 0 |
| [depth](focused/depth.json.gz) | 39 / 53 (73.58%) | 40 / 53 (75.47%) | 1 | 0 | 1 | 0 | 1 | 0 |
| [cyclicpadding](focused/cyclicpadding.json.gz) | 40 / 53 (75.47%) | 41 / 53 (77.36%) | 1 | 0 | 0 | 0 | 3 | 0 |
| [blockstretch](focused/blockstretch.json.gz) | 41 / 60 (68.33%) | 41 / 60 (68.33%) | 0 | 0 | 0 | 0 | 16 | 0 |
| [selfaxis](focused/selfaxis.json.gz) | 90 / 153 (58.82%) | 118 / 153 (77.12%) | 28 | 0 | 12 | 0 | 64 | 0 |
| [imgsizes](focused/imgsizes.json.gz) | 9 / 29 (31.03%) | 10 / 29 (34.48%) | 1 | 0 | 1 | 0 | 15 | 0 |
| [gridareas](focused/gridareas.json.gz) | 47 / 62 (75.81%) | 51 / 62 (82.26%) | 4 | 0 | 4 | 0 | 0 | 0 |
| [orthogrid](focused/orthogrid.json.gz) | 75 / 133 (56.39%) | 77 / 133 (57.89%) | 2 | 0 | 0 | 0 | 0 | 0 |
