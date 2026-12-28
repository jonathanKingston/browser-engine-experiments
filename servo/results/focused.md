# Focused Servo comparisons

Each row compares two builds on identical URLs. Ranges cover all patches from the first named stage through the last. Only the combined change was measured for a range. The runs overlap and vary in scope. Use the [full support table](progress.md) for the browser comparison. Priority counts URLs that Chrome Stable and Safari Stable both pass. A page leaving CRASH can still fail or time out. New TIMEOUT and New ERROR count pages that end that way after and did not before, which the URL columns show only when the page passed before.

Pairs through `svgroot` were measured on `eeea6a9254`. Later pairs through `collectionattributes` use `d7997db411`. Later pairs through `topanchormode` use `875075355c`. Current replay uses `158dd1a988`. See the [separate upstream comparison](progress.md#focused-rebase-comparison).

| Patch or batch | Before | After | URLs + | URLs − | Priority + | Priority − | Subtests + | Subtests − | Left CRASH | New CRASH | New TIMEOUT | New ERROR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [selectors](focused/selectors.json.gz) | 689 / 968 (71.18%) | 774 / 968 (79.96%) | 85 | 0 | 75 | 0 | 1,522 | 0 | 0 | 0 | 0 | 0 |
| [canvas](focused/canvas.json.gz) | 85 / 113 (75.22%) | 86 / 113 (76.11%) | 1 | 0 | 1 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [containment](focused/containment.json.gz) | 233 / 487 (47.84%) | 302 / 487 (62.01%) | 69 | 0 | 64 | 0 | 37 | 0 | 0 | 0 | 0 | 0 |
| [sizing](focused/sizing.json.gz) | 74 / 228 (32.46%) | 164 / 228 (71.93%) | 92 | 2 | 87 | 2 | 516 | 64 | 0 | 0 | 0 | 0 |
| [orthogonal](focused/orthogonal.json.gz) | 747 / 1,332 (56.08%) | 1,064 / 1,332 (79.88%) | 321 | 4 | 293 | 4 | 33 | 0 | 0 | 0 | 0 | 0 |
| [propagation](focused/propagation.json.gz) | 90 / 165 (54.55%) | 134 / 165 (81.21%) | 44 | 0 | 44 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [absolute](focused/absolute.json.gz) | 1,961 / 2,394 (81.91%) | 2,009 / 2,394 (83.92%) | 48 | 0 | 45 | 0 | 92 | 4 | 0 | 0 | 0 | 0 |
| [skipping](focused/skipping.json.gz) | 499 / 802 (62.22%) | 568 / 802 (70.82%) | 69 | 0 | 65 | 0 | 180 | 20 | 0 | 0 | 0 | 0 |
| [boxreuse](focused/boxreuse.json.gz) | 343 / 473 (72.52%) | 344 / 473 (72.73%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gridtracks](focused/gridtracks.json.gz) | 172 / 228 (75.44%) | 178 / 228 (78.07%) | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [remembered](focused/remembered.json.gz) | 178 / 228 (78.07%) | 188 / 228 (82.46%) | 10 | 0 | 10 | 0 | 70 | 0 | 0 | 0 | 0 | 0 |
| [singleaxis](focused/singleaxis.json.gz) | 315 / 546 (57.69%) | 324 / 546 (59.34%) | 9 | 0 | 0 | 0 | 20 | 0 | 0 | 0 | 0 | 0 |
| [inlineratio](focused/inlineratio.json.gz) | 974 / 1,371 (71.04%) | 994 / 1,371 (72.50%) | 20 | 0 | 19 | 0 | 14 | 0 | 0 | 0 | 0 | 0 |
| [label](focused/label.json.gz) | 251 / 297 (84.51%) | 252 / 297 (84.85%) | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [flowratio](focused/flowratio.json.gz) | 480 / 627 (76.56%) | 493 / 627 (78.63%) | 13 | 0 | 9 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [griditems](focused/griditems.json.gz) | 465 / 897 (51.84%) | 489 / 897 (54.52%) | 24 | 0 | 23 | 0 | 21 | 0 | 0 | 0 | 0 | 0 |
| [counterom](focused/counterom.json.gz) | 26 / 125 (20.80%) | 37 / 125 (29.60%) | 11 | 0 | 9 | 0 | 154 | 0 | 0 | 0 | 0 | 0 |
| [ordinals](focused/ordinals.json.gz) | 321 / 530 (60.57%) | 323 / 530 (60.94%) | 2 | 0 | 2 | 0 | 23 | 0 | 0 | 0 | 0 | 0 |
| [counters](focused/counters.json.gz) | 294 / 906 (32.45%) | 427 / 906 (47.13%) | 133 | 0 | 85 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [symbols](focused/symbols.json.gz) | 427 / 906 (47.13%) | 479 / 906 (52.87%) | 53 | 1 | 42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [descriptors](focused/descriptors.json.gz) | 80 / 125 (64.00%) | 81 / 125 (64.80%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [builtin](focused/builtin.json.gz) | 480 / 906 (52.98%) | 644 / 906 (71.08%) | 164 | 0 | 135 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [international](focused/international.json.gz) | 644 / 906 (71.08%) | 778 / 906 (85.87%) | 134 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [names](focused/names.json.gz) | 778 / 906 (85.87%) | 781 / 906 (86.20%) | 3 | 0 | 0 | 0 | 37 | 0 | 0 | 0 | 0 | 0 |
| [east](focused/east.json.gz) | 781 / 906 (86.20%) | 843 / 906 (93.05%) | 62 | 0 | 52 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [ethiopic](focused/ethiopic.json.gz) | 70 / 82 (85.37%) | 73 / 82 (89.02%) | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [nko](focused/nko.json.gz) | 73 / 82 (89.02%) | 74 / 82 (90.24%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [countermin](focused/countermin.json.gz) | 847 / 906 (93.49%) | 857 / 906 (94.59%) | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [cycles](focused/cycles.json.gz) | 74 / 82 (90.24%) | 75 / 82 (91.46%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [disclosure](focused/disclosure.json.gz) | 75 / 83 (90.36%) | 76 / 83 (91.57%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [treescope](focused/treescope.json.gz) | 76 / 82 (92.68%) | 78 / 82 (95.12%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [querycontain](focused/querycontain.json.gz) | 124 / 277 (44.77%) | 126 / 277 (45.49%) | 2 | 0 | 2 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [querysafe](focused/querysafe.json.gz) | 95 / 338 (28.11%) | 163 / 338 (48.22%) | 68 | 0 | 61 | 0 | 373 | 3 | 0 | 0 | 0 | 0 |
| [stylequery](focused/stylequery.json.gz) | 22 / 71 (30.99%) | 52 / 71 (73.24%) | 30 | 0 | 23 | 0 | 207 | 0 | 0 | 0 | 0 | 0 |
| [queryunits](focused/queryunits.json.gz) | 3 / 27 (11.11%) | 23 / 27 (85.19%) | 20 | 0 | 19 | 0 | 53 | 0 | 0 | 0 | 0 | 0 |
| [depth](focused/depth.json.gz) | 39 / 53 (73.58%) | 40 / 53 (75.47%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [cyclicpadding](focused/cyclicpadding.json.gz) | 40 / 53 (75.47%) | 41 / 53 (77.36%) | 1 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [blockstretch](focused/blockstretch.json.gz) | 41 / 60 (68.33%) | 41 / 60 (68.33%) | 0 | 0 | 0 | 0 | 16 | 0 | 0 | 0 | 0 | 0 |
| [selfaxis](focused/selfaxis.json.gz) | 90 / 153 (58.82%) | 118 / 153 (77.12%) | 28 | 0 | 12 | 0 | 64 | 0 | 0 | 0 | 0 | 0 |
| [imgsizes](focused/imgsizes.json.gz) | 9 / 29 (31.03%) | 10 / 29 (34.48%) | 1 | 0 | 1 | 0 | 15 | 0 | 0 | 0 | 0 | 0 |
| [gridareas](focused/gridareas.json.gz) | 47 / 62 (75.81%) | 51 / 62 (82.26%) | 4 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [orthogrid](focused/orthogrid.json.gz) | 75 / 133 (56.39%) | 77 / 133 (57.89%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [logicalgrids](focused/logicalgrids.json.gz) | 183 / 532 (34.40%) | 269 / 532 (50.56%) | 88 | 2 | 85 | 2 | 658 | 0 | 0 | 0 | 0 | 0 |
| [gridself](focused/gridself.json.gz) | 385 / 517 (74.47%) | 393 / 517 (76.02%) | 8 | 0 | 8 | 0 | 87 | 0 | 0 | 0 | 0 | 0 |
| [gridintrinsic](focused/gridintrinsic.json.gz) | 179 / 470 (38.09%) | 183 / 470 (38.94%) | 4 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [lanes](focused/lanes.json.gz) | 166 / 1,090 (15.23%) | 584 / 1,090 (53.58%) | 458 | 40 | 1 | 14 | 631 | 0 | 0 | 0 | 0 | 0 |
| [lanetracks](focused/lanetracks.json.gz) | 161 / 331 (48.64%) | 183 / 331 (55.29%) | 23 | 1 | 0 | 0 | 306 | 1 | 0 | 0 | 0 | 0 |
| [autorepeat](focused/autorepeat.json.gz) | 147 / 281 (52.31%) | 247 / 281 (87.90%) | 100 | 0 | 0 | 0 | 137 | 0 | 0 | 0 | 0 | 0 |
| [lanesdir](focused/lanesdir.json.gz) | 18 / 123 (14.63%) | 22 / 123 (17.89%) | 4 | 0 | 0 | 0 | 23 | 0 | 0 | 0 | 0 | 0 |
| [lanepack](focused/lanepack.json.gz) | 104 / 140 (74.29%) | 109 / 140 (77.86%) | 5 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [revtrack](focused/revtrack.json.gz) | 114 / 196 (58.16%) | 140 / 196 (71.43%) | 26 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [revfill](focused/revfill.json.gz) | 175 / 290 (60.34%) | 244 / 290 (84.14%) | 69 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [flowedges](focused/flowedges.json.gz) | 944 / 1,251 (75.46%) | 965 / 1,251 (77.14%) | 21 | 0 | 2 | 0 | 61 | 0 | 0 | 0 | 0 | 0 |
| [inlinebasis](focused/inlinebasis.json.gz) | 531 / 608 (87.34%) | 534 / 608 (87.83%) | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [orthorepeat](focused/orthorepeat.json.gz) | 700 / 910 (76.92%) | 701 / 910 (77.03%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [subpref](focused/subpref.json.gz) | 294 / 552 (53.26%) | 295 / 552 (53.44%) | 10 | 9 | 9 | 7 | 92 | 2 | 0 | 0 | 0 | 0 |
| [subtracks](focused/subtracks.json.gz) | 230 / 476 (48.32%) | 213 / 476 (44.75%) | 28 | 45 | 6 | 12 | 9 | 27 | 0 | 0 | 0 | 0 |
| [subnames](focused/subnames.json.gz) | 213 / 476 (44.75%) | 223 / 476 (46.85%) | 10 | 0 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [subclamp](focused/subclamp.json.gz) | 223 / 476 (46.85%) | 231 / 476 (48.53%) | 11 | 3 | 4 | 2 | 1 | 1 | 0 | 0 | 0 | 0 |
| [subcssom](focused/subcssom.json.gz) | 231 / 476 (48.53%) | 240 / 476 (50.42%) | 10 | 1 | 3 | 1 | 82 | 1 | 0 | 0 | 0 | 0 |
| [subedges](focused/subedges.json.gz) | 240 / 476 (50.42%) | 256 / 476 (53.78%) | 16 | 0 | 12 | 0 | 29 | 0 | 0 | 0 | 0 | 0 |
| [substretch](focused/substretch.json.gz) | 256 / 476 (53.78%) | 261 / 476 (54.83%) | 5 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [sublanes](focused/sublanes.json.gz) | 261 / 476 (54.83%) | 269 / 476 (56.51%) | 20 | 12 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [subrows](focused/subrows.json.gz) | 269 / 476 (56.51%) | 300 / 476 (63.03%) | 34 | 3 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [submeasure](focused/submeasure.json.gz) | 300 / 476 (63.03%) | 318 / 476 (66.81%) | 22 | 4 | 5 | 3 | 3 | 3 | 0 | 0 | 0 | 0 |
| [subfixed](focused/subfixed.json.gz) | 318 / 476 (66.81%) | 335 / 476 (70.38%) | 17 | 0 | 7 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [subcontain](focused/subcontain.json.gz) | 39 / 53 (73.58%) | 44 / 53 (83.02%) | 5 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [subcontrib](focused/subcontrib.json.gz) | 340 / 476 (71.43%) | 366 / 476 (76.89%) | 29 | 3 | 17 | 0 | 23 | 0 | 0 | 0 | 0 | 0 |
| [subreuse](focused/subreuse.json.gz) | 366 / 476 (76.89%) | 367 / 476 (77.10%) | 1 | 0 | 1 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [suboverflow](focused/suboverflow.json.gz) | 367 / 476 (77.10%) | 368 / 476 (77.31%) | 2 | 1 | 2 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| [subempty](focused/subempty.json.gz) | 368 / 476 (77.31%) | 370 / 476 (77.73%) | 3 | 1 | 2 | 1 | 2 | 1 | 0 | 0 | 0 | 0 |
| [gridinputs](focused/gridinputs.json.gz) | 2,812 / 3,384 (83.10%) | 2,810 / 3,384 (83.04%) | 0 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shapepref](focused/shapepref.json.gz) | 56 / 399 (14.04%) | 139 / 399 (34.84%) | 83 | 0 | 77 | 0 | 5,358 | 0 | 0 | 0 | 0 | 0 |
| [shapebox](focused/shapebox.json.gz) | 139 / 399 (34.84%) | 157 / 399 (39.35%) | 18 | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shapeinset](focused/shapeinset.json.gz) | 157 / 399 (39.35%) | 167 / 399 (41.85%) | 12 | 2 | 11 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shapegeom](focused/shapegeom.json.gz) | 165 / 420 (39.29%) | 165 / 420 (39.29%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shapecurve](focused/shapecurve.json.gz) | 167 / 399 (41.85%) | 214 / 399 (53.63%) | 49 | 2 | 49 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shaperound](focused/shaperound.json.gz) | 214 / 399 (53.63%) | 249 / 399 (62.41%) | 36 | 1 | 36 | 1 | 4 | 0 | 0 | 0 | 0 | 0 |
| [shapemargin](focused/shapemargin.json.gz) | 249 / 399 (62.41%) | 281 / 399 (70.43%) | 32 | 0 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shapepoly](focused/shapepoly.json.gz) | 281 / 399 (70.43%) | 293 / 399 (73.43%) | 12 | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [polymargin](focused/polymargin.json.gz) | 21 / 47 (44.68%) | 26 / 47 (55.32%) | 6 | 1 | 6 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| [shaperetry](focused/shaperetry.json.gz) | 178 / 211 (84.36%) | 183 / 211 (86.73%) | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gradmask](focused/gradmask.json.gz) | 23 / 48 (47.92%) | 39 / 48 (81.25%) | 16 | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gradcircle](focused/gradcircle.json.gz) | 39 / 48 (81.25%) | 43 / 48 (89.58%) | 4 | 0 | 4 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [halfshape](focused/halfshape.json.gz) | 52 / 69 (75.36%) | 64 / 69 (92.75%) | 12 | 0 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [contours](focused/contours.json.gz) | 329 / 399 (82.46%) | 330 / 399 (82.71%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shapecommands](focused/shapecommands.json.gz) | 44 / 81 (54.32%) | 49 / 81 (60.49%) | 5 | 0 | 2 | 0 | 138 | 0 | 0 | 0 | 0 | 0 |
| [floatpath](focused/floatpath.json.gz) | 49 / 81 (60.49%) | 58 / 81 (71.60%) | 9 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [linezero](focused/linezero.json.gz) | 551 / 624 (88.30%) | 552 / 624 (88.46%) | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [queryrand](focused/queryrand.json.gz) | 63 / 99 (63.64%) | 63 / 99 (63.64%) | 0 | 0 | 0 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| [floatfast](focused/floatfast.json.gz) | 552 / 624 (88.46%) | 552 / 624 (88.46%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [anchorprops](focused/anchorprops.json.gz) | 82 / 564 (14.54%) | 116 / 564 (20.57%) | 35 | 1 | 32 | 1 | 9,194 | 17 | 0 | 0 | 0 | 0 |
| [attrrand](focused/attrrand.json.gz) | 64 / 99 (64.65%) | 65 / 99 (65.66%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [anchorflow](focused/anchorflow.json.gz) | 116 / 564 (20.57%) | 144 / 564 (25.53%) | 32 | 4 | 28 | 4 | 1,454 | 6 | 0 | 0 | 1 | 0 |
| [anchorabs](focused/anchorabs.json.gz) | 144 / 564 (25.53%) | 149 / 564 (26.42%) | 10 | 5 | 9 | 5 | 32 | 3 | 0 | 0 | 0 | 0 |
| [anchorshadow](focused/anchorshadow.json.gz) | 23 / 81 (28.40%) | 25 / 81 (30.86%) | 3 | 1 | 3 | 0 | 4 | 1 | 0 | 0 | 0 | 0 |
| [anchorbound](focused/anchorbound.json.gz) | 25 / 81 (30.86%) | 30 / 81 (37.04%) | 5 | 0 | 5 | 0 | 20 | 0 | 0 | 0 | 0 | 0 |
| [anchortrees](focused/anchortrees.json.gz) | 30 / 81 (37.04%) | 30 / 81 (37.04%) | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| [anchorlength](focused/anchorlength.json.gz) | 16 / 59 (27.12%) | 16 / 59 (27.12%) | 0 | 0 | 0 | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [anchordim](focused/anchordim.json.gz) | 16 / 59 (27.12%) | 22 / 59 (37.29%) | 6 | 0 | 6 | 0 | 53 | 0 | 0 | 0 | 0 | 0 |
| [anchorarea](focused/anchorarea.json.gz) | 26 / 130 (20.00%) | 47 / 130 (36.15%) | 23 | 2 | 21 | 2 | 201 | 7 | 0 | 0 | 0 | 0 |
| [anchorcenter](focused/anchorcenter.json.gz) | 47 / 130 (36.15%) | 63 / 130 (48.46%) | 17 | 1 | 17 | 1 | 18 | 0 | 0 | 0 | 0 | 0 |
| [inflowcenter](focused/inflowcenter.json.gz) | 63 / 130 (48.46%) | 64 / 130 (49.23%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [areatry](focused/areatry.json.gz) | 62 / 186 (33.33%) | 64 / 186 (34.41%) | 2 | 0 | 2 | 0 | 13 | 0 | 0 | 0 | 0 | 0 |
| [tryrule](focused/tryrule.json.gz) | 64 / 186 (34.41%) | 83 / 186 (44.62%) | 22 | 3 | 22 | 2 | 282 | 26 | 0 | 0 | 0 | 0 |
| [tryorder](focused/tryorder.json.gz) | 83 / 186 (44.62%) | 87 / 186 (46.77%) | 4 | 0 | 3 | 0 | 27 | 0 | 0 | 0 | 0 | 0 |
| [anchorlayer](focused/anchorlayer.json.gz) | 70 / 130 (53.85%) | 73 / 130 (56.15%) | 3 | 0 | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [anchorfunc](focused/anchorfunc.json.gz) | 37 / 72 (51.39%) | 40 / 72 (55.56%) | 3 | 0 | 3 | 0 | 10 | 0 | 0 | 0 | 0 | 0 |
| [anchorcssom](focused/anchorcssom.json.gz) | 40 / 72 (55.56%) | 40 / 72 (55.56%) | 0 | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [anchorfast](focused/anchorfast.json.gz) | 115 / 206 (55.83%) | 115 / 206 (55.83%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [trydirty](focused/trydirty.json.gz) | 49 / 85 (57.65%) | 51 / 85 (60.00%) | 2 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [anchorscroll](focused/anchorscroll.json.gz) | 52 / 173 (30.06%) | 60 / 173 (34.68%) | 8 | 0 | 8 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [anchorfocus](focused/anchorfocus.json.gz) | 59 / 102 (57.84%) | 65 / 102 (63.73%) | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [trybounds](focused/trybounds.json.gz) | 104 / 186 (55.91%) | 105 / 186 (56.45%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [columnfill](focused/columnfill.json.gz) | 25 / 62 (40.32%) | 27 / 62 (43.55%) | 2 | 0 | 0 | 0 | 41 | 0 | 0 | 0 | 0 | 0 |
| [columnbreak](focused/columnbreak.json.gz) | 36 / 75 (48.00%) | 44 / 75 (58.67%) | 8 | 0 | 1 | 0 | 169 | 0 | 0 | 0 | 0 | 0 |
| [linebreaks](focused/linebreaks.json.gz) | 44 / 75 (58.67%) | 48 / 75 (64.00%) | 4 | 0 | 4 | 0 | 208 | 0 | 0 | 0 | 0 | 0 |
| [columnwidth](focused/columnwidth.json.gz) | 51 / 183 (27.87%) | 53 / 183 (28.96%) | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnlines](focused/columnlines.json.gz) | 89 / 223 (39.91%) | 99 / 223 (44.39%) | 19 | 9 | 16 | 4 | 12 | 0 | 0 | 0 | 0 | 0 |
| [columnseq](focused/columnseq.json.gz) | 37 / 75 (49.33%) | 40 / 75 (53.33%) | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnfloats](focused/columnfloats.json.gz) | 40 / 90 (44.44%) | 42 / 90 (46.67%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnblocks](focused/columnblocks.json.gz) | 85 / 353 (24.08%) | 116 / 353 (32.86%) | 35 | 4 | 19 | 1 | 2 | 0 | 0 | 0 | 0 | 0 |
| [columnintrinsic](focused/columnintrinsic.json.gz) | 70 / 113 (61.95%) | 72 / 113 (63.72%) | 5 | 3 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnspan](focused/columnspan.json.gz) | 110 / 194 (56.70%) | 116 / 194 (59.79%) | 7 | 1 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnrows](focused/columnrows.json.gz) | 116 / 194 (59.79%) | 120 / 194 (61.86%) | 6 | 2 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnscope](focused/columnscope.json.gz) | 41 / 65 (63.08%) | 42 / 65 (64.62%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnsplit](focused/columnsplit.json.gz) | 133 / 392 (33.93%) | 139 / 392 (35.46%) | 8 | 2 | 4 | 0 | 1 | 2 | 0 | 0 | 0 | 0 |
| [columnanchors](focused/columnanchors.json.gz) | 36 / 78 (46.15%) | 39 / 78 (50.00%) | 3 | 0 | 3 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [columnposition](focused/columnposition.json.gz) | 123 / 320 (38.44%) | 126 / 320 (39.38%) | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnmarker](focused/columnmarker.json.gz) | 19 / 36 (52.78%) | 21 / 36 (58.33%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [ruleprops](focused/ruleprops.json.gz) | 16 / 116 (13.79%) | 23 / 116 (19.83%) | 7 | 0 | 7 | 0 | 271 | 0 | 0 | 0 | 0 | 0 |
| [columnpaint](focused/columnpaint.json.gz) | 23 / 116 (19.83%) | 51 / 116 (43.97%) | 28 | 0 | 25 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [ruleserialize](focused/ruleserialize.json.gz) | 51 / 116 (43.97%) | 53 / 116 (45.69%) | 2 | 0 | 1 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| [columninside](focused/columninside.json.gz) | 91 / 155 (58.71%) | 93 / 155 (60.00%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnheight](focused/columnheight.json.gz) | 22 / 119 (18.49%) | 26 / 119 (21.85%) | 4 | 0 | 0 | 0 | 208 | 0 | 0 | 0 | 0 | 0 |
| [columnwrap](focused/columnwrap.json.gz) | 26 / 119 (21.85%) | 38 / 119 (31.93%) | 12 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnlimit](focused/columnlimit.json.gz) | 21 / 43 (48.84%) | 22 / 43 (51.16%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnspanrow](focused/columnspanrow.json.gz) | 102 / 232 (43.97%) | 104 / 232 (44.83%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnfast](focused/columnfast.json.gz) | 243 / 439 (55.35%) | 243 / 439 (55.35%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnfraction](focused/columnfraction.json.gz) | 165 / 348 (47.41%) | 166 / 348 (47.70%) | 1 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [columnparagraph](focused/columnparagraph.json.gz) | 244 / 439 (55.58%) | 254 / 439 (57.86%) | 11 | 1 | 8 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnkeeps](focused/columnkeeps.json.gz) | 155 / 305 (50.82%) | 162 / 305 (53.11%) | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columncontain](focused/columncontain.json.gz) | 147 / 190 (77.37%) | 151 / 190 (79.47%) | 4 | 0 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [columnlegend](focused/columnlegend.json.gz) | 143 / 232 (61.64%) | 146 / 232 (62.93%) | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgdocument](focused/svgdocument.json.gz) | 12 / 59 (20.34%) | 26 / 59 (44.07%) | 14 | 0 | 13 | 0 | 73 | 0 | 0 | 0 | 17 | 0 |
| [idboptions](focused/idboptions.json.gz) | 25 / 31 (80.65%) | 25 / 31 (80.65%) | 0 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [idbrecords](focused/idbrecords.json.gz) | 21 / 33 (63.64%) | 30 / 33 (90.91%) | 9 | 0 | 0 | 0 | 228 | 0 | 0 | 0 | 0 | 0 |
| [editjoins](focused/editjoins.json.gz) | 0 / 19 (0.00%) | 14 / 19 (73.68%) | 14 | 0 | 13 | 0 | 513 | 0 | 0 | 0 | 0 | 0 |
| [columndecoration](focused/columndecoration.json.gz) | 82 / 189 (43.39%) | 87 / 189 (46.03%) | 5 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [idbrequest](focused/idbrequest.json.gz) | 24 / 33 (72.73%) | 27 / 33 (81.82%) | 3 | 0 | 3 | 0 | 24 | 0 | 0 | 0 | 0 | 0 |
| [cloneedges](focused/cloneedges.json.gz) | 87 / 189 (46.03%) | 90 / 189 (47.62%) | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [storagereply](focused/storagereply.json.gz) | 29 / 32 (90.62%) | 29 / 32 (90.62%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [storageclose](focused/storageclose.json.gz) | 22 / 31 (70.97%) | 22 / 31 (70.97%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgexecution](focused/svgexecution.json.gz) | 82 / 148 (55.41%) | 99 / 148 (66.89%) | 17 | 0 | 9 | 0 | 517 | 0 | 0 | 0 | 0 | 0 |
| [columnitems](focused/columnitems.json.gz) | 215 / 1,034 (20.79%) | 309 / 1,034 (29.88%) | 95 | 1 | 44 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mediaerror](focused/mediaerror.json.gz) | 5 / 23 (21.74%) | 12 / 23 (52.17%) | 7 | 0 | 5 | 0 | 84 | 0 | 16 | 0 | 2 | 1 |
| [dirbase](focused/dirbase.json.gz) | 16 / 165 (9.70%) | 134 / 165 (81.21%) | 118 | 0 | 114 | 0 | 162 | 0 | 0 | 0 | 0 | 0 |
| [dirinvalidation](focused/dirinvalidation.json.gz) | 134 / 165 (81.21%) | 134 / 165 (81.21%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgroot](focused/svgroot.json.gz) | 8 / 11 (72.73%) | 9 / 11 (81.82%) | 1 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [idbindexwrite](focused/idbindexwrite.json.gz) | 18 / 42 (42.86%) | 27 / 42 (64.29%) | 9 | 0 | 6 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [idbindexread](focused/idbindexread.json.gz) | 13 / 58 (22.41%) | 58 / 58 (100.00%) | 45 | 0 | 33 | 0 | 454 | 0 | 0 | 0 | 0 | 0 |
| [idbindexfill](focused/idbindexfill.json.gz) | 29 / 41 (70.73%) | 29 / 41 (70.73%) | 0 | 0 | 0 | 0 | 12 | 14 | 0 | 1 | 0 | 0 |
| [idbcursorseek](focused/idbcursorseek.json.gz) | 40 / 40 (100.00%) | 40 / 40 (100.00%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mediacandidate](focused/mediacandidate.json.gz) | 23 / 27 (85.19%) | 26 / 27 (96.30%) | 3 | 0 | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [svggeometry](focused/svggeometry.json.gz) | 4 / 38 (10.53%) | 21 / 38 (55.26%) | 17 | 0 | 15 | 0 | 156 | 0 | 0 | 0 | 0 | 0 |
| [idbfinalize](focused/idbfinalize.json.gz) | 14 / 30 (46.67%) | 18 / 30 (60.00%) | 4 | 0 | 4 | 0 | 26 | 0 | 2 | 0 | 0 | 0 |
| [idbeventpath](focused/idbeventpath.json.gz) | 24 / 36 (66.67%) | 30 / 36 (83.33%) | 6 | 0 | 6 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [columntracks](focused/columntracks.json.gz) | 309 / 1,034 (29.88%) | 334 / 1,034 (32.30%) | 27 | 2 | 11 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgstyle](focused/svgstyle.json.gz) | 19 / 37 (51.35%) | 28 / 37 (75.68%) | 9 | 0 | 9 | 0 | 28 | 0 | 0 | 0 | 0 | 0 |
| [srcsetselect](focused/srcsetselect.json.gz) | 13 / 19 (68.42%) | 14 / 19 (73.68%) | 1 | 0 | 1 | 0 | 13 | 0 | 1 | 0 | 0 | 0 |
| [parserdocument – porttarget](focused/porttarget.json.gz) | 76 / 138 (55.07%) | 83 / 138 (60.14%) | 7 | 0 | 1 | 0 | 17 | 0 | 8 | 0 | 0 | 0 |
| [portdetach – nativepromise](focused/nativepromise.json.gz) | 105 / 213 (49.30%) | 108 / 213 (50.70%) | 3 | 0 | 1 | 0 | 114 | 0 | 4 | 0 | 0 | 0 |
| [trackmargin](focused/trackmargin.json.gz) | 334 / 1,034 (32.30%) | 336 / 1,034 (32.50%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [imageabort – optiongrowth](focused/optiongrowth.json.gz) | 41 / 66 (62.12%) | 44 / 66 (66.67%) | 3 | 0 | 2 | 0 | 25 | 0 | 3 | 0 | 0 | 0 |
| [opaqueancestor – reportsample](focused/reportsample.json.gz) | 110 / 134 (82.09%) | 114 / 134 (85.07%) | 4 | 0 | 3 | 0 | 22 | 0 | 5 | 0 | 0 | 0 |
| [keymodifiers](focused/keymodifiers.json.gz) | 9 / 14 (64.29%) | 10 / 14 (71.43%) | 1 | 0 | 0 | 0 | 4 | 0 | 1 | 0 | 0 | 0 |
| [registrydefault – registryunsafe](focused/registryunsafe.json.gz) | 336 / 569 (59.05%) | 421 / 569 (73.99%) | 86 | 1 | 58 | 0 | 618 | 5 | 0 | 0 | 0 | 0 |
| [inputcompletion](focused/inputcompletion.json.gz) | 9 / 23 (39.13%) | 10 / 23 (43.48%) | 1 | 0 | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 |
| [sanitizerreactions – sanitizerdeclarative](focused/sanitizerdeclarative.json.gz) | 444 / 643 (69.05%) | 446 / 643 (69.36%) | 2 | 0 | 0 | 0 | 17 | 2 | 0 | 0 | 0 | 0 |
| [registryorder – constructorresult](focused/constructorresult.json.gz) | 497 / 704 (70.60%) | 504 / 704 (71.59%) | 7 | 0 | 2 | 0 | 87 | 0 | 0 | 0 | 0 | 0 |
| [registrylazy](focused/registrylazy.json.gz) | 504 / 704 (71.59%) | 504 / 704 (71.59%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [lookuptiming – inputinitiator](focused/inputinitiator.json.gz) | 25 / 53 (47.17%) | 27 / 53 (50.94%) | 2 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [singlebalance – inlinebreaks](focused/inlinebreaks.json.gz) | 2,166 / 3,335 (64.95%) | 2,251 / 3,335 (67.50%) | 86 | 1 | 78 | 1 | 20 | 0 | 0 | 0 | 0 | 0 |
| [typedkeyword – typedparse](focused/typedparse.json.gz) | 6 / 95 (6.32%) | 63 / 95 (66.32%) | 57 | 0 | 51 | 0 | 939 | 0 | 0 | 0 | 0 | 0 |
| [typedundefined – typedtransformparse](focused/typedtransformparse.json.gz) | 62 / 388 (15.98%) | 220 / 388 (56.70%) | 158 | 0 | 126 | 0 | 11,113 | 2 | 0 | 0 | 0 | 0 |
| [typedtosum – typedregistered](focused/typedregistered.json.gz) | 291 / 494 (58.91%) | 332 / 494 (67.21%) | 41 | 0 | 35 | 0 | 170 | 0 | 0 | 0 | 0 | 0 |
| [typedlistroots – typedtransformroots](focused/typedtransformroots.json.gz) | 332 / 494 (67.21%) | 333 / 494 (67.41%) | 1 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [gridpadding – gridaxes](focused/gridaxes.json.gz) | 3,932 / 5,257 (74.80%) | 3,933 / 5,257 (74.81%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mathmlpolicy – mathmlspace](focused/mathmlspace.json.gz) | 50 / 216 (23.15%) | 116 / 216 (53.70%) | 69 | 3 | 41 | 2 | 1,513 | 0 | 0 | 0 | 0 | 0 |
| [mathmldepth – mathmlrowspace](focused/mathmlrowspace.json.gz) | 86 / 167 (51.50%) | 98 / 167 (58.68%) | 13 | 1 | 9 | 1 | 53 | 4 | 0 | 0 | 0 | 0 |
| [idbkeylimit – idbversionvisibility](focused/idbversionvisibility.json.gz) | 104 / 124 (83.87%) | 112 / 124 (90.32%) | 8 | 0 | 8 | 0 | 29 | 0 | 0 | 0 | 0 | 0 |
| [mathmlscriptmetrics – mathmlmtd](focused/mathmlmtd.json.gz) | 190 / 320 (59.38%) | 207 / 320 (64.69%) | 30 | 13 | 26 | 8 | 85 | 43 | 0 | 0 | 0 | 0 |
| [idbrequestabortbase – idbrekeybase](focused/idbrekeybase.json.gz) | 155 / 185 (83.78%) | 172 / 185 (92.97%) | 17 | 0 | 17 | 0 | 26 | 0 | 0 | 0 | 1 | 0 |
| [idbdeletequeue – idbclosewait](focused/idbclosewait.json.gz) | 41 / 51 (80.39%) | 47 / 51 (92.16%) | 6 | 0 | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [dutchij – indentlines](focused/indentlines.json.gz) | 833 / 1,043 (79.87%) | 868 / 1,043 (83.22%) | 36 | 1 | 35 | 1 | 133 | 0 | 0 | 0 | 0 | 0 |
| [mathmlpaint – mathmlcssflow](focused/mathmlcssflow.json.gz) | 237 / 412 (57.52%) | 251 / 412 (60.92%) | 26 | 12 | 17 | 11 | 157 | 5 | 0 | 0 | 0 | 0 |
| [flexdistribution](focused/flexdistribution.json.gz) | 868 / 1,043 (83.22%) | 869 / 1,043 (83.32%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mathmlfirstletter – mathmlfracpadding](focused/mathmlfracpadding.json.gz) | 265 / 456 (58.11%) | 269 / 456 (58.99%) | 5 | 1 | 3 | 1 | 14 | 0 | 0 | 0 | 0 | 0 |
| [idbworkerclose](focused/idbworkerclose.json.gz) | 40 / 50 (80.00%) | 40 / 50 (80.00%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [idbindexsavepoint – idbdropsnapshotbase](focused/idbdropsnapshotbase.json.gz) | 59 / 73 (80.82%) | 59 / 73 (80.82%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [idbworkerwaiters – idbcommittraffic](focused/idbcommittraffic.json.gz) | 235 / 249 (94.38%) | 234 / 249 (93.98%) | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| [mathmloplength – mathmlpadded](focused/mathmlpadded.json.gz) | 93 / 145 (64.14%) | 111 / 145 (76.55%) | 18 | 0 | 16 | 0 | 21 | 0 | 0 | 0 | 0 | 0 |
| [idbworkerwake](focused/idbworkerwake.json.gz) | 45 / 56 (80.36%) | 46 / 56 (82.14%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [idbschemaabort – idbfirstread](focused/idbfirstread.json.gz) | 142 / 159 (89.31%) | 151 / 159 (94.97%) | 9 | 0 | 9 | 0 | 15 | 0 | 0 | 0 | 0 | 0 |
| [idbcursorreader – idbopenlookup](focused/idbopenlookup.json.gz) | 319 / 327 (97.55%) | 319 / 327 (97.55%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gridratiomeasure – subareaends](focused/subareaends.json.gz) | 1,268 / 1,591 (79.70%) | 1,276 / 1,591 (80.20%) | 8 | 0 | 6 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [mathmloperators – windowelementids](focused/windowelementids.json.gz) | 90 / 212 (42.45%) | 141 / 212 (66.51%) | 54 | 3 | 43 | 0 | 400 | 0 | 0 | 0 | 3 | 0 |
| [mediabackendtiming](focused/mediabackendtiming.json.gz) | 9 / 22 (40.91%) | 9 / 22 (40.91%) | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [xmlattribute – svgtextside](focused/svgtextside.json.gz) | 58 / 97 (59.79%) | 59 / 97 (60.82%) | 7 | 6 | 7 | 3 | 0 | 0 | 0 | 0 | 10 | 0 |
| [svgdisplay – svgcsssize](focused/svgcsssize.json.gz) | 1,234 / 2,318 (53.24%) | 1,288 / 2,318 (55.57%) | 63 | 9 | 54 | 9 | 228 | 0 | 0 | 0 | 11 | 0 |
| [mathmlfractionmetrics – mathmlitempaint](focused/mathmlitempaint.json.gz) | 63 / 119 (52.94%) | 90 / 119 (75.63%) | 27 | 0 | 25 | 0 | 99 | 1 | 0 | 0 | 0 | 0 |
| [intrinsicdimensions – backgroundtiles](focused/backgroundtiles.json.gz) | 462 / 786 (58.78%) | 569 / 786 (72.39%) | 115 | 8 | 69 | 5 | 196 | 0 | 0 | 4 | 0 | 0 |
| [svgwaiters](focused/svgwaiters.json.gz) | 71 / 107 (66.36%) | 73 / 107 (68.22%) | 3 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mathmlvariants – mathmlstretch](focused/mathmlstretch.json.gz) | 71 / 119 (59.66%) | 98 / 119 (82.35%) | 27 | 0 | 17 | 0 | 89 | 0 | 0 | 0 | 0 | 0 |
| [rasterbounds – ratiowidth](focused/ratiowidth.json.gz) | 726 / 1,009 (71.95%) | 750 / 1,009 (74.33%) | 25 | 1 | 18 | 0 | 0 | 2 | 4 | 0 | 0 | 0 |
| [mathmlassembly – mathmlblockstretch](focused/mathmlblockstretch.json.gz) | 167 / 207 (80.68%) | 185 / 207 (89.37%) | 20 | 2 | 15 | 0 | 94 | 0 | 0 | 0 | 0 | 0 |
| [wrapinside – spacefont](focused/spacefont.json.gz) | 1,025 / 1,190 (86.13%) | 1,060 / 1,190 (89.08%) | 35 | 0 | 17 | 0 | 14 | 0 | 0 | 0 | 0 | 0 |
| [motionvalues – motionexperimental](focused/motionexperimental.json.gz) | 699 / 1,112 (62.86%) | 776 / 1,112 (69.78%) | 77 | 0 | 67 | 0 | 3,789 | 0 | 0 | 0 | 0 | 0 |
| [idbreadreuse](focused/idbreadreuse.json.gz) | 365 / 376 (97.07%) | 363 / 376 (96.54%) | 0 | 2 | 0 | 2 | 0 | 2 | 0 | 0 | 0 | 0 |
| [gridpasses](focused/gridpasses.json.gz) | 4,184 / 5,558 (75.28%) | 4,185 / 5,558 (75.30%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shadowpaint](focused/shadowpaint.json.gz) | 1,196 / 1,450 (82.48%) | 1,316 / 1,450 (90.76%) | 120 | 0 | 114 | 0 | 116 | 0 | 0 | 0 | 0 | 0 |
| [patternsource](focused/patternsource.json.gz) | 135 / 171 (78.95%) | 153 / 171 (89.47%) | 18 | 0 | 15 | 0 | 15 | 0 | 0 | 0 | 0 | 0 |
| [nthof](focused/nthof.json.gz) | 708 / 882 (80.27%) | 781 / 882 (88.55%) | 73 | 0 | 66 | 0 | 28 | 0 | 0 | 0 | 0 | 0 |
| [siblingsubtree](focused/siblingsubtree.json.gz) | 781 / 882 (88.55%) | 787 / 882 (89.23%) | 6 | 0 | 6 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [svgrastergrid](focused/svgrastergrid.json.gz) | 1,363 / 2,401 (56.77%) | 1,364 / 2,401 (56.81%) | 2 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [stretchratio](focused/stretchratio.json.gz) | 257 / 302 (85.10%) | 264 / 302 (87.42%) | 7 | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [fallbackratio](focused/fallbackratio.json.gz) | 327 / 373 (87.67%) | 328 / 373 (87.94%) | 2 | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [wrapbuffers](focused/wrapbuffers.json.gz) | 181 / 197 (91.88%) | 181 / 197 (91.88%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [autospace](focused/autospace.json.gz) | 148 / 336 (44.05%) | 166 / 336 (49.40%) | 19 | 1 | 12 | 0 | 39 | 0 | 0 | 0 | 0 | 0 |
| [transformreference – svgcssmatrix](focused/svgcssmatrix.json.gz) | 582 / 1,023 (56.89%) | 653 / 1,023 (63.83%) | 71 | 0 | 71 | 0 | 11 | 0 | 0 | 0 | 0 | 0 |
| [gridconstraints](focused/gridconstraints.json.gz) | 341 / 387 (88.11%) | 344 / 387 (88.89%) | 3 | 0 | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [combinedspacing](focused/combinedspacing.json.gz) | 166 / 336 (49.40%) | 167 / 336 (49.70%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [clipreference – clipinsets](focused/clipinsets.json.gz) | 202 / 440 (45.91%) | 205 / 440 (46.59%) | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mathmlpreferred – mathmlpaintfast](focused/mathmlpaintfast.json.gz) | 154 / 180 (85.56%) | 161 / 180 (89.44%) | 7 | 0 | 6 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [svgscalar – svgviewport](focused/svgviewport.json.gz) | 105 / 319 (32.92%) | 136 / 319 (42.63%) | 31 | 0 | 23 | 0 | 585 | 0 | 0 | 0 | 0 | 0 |
| [svgclass – svgstringslist](focused/svgstringslist.json.gz) | 66 / 164 (40.24%) | 81 / 164 (49.39%) | 15 | 0 | 10 | 0 | 304 | 0 | 0 | 0 | 0 | 0 |
| [historyreplace – navsource](focused/navsource.json.gz) | 30 / 155 (19.35%) | 110 / 155 (70.97%) | 80 | 0 | 77 | 0 | 89 | 0 | 0 | 0 | 12 | 0 |
| [emptypattern – inputgroups](focused/inputgroups.json.gz) | 188 / 222 (84.68%) | 189 / 222 (85.14%) | 1 | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| [mathmlinkmetrics – mathmllimitink](focused/mathmllimitink.json.gz) | 190 / 226 (84.07%) | 199 / 226 (88.05%) | 10 | 1 | 4 | 1 | 20 | 1 | 0 | 0 | 0 | 0 |
| [mathmloperatorform – mathmlopwidth](focused/mathmlopwidth.json.gz) | 184 / 209 (88.04%) | 186 / 209 (89.00%) | 2 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [mathmlfontfamily – mathmlfontface](focused/mathmlfontface.json.gz) | 116 / 165 (70.30%) | 119 / 165 (72.12%) | 4 | 1 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [baseencoding – svgmedium](focused/svgmedium.json.gz) | 124 / 196 (63.27%) | 129 / 196 (65.82%) | 5 | 0 | 1 | 0 | 202 | 0 | 0 | 0 | 0 | 0 |
| [contentset](focused/contentset.json.gz) | 95 / 124 (76.61%) | 98 / 124 (79.03%) | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [spacechange – linechange](focused/linechange.json.gz) | 521 / 751 (69.37%) | 521 / 751 (69.37%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [flexitemoffset – flexlastbase](focused/flexlastbase.json.gz) | 382 / 529 (72.21%) | 397 / 529 (75.05%) | 15 | 0 | 12 | 0 | 40 | 4 | 0 | 0 | 0 | 0 |
| [navmethods – navfocus](focused/navfocus.json.gz) | 8 / 193 (4.15%) | 158 / 193 (81.87%) | 150 | 0 | 127 | 0 | 168 | 0 | 1 | 0 | 5 | 0 |
| [navtraverse – navclassic](focused/navclassic.json.gz) | 51 / 135 (37.78%) | 115 / 135 (85.19%) | 64 | 0 | 58 | 0 | 65 | 0 | 0 | 0 | 4 | 0 |
| [formencode – navrefresh](focused/navrefresh.json.gz) | 69 / 101 (68.32%) | 80 / 101 (79.21%) | 11 | 0 | 11 | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [navactivationbase – navpastentries](focused/navpastentries.json.gz) | 27 / 68 (39.71%) | 52 / 68 (76.47%) | 25 | 0 | 22 | 0 | 26 | 0 | 0 | 0 | 7 | 0 |
| [flexsizeaxis – flexcentral](focused/flexcentral.json.gz) | 621 / 813 (76.38%) | 628 / 813 (77.24%) | 8 | 1 | 8 | 1 | 13 | 2 | 0 | 0 | 0 | 0 |
| [pseudoorigin](focused/pseudoorigin.json.gz) | 37 / 61 (60.66%) | 46 / 61 (75.41%) | 9 | 0 | 9 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [filteroutsets](focused/filteroutsets.json.gz) | 277 / 495 (55.96%) | 282 / 495 (56.97%) | 5 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gridbreaks – parallelflow](focused/parallelflow.json.gz) | 470 / 1,335 (35.21%) | 506 / 1,335 (37.90%) | 36 | 0 | 28 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [siblingmatch](focused/siblingmatch.json.gz) | 787 / 882 (89.23%) | 788 / 882 (89.34%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [mathmlleading](focused/mathmlleading.json.gz) | 249 / 308 (80.84%) | 251 / 308 (81.49%) | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [navinitialentries – navframedetach](focused/navframedetach.json.gz) | 130 / 170 (76.47%) | 142 / 170 (83.53%) | 13 | 1 | 10 | 0 | 13 | 1 | 0 | 0 | 0 | 0 |
| [navtimingtype – naverrorurl](focused/naverrorurl.json.gz) | 125 / 178 (70.22%) | 134 / 178 (75.28%) | 9 | 0 | 8 | 0 | 9 | 0 | 2 | 0 | 1 | 0 |
| [embeddedcache – renderembed](focused/renderembed.json.gz) | 189 / 425 (44.47%) | 226 / 425 (53.18%) | 38 | 1 | 34 | 1 | 69 | 1 | 0 | 0 | 0 | 2 |
| [svgimageview – svgviewfragment](focused/svgviewfragment.json.gz) | 186 / 367 (50.68%) | 201 / 367 (54.77%) | 15 | 0 | 11 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [linebudget – lineclampstyle](focused/lineclampstyle.json.gz) | 669 / 1,206 (55.47%) | 736 / 1,206 (61.03%) | 72 | 5 | 2 | 5 | 25 | 0 | 0 | 0 | 0 | 0 |
| [navprecommit – navjsabort](focused/navjsabort.json.gz) | 49 / 83 (59.04%) | 73 / 83 (87.95%) | 24 | 0 | 0 | 0 | 35 | 0 | 0 | 0 | 0 | 0 |
| [animationauto – animationkeyframeduration](focused/animationkeyframeduration.json.gz) | 21 / 29 (72.41%) | 23 / 29 (79.31%) | 2 | 0 | 1 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| [animationclock – animationdurationcalc](focused/animationdurationcalc.json.gz) | 15 / 38 (39.47%) | 19 / 38 (50.00%) | 4 | 0 | 4 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [animationnullable – animationprogress](focused/animationprogress.json.gz) | 6 / 50 (12.00%) | 6 / 50 (12.00%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [objectrender](focused/objectrender.json.gz) | 226 / 425 (53.18%) | 227 / 425 (53.41%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [canvasmath](focused/canvasmath.json.gz) | 45 / 52 (86.54%) | 47 / 52 (90.38%) | 2 | 0 | 2 | 0 | 2 | 0 | 2 | 0 | 0 | 0 |
| [clampwidgets – legacyclamp](focused/legacyclamp.json.gz) | 736 / 1,206 (61.03%) | 738 / 1,206 (61.19%) | 7 | 5 | 7 | 1 | 5 | 0 | 0 | 0 | 0 | 0 |
| [animationplay – animationqueriesupstream](focused/animationqueriesupstream.json.gz) | 1 / 58 (1.72%) | 1 / 58 (1.72%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [animationnames – animationcssobjectsembed](focused/animationcssobjectsembed.json.gz) | 10 / 53 (18.87%) | 10 / 53 (18.87%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [animationoffsetstrings – animationpseudoselectors](focused/animationpseudoselectors.json.gz) | 6 / 54 (11.11%) | 6 / 54 (11.11%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [navpagehide – navgeneration](focused/navgeneration.json.gz) | 107 / 169 (63.31%) | 110 / 169 (65.09%) | 3 | 0 | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [navredirectstate – navscrollgen](focused/navscrollgen.json.gz) | 121 / 154 (78.57%) | 125 / 154 (81.17%) | 4 | 0 | 0 | 0 | 14 | 0 | 1 | 0 | 1 | 0 |
| [animationcssseek – animationscript](focused/animationscript.json.gz) | 7 / 90 (7.78%) | 7 / 90 (7.78%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [animationtransitionkeys – animationoverride](focused/animationoverride.json.gz) | 7 / 54 (12.96%) | 7 / 54 (12.96%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [startingstyleomautospace – startingstyleexperimentalautospace](focused/startingstyleexperimentalautospace.json.gz) | 10 / 29 (34.48%) | 15 / 29 (51.72%) | 5 | 0 | 4 | 0 | 15 | 0 | 0 | 0 | 0 | 0 |
| [strutfont](focused/strutfont.json.gz) | 922 / 1,280 (72.03%) | 923 / 1,280 (72.11%) | 3 | 2 | 3 | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| [animationidleframes](focused/animationidleframes.json.gz) | 13 / 71 (18.31%) | 13 / 71 (18.31%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [clampbutton](focused/clampbutton.json.gz) | 738 / 1,206 (61.19%) | 741 / 1,206 (61.44%) | 3 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [historycloneguard – historyobjects](focused/historyobjects.json.gz) | 70 / 77 (90.91%) | 70 / 77 (90.91%) | 0 | 0 | 0 | 0 | 28 | 0 | 1 | 0 | 1 | 0 |
| [animationtimingoverride – animationrootcleanup](focused/animationrootcleanup.json.gz) | 13 / 74 (17.57%) | 13 / 74 (17.57%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [animationpausedtime – animationcssscan](focused/animationcssscan.json.gz) | 24 / 123 (19.51%) | 24 / 123 (19.51%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [animationtimeinputs – cssruleparents](focused/cssruleparents.json.gz) | 47 / 123 (38.21%) | 56 / 123 (45.53%) | 9 | 0 | 6 | 0 | 34 | 0 | 0 | 0 | 0 | 0 |
| [navheaders – cssdetachgroups](focused/cssdetachgroups.json.gz) | 175 / 221 (79.19%) | 177 / 221 (80.09%) | 2 | 0 | 1 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [svgtimeline – svgframeclockrunner](focused/svgframeclockrunner.json.gz) | 1 / 124 (0.81%) | 66 / 124 (53.23%) | 65 | 0 | 62 | 0 | 88 | 0 | 0 | 0 | 11 | 0 |
| [svgvalidgeometry – svgtransformhints](focused/svgtransformhints.json.gz) | 555 / 949 (58.48%) | 573 / 949 (60.38%) | 22 | 4 | 4 | 2 | 140 | 0 | 0 | 0 | 0 | 0 |
| [svganimationtests – svgsetvalue](focused/svgsetvalue.json.gz) | 60 / 146 (41.10%) | 62 / 146 (42.47%) | 2 | 0 | 1 | 0 | 24 | 0 | 0 | 0 | 1 | 0 |
| [svgtimehandlers – svgtimeobservers](focused/svgtimeobservers.json.gz) | 21 / 98 (21.43%) | 37 / 98 (37.76%) | 16 | 0 | 9 | 0 | 62 | 0 | 0 | 0 | 0 | 0 |
| [svggeometryquery – svgsubpixels](focused/svgsubpixels.json.gz) | 872 / 1,283 (67.97%) | 892 / 1,283 (69.52%) | 20 | 0 | 15 | 0 | 281 | 0 | 0 | 0 | 0 | 0 |
| [navreactivation – navothertraversal](focused/navothertraversal.json.gz) | 185 / 250 (74.00%) | 198 / 250 (79.20%) | 13 | 0 | 10 | 0 | 13 | 0 | 0 | 0 | 2 | 0 |
| [paragraphblocks – editingcontainers](focused/editingcontainers.json.gz) | 32 / 129 (24.81%) | 101 / 129 (78.29%) | 69 | 0 | 32 | 0 | 784 | 2 | 0 | 0 | 0 | 0 |
| [animationtransitionidle – svgfilterunits](focused/svgfilterunits.json.gz) | 130 / 284 (45.77%) | 145 / 284 (51.06%) | 15 | 0 | 12 | 0 | 332 | 0 | 0 | 0 | 0 | 0 |
| [legacyboxes – boxalignment](focused/boxalignment.json.gz) | 993 / 1,621 (61.26%) | 1,016 / 1,621 (62.68%) | 25 | 2 | 18 | 2 | 34 | 3 | 0 | 0 | 0 | 0 |
| [navnoresponse – navresponsemethod](focused/navresponsemethod.json.gz) | 155 / 202 (76.73%) | 158 / 202 (78.22%) | 3 | 0 | 2 | 0 | 5 | 0 | 0 | 0 | 1 | 0 |
| [svgfilterprimitive – svgfiltersubregions](focused/svgfiltersubregions.json.gz) | 41 / 112 (36.61%) | 51 / 112 (45.54%) | 10 | 0 | 7 | 0 | 449 | 0 | 0 | 0 | 0 | 0 |
| [animationpausedstart – animationdurationzero](focused/animationdurationzero.json.gz) | 306 / 470 (65.11%) | 308 / 470 (65.53%) | 3 | 1 | 2 | 0 | 6 | 1 | 0 | 1 | 0 | 0 |
| [navframehash – navapprovalactive](focused/navapprovalactive.json.gz) | 173 / 231 (74.89%) | 177 / 231 (76.62%) | 5 | 1 | 1 | 1 | 9 | 1 | 1 | 0 | 1 | 0 |
| [svgfrozenprecision – svgeventoffsets](focused/svgeventoffsets.json.gz) | 108 / 173 (62.43%) | 116 / 173 (67.05%) | 8 | 0 | 7 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [waapiexperimental](focused/waapiexperimental.json.gz) | 295 / 1,278 (23.08%) | 844 / 1,278 (66.04%) | 551 | 2 | 457 | 1 | 17,296 | 13 | 0 | 1 | 10 | 0 |
| [textboxes – inkbaselines](focused/inkbaselines.json.gz) | 428 / 653 (65.54%) | 496 / 653 (75.96%) | 68 | 0 | 46 | 0 | 175 | 0 | 0 | 0 | 0 | 0 |
| [paragraphsibling](focused/paragraphsibling.json.gz) | 101 / 129 (78.29%) | 101 / 129 (78.29%) | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [svgintervalrules – svgresolvedclock](focused/svgresolvedclock.json.gz) | 49 / 86 (56.98%) | 56 / 86 (65.12%) | 7 | 0 | 2 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [animationdisplaybaseboxes – animationdisplayexperimentalboxes](focused/animationdisplayexperimentalboxes.json.gz) | 32 / 52 (61.54%) | 42 / 52 (80.77%) | 10 | 0 | 8 | 0 | 76 | 0 | 0 | 0 | 0 | 0 |
| [animationreversebase – animationopacity](focused/animationopacity.json.gz) | 103 / 130 (79.23%) | 109 / 130 (83.85%) | 6 | 0 | 4 | 0 | 18 | 0 | 0 | 0 | 0 | 0 |
| [navgodefer – naviframehide](focused/naviframehide.json.gz) | 237 / 311 (76.21%) | 240 / 311 (77.17%) | 3 | 0 | 3 | 0 | 32 | 0 | 0 | 0 | 1 | 0 |
| [svgsmilcascade – svgsmilimage](focused/svgsmilimage.json.gz) | 126 / 196 (64.29%) | 147 / 196 (75.00%) | 22 | 1 | 16 | 1 | 20 | 1 | 0 | 0 | 0 | 0 |
| [svgpreservealpha – svgfiltersources](focused/svgfiltersources.json.gz) | 87 / 182 (47.80%) | 104 / 182 (57.14%) | 17 | 0 | 15 | 0 | 394 | 0 | 0 | 0 | 0 | 0 |
| [animationheldstart](focused/animationheldstart.json.gz) | 46 / 68 (67.65%) | 47 / 68 (69.12%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [navrestoreids – navprotocol](focused/navprotocol.json.gz) | 57 / 73 (78.08%) | 59 / 73 (80.82%) | 2 | 0 | 1 | 0 | 10 | 0 | 0 | 0 | 0 | 0 |
| [svgsharedvalues – svgopacitynumber](focused/svgopacitynumber.json.gz) | 172 / 244 (70.49%) | 180 / 244 (73.77%) | 8 | 0 | 8 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [operatorreuse](focused/operatorreuse.json.gz) | 1,371 / 1,517 (90.38%) | 1,372 / 1,517 (90.44%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [fieldsetflow – clampabsolutes](focused/clampabsolutes.json.gz) | 1,113 / 1,725 (64.52%) | 1,125 / 1,725 (65.22%) | 13 | 1 | 7 | 1 | 26 | 1 | 0 | 0 | 0 | 0 |
| [navgoowner – navgozero](focused/navgozero.json.gz) | 140 / 166 (84.34%) | 145 / 166 (87.35%) | 5 | 0 | 1 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [animationnativehint – animationimplicit](focused/animationimplicit.json.gz) | 193 / 247 (78.14%) | 194 / 247 (78.54%) | 1 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [svgnonadditive – svgfilteranimation](focused/svgfilteranimation.json.gz) | 41 / 73 (56.16%) | 65 / 73 (89.04%) | 24 | 0 | 22 | 0 | 24 | 0 | 0 | 0 | 0 | 0 |
| [animationslotmove – animationslotindex](focused/animationslotindex.json.gz) | 119 / 146 (81.51%) | 121 / 146 (82.88%) | 2 | 0 | 0 | 0 | 6 | 0 | 1 | 0 | 0 | 0 |
| [navhashphase](focused/navhashphase.json.gz) | 100 / 116 (86.21%) | 100 / 116 (86.21%) | 0 | 0 | 0 | 0 | 0 | 22 | 0 | 0 | 1 | 0 |
| [svgfirstinterval](focused/svgfirstinterval.json.gz) | 49 / 71 (69.01%) | 50 / 71 (70.42%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [scrollendviewport – scrollbounds](focused/scrollbounds.json.gz) | 100 / 153 (65.36%) | 130 / 153 (84.97%) | 32 | 2 | 27 | 1 | 120 | 5 | 0 | 0 | 1 | 0 |
| [svgnumberfactory – svgfilterlists](focused/svgfilterlists.json.gz) | 81 / 126 (64.29%) | 98 / 126 (77.78%) | 17 | 0 | 16 | 0 | 181 | 0 | 0 | 0 | 0 | 0 |
| [dictionaryroots](focused/dictionaryroots.json.gz) | 12 / 18 (66.67%) | 12 / 18 (66.67%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [animationrange](focused/animationrange.json.gz) | 13 / 45 (28.89%) | 14 / 45 (31.11%) | 1 | 0 | 0 | 0 | 11 | 0 | 0 | 0 | 0 | 0 |
| [animationcolors](focused/animationcolors.json.gz) | 25 / 41 (60.98%) | 28 / 41 (68.29%) | 3 | 0 | 2 | 0 | 150 | 0 | 0 | 0 | 0 | 0 |
| [vectorcsspixels – svguserunits](focused/svguserunits.json.gz) | 811 / 1,090 (74.40%) | 812 / 1,090 (74.50%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [transitionfinishsync – transitioncustomempty](focused/transitioncustomempty.json.gz) | 37 / 44 (84.09%) | 38 / 44 (86.36%) | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [svglistvalues – svgpositionunits](focused/svgpositionunits.json.gz) | 136 / 180 (75.56%) | 145 / 180 (80.56%) | 9 | 0 | 7 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [wsextensions – fetchkeepalive](focused/fetchkeepalive.json.gz) | 31 / 49 (63.27%) | 42 / 49 (85.71%) | 11 | 0 | 11 | 0 | 13 | 0 | 0 | 0 | 0 | 0 |
| [svgouterstyle](focused/svgouterstyle.json.gz) | 566 / 868 (65.21%) | 567 / 868 (65.32%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [webkithandlers – eventactive](focused/eventactive.json.gz) | 144 / 206 (69.90%) | 164 / 206 (79.61%) | 20 | 0 | 17 | 0 | 62 | 0 | 0 | 0 | 0 | 0 |
| [pointeractivation – pointertapcancel](focused/pointertapcancel.json.gz) | 135 / 246 (54.88%) | 145 / 246 (58.94%) | 10 | 0 | 9 | 0 | 32 | 3 | 0 | 0 | 1 | 0 |
| [cssrangeproperties – cssrangeexperimental](focused/cssrangeexperimental.json.gz) | 16 / 35 (45.71%) | 22 / 35 (62.86%) | 6 | 0 | 5 | 0 | 231 | 0 | 0 | 0 | 0 | 0 |
| [transitioncomplete – transitionhiddenpseudo](focused/transitionhiddenpseudo.json.gz) | 61 / 78 (78.21%) | 63 / 78 (80.77%) | 2 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [animationbreaklimits – animationmatrixcss](focused/animationmatrixcss.json.gz) | 56 / 92 (60.87%) | 74 / 92 (80.43%) | 18 | 0 | 17 | 0 | 402 | 0 | 0 | 0 | 0 | 0 |
| [animatedvariables](focused/animatedvariables.json.gz) | 533 / 609 (87.52%) | 535 / 609 (87.85%) | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [xhrparams – xhrfield](focused/xhrfield.json.gz) | 26 / 45 (57.78%) | 27 / 45 (60.00%) | 1 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [blobtype – blobrange](focused/blobrange.json.gz) | 21 / 30 (70.00%) | 23 / 30 (76.67%) | 2 | 0 | 2 | 0 | 94 | 0 | 0 | 0 | 0 | 0 |
| [fetchpriority](focused/fetchpriority.json.gz) | 25 / 28 (89.29%) | 28 / 28 (100.00%) | 3 | 0 | 3 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [pointersecure – pointerdevice](focused/pointerdevice.json.gz) | 118 / 227 (51.98%) | 126 / 227 (55.51%) | 8 | 0 | 6 | 0 | 31 | 0 | 0 | 0 | 0 | 0 |
| [scrollnested – scrollsettle](focused/scrollsettle.json.gz) | 139 / 170 (81.76%) | 143 / 170 (84.12%) | 4 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [navjscompletion](focused/navjscompletion.json.gz) | 66 / 88 (75.00%) | 69 / 88 (78.41%) | 3 | 0 | 3 | 0 | 20 | 0 | 0 | 0 | 0 | 0 |
| [coloroverride](focused/coloroverride.json.gz) | 0 / 13 (0.00%) | 0 / 13 (0.00%) | 0 | 0 | 0 | 0 | 33 | 0 | 0 | 0 | 0 | 0 |
| [animationkeyframeroot](focused/animationkeyframeroot.json.gz) | 57 / 61 (93.44%) | 57 / 61 (93.44%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [argumentobjectroot](focused/argumentobjectroot.json.gz) | 57 / 61 (93.44%) | 57 / 61 (93.44%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [collectionattributes](focused/collectionattributes.json.gz) | 232 / 457 (50.77%) | 232 / 457 (50.77%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [containershorthand](focused/containershorthand.json.gz) | 228 / 353 (64.59%) | 238 / 353 (67.42%) | 10 | 0 | 3 | 0 | 63 | 0 | 0 | 0 | 0 | 0 |
| [streamiterator – areaedges](focused/areaedges.json.gz) | 2,506 / 3,763 (66.60%) | 2,629 / 3,763 (69.86%) | 124 | 1 | 84 | 1 | 884 | 0 | 0 | 0 | 1 | 0 |
| [mapcontext](focused/mapcontext.json.gz) | 39 / 48 (81.25%) | 39 / 48 (81.25%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [screenmedia](focused/screenmedia.json.gz) | 24 / 43 (55.81%) | 30 / 43 (69.77%) | 6 | 0 | 6 | 0 | 36 | 6 | 0 | 0 | 0 | 0 |
| [iteratorremoval](focused/iteratorremoval.json.gz) | 13 / 17 (76.47%) | 15 / 17 (88.24%) | 2 | 0 | 0 | 0 | 28 | 0 | 0 | 0 | 0 | 0 |
| [xmlbytes](focused/xmlbytes.json.gz) | 12 / 15 (80.00%) | 12 / 15 (80.00%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [iframesvg](focused/iframesvg.json.gz) | 8 / 15 (53.33%) | 9 / 15 (60.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [htmlpop](focused/htmlpop.json.gz) | 133 / 181 (73.48%) | 133 / 181 (73.48%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [objectchild](focused/objectchild.json.gz) | 133 / 181 (73.48%) | 137 / 181 (75.69%) | 4 | 0 | 2 | 0 | 16 | 0 | 0 | 0 | 0 | 1 |
| [objectdocs](focused/objectdocs.json.gz) | 9 / 21 (42.86%) | 13 / 21 (61.90%) | 4 | 0 | 3 | 0 | 10 | 0 | 0 | 0 | 0 | 0 |
| [xmlmatch](focused/xmlmatch.json.gz) | 51 / 66 (77.27%) | 52 / 66 (78.79%) | 1 | 0 | 0 | 0 | 15 | 0 | 0 | 0 | 0 | 0 |
| [textcount](focused/textcount.json.gz) | 0 / 25 (0.00%) | 2 / 25 (8.00%) | 2 | 0 | 1 | 0 | 19 | 0 | 0 | 0 | 0 | 0 |
| [zerometrics](focused/zerometrics.json.gz) | 34 / 43 (79.07%) | 34 / 43 (79.07%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [flexbreaks](focused/flexbreaks.json.gz) | 508 / 1,335 (38.05%) | 524 / 1,335 (39.25%) | 16 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [columnrepaint](focused/columnrepaint.json.gz) | 524 / 1,335 (39.25%) | 525 / 1,335 (39.33%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnslice](focused/columnslice.json.gz) | 525 / 1,335 (39.33%) | 532 / 1,335 (39.85%) | 7 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rootgroup](focused/rootgroup.json.gz) | 352 / 560 (62.86%) | 360 / 560 (64.29%) | 8 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [areainset](focused/areainset.json.gz) | 71 / 103 (68.93%) | 74 / 103 (71.84%) | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [nooverflow](focused/nooverflow.json.gz) | 74 / 103 (71.84%) | 79 / 103 (76.70%) | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [httpstatus](focused/httpstatus.json.gz) | 14 / 17 (82.35%) | 17 / 17 (100.00%) | 3 | 0 | 3 | 0 | 18 | 0 | 0 | 0 | 0 | 0 |
| [singleoption](focused/singleoption.json.gz) | 5 / 6 (83.33%) | 6 / 6 (100.00%) | 1 | 0 | 1 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [objectname](focused/objectname.json.gz) | 3 / 10 (30.00%) | 4 / 10 (40.00%) | 1 | 0 | 0 | 0 | 39 | 0 | 0 | 0 | 0 | 0 |
| [visibleanchor](focused/visibleanchor.json.gz) | 17 / 22 (77.27%) | 19 / 22 (86.36%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validanchor](focused/validanchor.json.gz) | 19 / 22 (86.36%) | 21 / 22 (95.45%) | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [floatcolumns](focused/floatcolumns.json.gz) | 38 / 65 (58.46%) | 47 / 65 (72.31%) | 9 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [clearcolumns](focused/clearcolumns.json.gz) | 16 / 28 (57.14%) | 18 / 28 (64.29%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [flexlines](focused/flexlines.json.gz) | 61 / 85 (71.76%) | 67 / 85 (78.82%) | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [filtercss](focused/filtercss.json.gz) | 9 / 24 (37.50%) | 19 / 24 (79.17%) | 10 | 0 | 10 | 0 | 107 | 0 | 0 | 0 | 0 | 0 |
| [classcss](focused/classcss.json.gz) | 9 / 14 (64.29%) | 11 / 14 (78.57%) | 2 | 0 | 2 | 0 | 17 | 0 | 0 | 0 | 0 | 0 |
| [objectsize](focused/objectsize.json.gz) | 36 / 49 (73.47%) | 37 / 49 (75.51%) | 1 | 0 | 1 | 0 | 19 | 0 | 0 | 0 | 0 | 0 |
| [svgobjectbox](focused/svgobjectbox.json.gz) | 28 / 42 (66.67%) | 29 / 42 (69.05%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [embedname](focused/embedname.json.gz) | 1 / 5 (20.00%) | 1 / 5 (20.00%) | 0 | 0 | 0 | 0 | 38 | 0 | 0 | 0 | 0 | 0 |
| [nameditem](focused/nameditem.json.gz) | 14 / 25 (56.00%) | 21 / 25 (84.00%) | 7 | 0 | 4 | 0 | 38 | 0 | 0 | 0 | 0 | 0 |
| [weakcursor](focused/weakcursor.json.gz) | 14 / 17 (82.35%) | 14 / 17 (82.35%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [namedidentity](focused/namedidentity.json.gz) | 7 / 9 (77.78%) | 9 / 9 (100.00%) | 2 | 0 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [pipechunks](focused/pipechunks.json.gz) | 10 / 17 (58.82%) | 16 / 17 (94.12%) | 6 | 0 | 6 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [wdactive](focused/wdactive.json.gz) | 6 / 9 (66.67%) | 8 / 9 (88.89%) | 2 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [wdcaret](focused/wdcaret.json.gz) | 571 / 785 (72.74%) | 572 / 785 (72.87%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [webcodecschunks – webcodecsframedraw](focused/webcodecsframedraw.json.gz) | 1,012 / 1,706 (59.32%) | 1,069 / 1,706 (62.66%) | 58 | 1 | 23 | 1 | 1,813 | 38 | 0 | 0 | 16 | 15 |
| [structuredcloneexposed](focused/structuredcloneexposed.json.gz) | 1,069 / 1,706 (62.66%) | 1,071 / 1,706 (62.78%) | 2 | 0 | 2 | 0 | 21 | 0 | 0 | 0 | 0 | 0 |
| [webcodecsaudiodecoder](focused/webcodecsaudiodecoder.json.gz) | 1,071 / 1,706 (62.78%) | 1,108 / 1,706 (64.95%) | 38 | 1 | 22 | 1 | 313 | 3 | 0 | 0 | 0 | 1 |
| [actionsource](focused/actionsource.json.gz) | 108 / 325 (33.23%) | 109 / 325 (33.54%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [svgfitwidth](focused/svgfitwidth.json.gz) | 273 / 472 (57.84%) | 274 / 472 (58.05%) | 2 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [objectcrop](focused/objectcrop.json.gz) | 274 / 472 (58.05%) | 312 / 472 (66.10%) | 38 | 0 | 0 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| [objectcycle](focused/objectcycle.json.gz) | 312 / 472 (66.10%) | 313 / 472 (66.31%) | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| [hoverretarget](focused/hoverretarget.json.gz) | 60 / 148 (40.54%) | 62 / 148 (41.89%) | 3 | 1 | 2 | 0 | 7 | 3 | 0 | 0 | 0 | 0 |
| [anchorside](focused/anchorside.json.gz) | 395 / 706 (55.95%) | 395 / 706 (55.95%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [keyframesappend](focused/keyframesappend.json.gz) | 420 / 529 (79.40%) | 420 / 529 (79.40%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [fontfeaturerule](focused/fontfeaturerule.json.gz) | 617 / 888 (69.48%) | 617 / 888 (69.48%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [toggleattribute](focused/toggleattribute.json.gz) | 789 / 942 (83.76%) | 790 / 942 (83.86%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [formvalidity – firstlegend](focused/firstlegend.json.gz) | 1,189 / 1,876 (63.38%) | 1,189 / 1,876 (63.38%) | 3 | 3 | 2 | 1 | 26 | 0 | 0 | 0 | 3 | 0 |
| [formorder](focused/formorder.json.gz) | 1,189 / 1,876 (63.38%) | 1,192 / 1,876 (63.54%) | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnbreaks – columnedges](focused/columnedges.json.gz) | 1,413 / 3,141 (44.99%) | 2,285 / 3,141 (72.75%) | 873 | 1 | 382 | 0 | 214 | 1 | 0 | 0 | 0 | 0 |
| [pickerhide – wdparentframe](focused/wdparentframe.json.gz) | 581 / 1,152 (50.43%) | 620 / 1,152 (53.82%) | 41 | 2 | 11 | 1 | 321 | 1 | 0 | 0 | 1 | 0 |
| [serviceworkers](focused/serviceworkers.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 312 / 1,587 (19.66%) | 824 / 1,587 (51.92%) | 513 | 1 | 436 | 1 | 8,253 | 3 | 0 | 1 | 117 | 7 |
| [workerstopped – workerimports](focused/workerimports.json.gz) | 825 / 1,587 (51.98%) | 903 / 1,587 (56.90%) | 78 | 0 | 60 | 0 | 530 | 10 | 0 | 0 | 15 | 8 |
| [streamfrom – areafocus](focused/areafocus.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 1,008 / 1,648 (61.17%) | 1,097 / 1,648 (66.57%) | 89 | 0 | 63 | 0 | 491 | 1 | 0 | 0 | 1 | 0 |
| [animationdependencies – nestedslots](focused/nestedslots.json.gz) on `areafocus` (recorded trees) | 2,670 / 3,874 (68.92%) | 2,718 / 3,874 (70.16%) | 48 | 0 | 30 | 0 | 75 | 1 | 1 | 0 | 0 | 0 |
| [omitselected](focused/omitselected.json.gz) on `nestedslots` (recorded trees) | 41 / 77 (53.25%) | 45 / 77 (58.44%) | 4 | 0 | 0 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| [offlinechunks](focused/offlinechunks.json.gz) on `areafocus` (recorded trees) | 60 / 77 (77.92%) | 61 / 77 (79.22%) | 1 | 0 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [attrborrow – supersedeload](focused/supersedeload.json.gz) on `iteratorremoval` (recorded trees) | 1,296 / 1,856 (69.83%) | 1,306 / 1,856 (70.37%) | 11 | 1 | 6 | 1 | 6 | 2 | 1 | 0 | 0 | 2 |
| [objectimageurl](focused/objectimageurl.json.gz) on `supersedeload` (recorded trees) | 210 / 461 (45.55%) | 210 / 461 (45.55%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [cancelledconnections – readerorder](focused/readerorder.json.gz) on `visibleanchor` (recorded trees) | 3,314 / 5,006 (66.20%) | 3,311 / 5,006 (66.14%) | 3 | 6 | 2 | 3 | 14 | 11 | 1 | 2 | 1 | 0 |
| [crowniterators – unrootedlocals](focused/unrootedlocals.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 570 / 795 (71.70%) | 570 / 795 (71.70%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [csszoom](focused/csszoom.json.gz) on `argumentobjectroot` (recorded trees) | 742 / 1,118 (66.37%) | 794 / 1,118 (71.02%) | 74 | 22 | 62 | 12 | 213 | 138 | 0 | 0 | 0 | 0 |
| [expectlink](focused/expectlink.json.gz) on `visibleanchor` (recorded trees) | 554 / 773 (71.67%) | 588 / 773 (76.07%) | 34 | 0 | 25 | 0 | 36 | 0 | 0 | 0 | 0 | 0 |
| [flexmincontent](focused/flexmincontent.json.gz) on `iteratorremoval` (recorded trees) | 1,944 / 2,339 (83.11%) | 1,946 / 2,339 (83.20%) | 3 | 1 | 3 | 0 | 11 | 12 | 0 | 0 | 0 | 0 |
| [focusvisible](focused/focusvisible.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 263 / 587 (44.80%) | 264 / 587 (44.97%) | 2 | 1 | 2 | 0 | 5 | 4 | 0 | 0 | 0 | 1 |
| [fontconfigaliases](focused/fontconfigaliases.json.gz) on `iteratorremoval` (recorded trees) | 491 / 707 (69.45%) | 491 / 707 (69.45%) | 4 | 4 | 1 | 3 | 2 | 1 | 0 | 0 | 0 | 0 |
| [alternatefamilies](focused/alternatefamilies.json.gz) on `fontconfigaliases` (recorded trees) | 491 / 707 (69.45%) | 491 / 707 (69.45%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [frametraversal](focused/frametraversal.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 933 / 1,350 (69.11%) | 973 / 1,350 (72.07%) | 41 | 1 | 33 | 1 | 69 | 1 | 0 | 0 | 0 | 1 |
| [gridlastbase](focused/gridlastbase.json.gz) on `formorder` (recorded trees) | 2,595 / 3,052 (85.03%) | 2,599 / 3,052 (85.16%) | 5 | 1 | 2 | 1 | 11 | 0 | 0 | 0 | 0 | 0 |
| [gridlastalign](focused/gridlastalign.json.gz) on `gridlastbase` (recorded trees) | 2,599 / 3,052 (85.16%) | 2,614 / 3,052 (85.65%) | 17 | 2 | 9 | 2 | 82 | 7 | 0 | 0 | 0 | 0 |
| [keepaliveorder](focused/keepaliveorder.json.gz) on `hoverretarget` (recorded trees) | 20 / 30 (66.67%) | 21 / 30 (70.00%) | 1 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [markercss](focused/markercss.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 502 / 780 (64.36%) | 513 / 780 (65.77%) | 11 | 0 | 10 | 0 | 106 | 0 | 0 | 0 | 0 | 0 |
| [motionscale – iframeinsert](focused/iframeinsert.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 3,409 / 4,173 (81.69%) | 3,409 / 4,173 (81.69%) | 1 | 1 | 1 | 0 | 2 | 9 | 0 | 0 | 0 | 0 |
| [hiddenchildren – removeformathost](focused/removeformathost.json.gz) on `iframeinsert` (recorded trees) | 1,392 / 2,026 (68.71%) | 1,392 / 2,026 (68.71%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [navigationabort](focused/navigationabort.json.gz) on `wdcaret` (recorded trees) | 213 / 386 (55.18%) | 214 / 386 (55.44%) | 2 | 1 | 1 | 1 | 2 | 1 | 2 | 0 | 1 | 0 |
| [downloadrequest](focused/downloadrequest.json.gz) on `navigationabort` (recorded trees) | 173 / 247 (70.04%) | 175 / 247 (70.85%) | 2 | 0 | 2 | 0 | 85 | 1 | 0 | 0 | 1 | 1 |
| [refreshload – framesandbox](focused/framesandbox.json.gz) on `wdcaret` (recorded trees) | 1,008 / 1,352 (74.56%) | 1,011 / 1,352 (74.78%) | 4 | 1 | 2 | 1 | 26 | 1 | 0 | 0 | 2 | 0 |
| [smallcaps](focused/smallcaps.json.gz) on `containershorthand` (recorded trees) | 314 / 428 (73.36%) | 323 / 428 (75.47%) | 9 | 0 | 7 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [mutationorder](focused/mutationorder.json.gz) on `smallcaps` (recorded trees) | 485 / 748 (64.84%) | 488 / 748 (65.24%) | 3 | 0 | 2 | 0 | 14 | 0 | 0 | 0 | 0 | 0 |
| [locationvalueof](focused/locationvalueof.json.gz) on `mutationorder` (recorded trees) | 201 / 297 (67.68%) | 204 / 297 (68.69%) | 3 | 0 | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [stylenonce](focused/stylenonce.json.gz) on `iteratorremoval` (recorded trees) | 132 / 233 (56.65%) | 134 / 233 (57.51%) | 2 | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [clippolygon](focused/clippolygon.json.gz) on `stylenonce` (recorded trees) | 330 / 606 (54.46%) | 350 / 606 (57.76%) | 20 | 0 | 20 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [clippathshape](focused/clippathshape.json.gz) on `clippolygon` (recorded trees) | 350 / 606 (57.76%) | 342 / 606 (56.44%) | 4 | 12 | 2 | 12 | 0 | 0 | 0 | 0 | 0 | 0 |
| [maskimage](focused/maskimage.json.gz) on `clippathshape` (recorded trees) | 502 / 845 (59.41%) | 579 / 845 (68.52%) | 82 | 5 | 78 | 1 | 1,037 | 0 | 0 | 0 | 3 | 0 |
| [svgclip](focused/svgclip.json.gz) on `clippathshape` (recorded trees) | 367 / 661 (55.52%) | 385 / 661 (58.25%) | 18 | 0 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgfontcache – fontloadevent](focused/fontloadevent.json.gz) on `wdcaret` (recorded trees) | 1,129 / 1,760 (64.15%) | 1,132 / 1,760 (64.32%) | 3 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [webcodecsvideobackend – webcodecsvideodecoder](focused/webcodecsvideodecoder.json.gz) on `webcodecsaudiodecoder` (recorded trees) | 1,111 / 1,706 (65.12%) | 1,128 / 1,706 (66.12%) | 18 | 1 | 0 | 1 | 294 | 23 | 0 | 0 | 1 | 0 |
| [webcodecsh264decoder](focused/webcodecsh264decoder.json.gz) on `webcodecsvideodecoder` (recorded trees) | 1,128 / 1,706 (66.12%) | 1,146 / 1,706 (67.17%) | 18 | 0 | 2 | 0 | 146 | 0 | 0 | 0 | 0 | 0 |
| [webcodecsvideoencoderbackend – webcodecsvideoencoder](focused/webcodecsvideoencoder.json.gz) on `webcodecsh264decoder` (recorded trees) | 1,146 / 1,706 (67.17%) | 1,270 / 1,706 (74.44%) | 124 | 0 | 45 | 0 | 789 | 0 | 0 | 0 | 0 | 16 |
| [webcodecsvideocolors](focused/webcodecsvideocolors.json.gz) on `webcodecsvideoencoder` (recorded trees) | 1,270 / 1,706 (74.44%) | 1,276 / 1,706 (74.79%) | 8 | 2 | 2 | 2 | 8 | 2 | 0 | 0 | 0 | 0 |
| [webrtcbackend](focused/webrtcbackend.json.gz) on `iteratorremoval` (recorded trees) | 6 / 430 (1.40%) | 6 / 430 (1.40%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtcnegotiation](focused/rtcnegotiation.json.gz) on `webrtcbackend` (recorded trees) | 6 / 430 (1.40%) | 6 / 430 (1.40%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtcdatachannels](focused/rtcdatachannels.json.gz) on `rtcnegotiation` (recorded trees) | 6 / 430 (1.40%) | 6 / 430 (1.40%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [maskgeometry – screenshotimages](focused/screenshotimages.json.gz) | 797 / 1,179 (67.60%) | 821 / 1,179 (69.64%) | 26 | 2 | 13 | 0 | 64 | 0 | 0 | 0 | 0 | 0 |
| [rtclocaladdress](focused/rtclocaladdress.json.gz) on `rtcdatachannels` (recorded trees) | 371 / 1,463 (25.36%) | 371 / 1,463 (25.36%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtcenable](focused/rtcenable.json.gz) on `rtclocaladdress` (recorded trees) | 371 / 1,463 (25.36%) | 417 / 1,463 (28.50%) | 49 | 3 | 39 | 2 | 900 | 3 | 0 | 0 | 18 | 96 |
| [cacheopaqueorigin – streamlocked](focused/streamlocked.json.gz) on `workerimports` (recorded trees) | 903 / 1,587 (56.90%) | 940 / 1,587 (59.23%) | 38 | 1 | 19 | 1 | 633 | 5 | 0 | 0 | 2 | 0 |
| [workerimportbypass – workerfetchbody](focused/workerfetchbody.json.gz) on `streamlocked` (recorded trees) | 940 / 1,587 (59.23%) | 1,001 / 1,587 (63.07%) | 67 | 6 | 50 | 6 | 536 | 87 | 0 | 0 | 21 | 0 |
| [wdframepaint – wdfileprompt](focused/wdfileprompt.json.gz) on `wdparentframe` (recorded trees) | 637 / 1,206 (52.82%) | 637 / 1,206 (52.82%) | 0 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 1 | 0 |
| [audiocompressor](focused/audiocompressor.json.gz) on `locationvalueof` (recorded trees) | 224 / 423 (52.96%) | 229 / 423 (54.14%) | 5 | 0 | 4 | 0 | 115 | 0 | 0 | 0 | 0 | 0 |
| [backdroproot](focused/backdroproot.json.gz) on `audiocompressor` (recorded trees) | 445 / 667 (66.72%) | 452 / 667 (67.77%) | 8 | 1 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [touchactions](focused/touchactions.json.gz) on `backdroproot` (recorded trees) | 378 / 788 (47.97%) | 383 / 788 (48.60%) | 6 | 1 | 6 | 0 | 7 | 7 | 0 | 0 | 2 | 0 |
| [opaqueorigins](focused/opaqueorigins.json.gz) on `touchactions` (recorded trees) | 360 / 549 (65.57%) | 368 / 549 (67.03%) | 8 | 0 | 7 | 0 | 16 | 0 | 0 | 0 | 1 | 0 |
| [workerstreams – workerrequestbody](focused/workerrequestbody.json.gz) on `workerfetchbody` (recorded trees) | 2,387 / 3,588 (66.53%) | 2,423 / 3,588 (67.53%) | 41 | 5 | 23 | 4 | 288 | 11 | 1 | 0 | 1 | 0 |
| [viewtransitionname – animationwillchange](focused/animationwillchange.json.gz) on `backdroproot` (recorded trees) | 3,712 / 5,476 (67.79%) | 3,725 / 5,476 (68.02%) | 13 | 0 | 5 | 0 | 66 | 0 | 0 | 0 | 0 | 0 |
| [touchactionboxes](focused/touchactionboxes.json.gz) on `touchactions` (recorded trees) | 1,330 / 2,297 (57.90%) | 1,331 / 2,297 (57.95%) | 2 | 1 | 0 | 1 | 3 | 0 | 0 | 0 | 1 | 0 |
| [gridbaseside](focused/gridbaseside.json.gz) on `gridlastalign` (recorded trees) | 2,616 / 3,052 (85.71%) | 2,616 / 3,052 (85.71%) | 2 | 2 | 2 | 1 | 10 | 0 | 0 | 0 | 0 | 0 |
| [gridinlinebase](focused/gridinlinebase.json.gz) on `gridbaseside` (recorded trees) | 2,616 / 3,052 (85.71%) | 2,652 / 3,052 (86.89%) | 36 | 0 | 28 | 0 | 233 | 0 | 0 | 0 | 0 | 0 |
| [skippedtext](focused/skippedtext.json.gz) on `serviceworkers` (recorded trees) | 458 / 736 (62.23%) | 459 / 736 (62.36%) | 1 | 0 | 1 | 0 | 2 | 1 | 0 | 0 | 0 | 0 |
| [skippedresize](focused/skippedresize.json.gz) on `skippedtext` (recorded trees) | 459 / 736 (62.36%) | 460 / 736 (62.50%) | 1 | 0 | 1 | 0 | 2 | 2 | 0 | 0 | 0 | 0 |
| [svgpathanimate](focused/svgpathanimate.json.gz) on `serviceworkers` (recorded trees) | 566 / 947 (59.77%) | 589 / 947 (62.20%) | 23 | 0 | 10 | 0 | 27 | 0 | 0 | 0 | 0 | 0 |
| [windowstopped](focused/windowstopped.json.gz) on `rtcdatachannels` (recorded trees) | 459 / 732 (62.70%) | 459 / 732 (62.70%) | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [zoomattribute – zoomtypedom](focused/zoomtypedom.json.gz) on `rtcdatachannels` (recorded trees) | 2,100 / 2,862 (73.38%) | 2,172 / 2,862 (75.89%) | 73 | 1 | 44 | 0 | 199 | 0 | 0 | 0 | 0 | 0 |
| [clientids – controlledprefetch](focused/controlledprefetch.json.gz) on `workerrequestbody` (recorded trees) | 3,368 / 4,264 (78.99%) | 3,409 / 4,264 (79.95%) | 42 | 1 | 36 | 0 | 224 | 3 | 1 | 0 | 0 | 2 |
| [webtransport – webtransportstats](focused/webtransportstats.json.gz) on `workerrequestbody` (recorded trees) | 1,287 / 2,054 (62.66%) | 1,418 / 2,054 (69.04%) | 132 | 1 | 56 | 1 | 1,276 | 2 | 0 | 0 | 1 | 0 |
| [moduleserviceworker – brokenbody](focused/brokenbody.json.gz) on `controlledprefetch` (recorded trees) | 3,409 / 4,264 (79.95%) | 3,443 / 4,264 (80.75%) | 37 | 3 | 29 | 2 | 127 | 39 | 0 | 0 | 4 | 0 |
| [masktransform](focused/masktransform.json.gz) on `rtcenable` (recorded trees) | 620 / 864 (71.76%) | 620 / 864 (71.76%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [georgiandigit – querytransition](focused/querytransition.json.gz) on `masktransform` (recorded trees) | 10,911 / 13,596 (80.25%) | 10,962 / 13,596 (80.63%) | 51 | 0 | 47 | 0 | 73 | 0 | 0 | 0 | 0 | 0 |
| [teeclose](focused/teeclose.json.gz) on `screenshotimages` (recorded trees) | 506 / 555 (91.17%) | 506 / 555 (91.17%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [stylemove](focused/stylemove.json.gz) on `teeclose` (recorded trees) | 1,108 / 1,627 (68.10%) | 1,110 / 1,627 (68.22%) | 2 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| [streamstopped](focused/streamstopped.json.gz) on `windowstopped` (recorded trees) | 1,537 / 2,135 (71.99%) | 1,538 / 2,135 (72.04%) | 3 | 2 | 3 | 0 | 17 | 19 | 1 | 1 | 3 | 0 |
| [fieldsizing](focused/fieldsizing.json.gz) on `screenshotimages` (recorded trees) | 1,619 / 1,946 (83.20%) | 1,622 / 1,946 (83.35%) | 4 | 1 | 4 | 1 | 119 | 0 | 0 | 0 | 0 | 0 |
| [wdlatestframe](focused/wdlatestframe.json.gz) on `rtcdatachannels` (recorded trees) | 1,510 / 3,324 (45.43%) | 1,510 / 3,324 (45.43%) | 1 | 1 | 1 | 0 | 1 | 4 | 0 | 0 | 2 | 0 |
| [wdinputprompt](focused/wdinputprompt.json.gz) on `wdlatestframe` (recorded trees) | 1,510 / 3,324 (45.43%) | 1,511 / 3,324 (45.46%) | 2 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 2 | 0 |
| [exitpipelineinput](focused/exitpipelineinput.json.gz) on `screenshotimages` (recorded trees) | 914 / 2,106 (43.40%) | 913 / 2,106 (43.35%) | 0 | 1 | 0 | 0 | 1 | 8 | 0 | 0 | 0 | 1 |
| [wdframefocus](focused/wdframefocus.json.gz) on `exitpipelineinput` (recorded trees) | 913 / 2,106 (43.35%) | 917 / 2,106 (43.54%) | 5 | 1 | 3 | 0 | 13 | 0 | 0 | 0 | 1 | 1 |
| [rtccandidate – rtcsdpchecks](focused/rtcsdpchecks.json.gz) on `rtcenable` (recorded trees) | 426 / 1,463 (29.12%) | 435 / 1,463 (29.73%) | 9 | 0 | 7 | 0 | 107 | 0 | 0 | 0 | 0 | 0 |
| [tasksignal – posttask](focused/posttask.json.gz) on `rtcdatachannels` (recorded trees) | 764 / 1,267 (60.30%) | 863 / 1,267 (68.11%) | 99 | 0 | 0 | 0 | 272 | 0 | 0 | 0 | 3 | 5 |
| [autostatechange](focused/autostatechange.json.gz) on `opaqueorigins` (recorded trees) | 1,426 / 2,118 (67.33%) | 1,432 / 2,118 (67.61%) | 7 | 1 | 6 | 0 | 14 | 0 | 0 | 0 | 0 | 1 |
| [beaconmixed](focused/beaconmixed.json.gz) on `opaqueorigins` (recorded trees) | 488 / 685 (71.24%) | 492 / 685 (71.82%) | 4 | 0 | 4 | 0 | 5 | 1 | 0 | 0 | 0 | 0 |
| [fontfaceuse](focused/fontfaceuse.json.gz) on `opaqueorigins` (recorded trees) | 1,417 / 2,233 (63.46%) | 1,421 / 2,233 (63.64%) | 4 | 0 | 3 | 0 | 3 | 4 | 0 | 0 | 0 | 0 |
| [maplikeget – highlightpaint](focused/highlightpaint.json.gz) on `zoomtypedom` (recorded trees) | 1,632 / 2,502 (65.23%) | 1,749 / 2,502 (69.90%) | 120 | 3 | 72 | 0 | 157 | 0 | 0 | 0 | 0 | 0 |
| [svgtransforms](focused/svgtransforms.json.gz) on `rtcdatachannels` (recorded trees) | 1,528 / 2,371 (64.45%) | 1,538 / 2,371 (64.87%) | 10 | 0 | 9 | 0 | 240 | 0 | 0 | 0 | 0 | 0 |
| [svgtransformmatrix](focused/svgtransformmatrix.json.gz) on `svgtransforms` (recorded trees) | 1,538 / 2,371 (64.87%) | 1,538 / 2,371 (64.87%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svginertcopy – svgindividualtransforms](focused/svgindividualtransforms.json.gz) on `workerfetchbody` (recorded trees) | 2,106 / 3,348 (62.90%) | 2,136 / 3,348 (63.80%) | 34 | 4 | 20 | 0 | 81 | 0 | 0 | 0 | 0 | 0 |
| [effectallowed](focused/effectallowed.json.gz) on `windowstopped` (recorded trees) | 330 / 906 (36.42%) | 331 / 906 (36.53%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [getdataurl](focused/getdataurl.json.gz) on `effectallowed` (recorded trees) | 331 / 906 (36.53%) | 330 / 906 (36.42%) | 0 | 1 | 0 | 0 | 7 | 0 | 0 | 0 | 1 | 0 |
| [dragevent](focused/dragevent.json.gz) on `getdataurl` (recorded trees) | 330 / 906 (36.42%) | 333 / 906 (36.75%) | 3 | 0 | 2 | 0 | 186 | 0 | 0 | 0 | 0 | 0 |
| [dragsession](focused/dragsession.json.gz) on `dragevent` (recorded trees) | 333 / 906 (36.75%) | 478 / 906 (52.76%) | 145 | 0 | 13 | 0 | 169 | 1 | 0 | 0 | 0 | 0 |
| [dragselection](focused/dragselection.json.gz) on `dragsession` (recorded trees) | 478 / 906 (52.76%) | 483 / 906 (53.31%) | 5 | 0 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [selectafterdrag](focused/selectafterdrag.json.gz) on `dragselection` (recorded trees) | 483 / 906 (53.31%) | 483 / 906 (53.31%) | 1 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 2 | 0 |
| [resourceobserver – timingschemes](focused/timingschemes.json.gz) on `controlledprefetch` (recorded trees) | 1,181 / 1,567 (75.37%) | 1,198 / 1,567 (76.45%) | 19 | 2 | 11 | 2 | 965 | 2 | 0 | 0 | 0 | 0 |
| [shadowtreescroll – danglingtarget](focused/danglingtarget.json.gz) on `opaqueorigins` (recorded trees) | 2,021 / 3,010 (67.14%) | 2,032 / 3,010 (67.51%) | 12 | 1 | 6 | 1 | 25 | 2 | 0 | 0 | 3 | 0 |
| [largestpaint](focused/largestpaint.json.gz) on `rtcdatachannels` (recorded trees) | 311 / 539 (57.70%) | 373 / 539 (69.20%) | 62 | 0 | 57 | 0 | 106 | 0 | 0 | 0 | 10 | 37 |
| [largestpaintsource](focused/largestpaintsource.json.gz) on `largestpaint` (recorded trees) | 373 / 539 (69.20%) | 374 / 539 (69.39%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [containertiming](focused/containertiming.json.gz) on `rtcdatachannels` (recorded trees) | 235 / 310 (75.81%) | 267 / 310 (86.13%) | 32 | 0 | 0 | 0 | 32 | 0 | 0 | 0 | 1 | 0 |
| [visualviewport](focused/visualviewport.json.gz) on `rtcdatachannels` (recorded trees) | 208 / 279 (74.55%) | 234 / 279 (83.87%) | 26 | 0 | 24 | 0 | 81 | 0 | 0 | 0 | 4 | 0 |
| [textfillcolor](focused/textfillcolor.json.gz) on `rtcdatachannels` (recorded trees) | 266 / 309 (86.08%) | 282 / 309 (91.26%) | 16 | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [compositionevent](focused/compositionevent.json.gz) on `rtcdatachannels` (recorded trees) | 183 / 243 (75.31%) | 184 / 243 (75.72%) | 1 | 0 | 1 | 0 | 22 | 0 | 0 | 0 | 0 | 0 |
| [imagenullsource](focused/imagenullsource.json.gz) on `largestpaintsource` (recorded trees) | 198 / 268 (73.88%) | 199 / 268 (74.25%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [sharedviews – atomics](focused/atomics.json.gz) on `rtcdatachannels` (recorded trees) | 5,113 / 6,971 (73.35%) | 5,249 / 6,971 (75.30%) | 136 | 0 | 123 | 0 | 497 | 5 | 0 | 0 | 0 | 0 |
| [compatprefs](focused/compatprefs.json.gz) | 249 / 279 (89.25%) | 249 / 279 (89.25%) | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [svgimagesize](focused/svgimagesize.json.gz) | 63 / 109 (57.80%) | 63 / 109 (57.80%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [scrollpadding – forceloadattop](focused/forceloadattop.json.gz) | 417 / 2,489 (16.75%) | 796 / 2,489 (31.98%) | 384 | 5 | 300 | 3 | 2,048 | 6 | 0 | 0 | 4 | 2 |
| [permissionchange](focused/permissionchange.json.gz) on `opaqueorigins` (recorded trees) | 442 / 873 (50.63%) | 447 / 873 (51.20%) | 5 | 0 | 0 | 0 | 10 | 0 | 0 | 0 | 0 | 0 |
| [storageaccess](focused/storageaccess.json.gz) on `permissionchange` (recorded trees) | 447 / 873 (51.20%) | 454 / 873 (52.00%) | 7 | 0 | 7 | 0 | 72 | 0 | 0 | 0 | 1 | 0 |
| [websocketh2 – websocketorder](focused/websocketorder.json.gz) on `rtcdatachannels` (recorded trees) | 1,758 / 2,613 (67.28%) | 1,884 / 2,613 (72.10%) | 127 | 1 | 125 | 1 | 200 | 2 | 0 | 1 | 17 | 1 |
| [inactivetasks](focused/inactivetasks.json.gz) on `websocketorder` (recorded trees) | 2,283 / 3,094 (73.79%) | 2,283 / 3,094 (73.79%) | 2 | 2 | 2 | 2 | 4 | 3 | 0 | 0 | 0 | 0 |
| [workerclients – authcache](focused/authcache.json.gz) on `brokenbody` (recorded trees) | 2,481 / 3,593 (69.05%) | 2,535 / 3,593 (70.55%) | 55 | 1 | 30 | 0 | 175 | 3 | 0 | 1 | 1 | 1 |
| [compatworkers](focused/compatworkers.json.gz) on `authcache` (recorded trees) | 779 / 991 (78.61%) | 781 / 991 (78.81%) | 3 | 1 | 1 | 0 | 9 | 7 | 0 | 0 | 0 | 1 |
| [execcopycut – focusselection](focused/focusselection.json.gz) on `compatprefs` (recorded trees) | 1,282 / 2,002 (64.04%) | 1,293 / 2,002 (64.59%) | 12 | 1 | 3 | 0 | 315 | 1 | 0 | 0 | 0 | 0 |
| [barprop](focused/barprop.json.gz) on `compatprefs` (recorded trees) | 146 / 204 (71.57%) | 155 / 204 (75.98%) | 10 | 1 | 10 | 0 | 237 | 1 | 0 | 0 | 0 | 0 |
| [frameunload – visibilityhandler](focused/visibilityhandler.json.gz) on `compatprefs` (recorded trees) | 1,464 / 2,272 (64.44%) | 1,468 / 2,272 (64.61%) | 8 | 4 | 5 | 3 | 98 | 2 | 0 | 1 | 1 | 2 |
| [compatcsp – javascripturltarget](focused/javascripturltarget.json.gz) | 1,882 / 3,221 (58.43%) | 1,910 / 3,221 (59.30%) | 31 | 3 | 19 | 2 | 85 | 9 | 0 | 0 | 3 | 0 |
| [weblocksthread – weblocksnames](focused/weblocksnames.json.gz) | 10 / 402 (2.49%) | 84 / 402 (20.90%) | 74 | 0 | 62 | 0 | 432 | 0 | 0 | 0 | 2 | 0 |
| [trackstate – canvascapture](focused/canvascapture.json.gz) on `workerfetchbody` (recorded trees) | 724 / 2,161 (33.50%) | 738 / 2,161 (34.15%) | 14 | 0 | 11 | 0 | 126 | 0 | 0 | 0 | 4 | 0 |
| [mediadevicespref](focused/mediadevicespref.json.gz) on `canvascapture` (recorded trees) | 738 / 2,161 (34.15%) | 739 / 2,161 (34.20%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [capturepermission – capturedeviceids](focused/capturedeviceids.json.gz) on `mediadevicespref` (recorded trees) | 739 / 2,161 (34.20%) | 742 / 2,161 (34.34%) | 5 | 2 | 2 | 0 | 29 | 4 | 0 | 0 | 1 | 0 |
| [dropwdframepaint](focused/dropwdframepaint.json.gz) on `svgimagesize` (recorded trees) | 666 / 1,206 (55.22%) | 667 / 1,206 (55.31%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [opfsstorage – opfssync](focused/opfssync.json.gz) | 1,262 / 1,560 (80.90%) | 1,338 / 1,560 (85.77%) | 77 | 1 | 52 | 1 | 780 | 2 | 0 | 0 | 0 | 3 |
| [animatetransform](focused/animatetransform.json.gz) on `svgtransformmatrix` (recorded trees) | 2,277 / 3,235 (70.39%) | 2,281 / 3,235 (70.51%) | 4 | 0 | 4 | 0 | 27 | 0 | 0 | 0 | 0 | 0 |
| [svgctm](focused/svgctm.json.gz) on `animatetransform` (recorded trees) | 2,298 / 3,235 (71.04%) | 2,303 / 3,235 (71.19%) | 5 | 0 | 4 | 0 | 60 | 0 | 0 | 0 | 0 | 0 |
| [animatemotion](focused/animatemotion.json.gz) on `svgctm` (recorded trees) | 2,286 / 3,235 (70.66%) | 2,318 / 3,235 (71.65%) | 32 | 0 | 17 | 0 | 102 | 0 | 0 | 0 | 0 | 0 |
| [currenttranslate](focused/currenttranslate.json.gz) on `animatemotion` (recorded trees) | 2,318 / 3,235 (71.65%) | 2,322 / 3,235 (71.78%) | 4 | 0 | 3 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [currentscale](focused/currentscale.json.gz) on `currenttranslate` (recorded trees) | 2,322 / 3,235 (71.78%) | 2,324 / 3,235 (71.84%) | 2 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [svgindividualbounds](focused/svgindividualbounds.json.gz) on `currentscale` (recorded trees) | 2,906 / 4,145 (70.11%) | 2,906 / 4,145 (70.11%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgcomputedtransform](focused/svgcomputedtransform.json.gz) on `svgindividualbounds` (recorded trees) | 2,906 / 4,145 (70.11%) | 2,932 / 4,145 (70.74%) | 26 | 0 | 17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [anchorinterpolate](focused/anchorinterpolate.json.gz) on `forceloadattop` (recorded trees) | 1,856 / 2,651 (70.01%) | 1,863 / 2,651 (70.28%) | 7 | 0 | 7 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [anchortransforms – optionmeasure](focused/optionmeasure.json.gz) on `anchorinterpolate` (recorded trees) | 1,863 / 2,651 (70.28%) | 2,006 / 2,651 (75.67%) | 143 | 0 | 123 | 0 | 133 | 0 | 0 | 0 | 0 | 0 |
| [shadowoffset – backdroplayout](focused/backdroplayout.json.gz) on `optionmeasure` (recorded trees) | 2,006 / 2,651 (75.67%) | 2,067 / 2,651 (77.97%) | 61 | 0 | 39 | 0 | 490 | 1 | 0 | 0 | 0 | 0 |
| [counterhidden – floatnegativemargin](focused/floatnegativemargin.json.gz) on `opfssync` (recorded trees) | 3 / 182 (1.65%) | 179 / 182 (98.35%) | 179 | 3 | 139 | 0 | 19 | 0 | 0 | 0 | 0 | 0 |
| [emptylinkheader – linkheadermodulepreload](focused/linkheadermodulepreload.json.gz) on `svgimagesize` (recorded trees) | 1,209 / 2,082 (58.07%) | 1,210 / 2,082 (58.12%) | 2 | 1 | 2 | 0 | 21 | 1 | 0 | 0 | 0 | 0 |
| [wasmmoduleclone](focused/wasmmoduleclone.json.gz) on `linkheadermodulepreload` (recorded trees) | 1,210 / 2,082 (58.12%) | 1,225 / 2,082 (58.84%) | 15 | 0 | 8 | 0 | 31 | 13 | 0 | 0 | 1 | 0 |
| [workerframetick – offscreentransfer](focused/offscreentransfer.json.gz) on `wasmmoduleclone` (recorded trees) | 1,225 / 2,082 (58.84%) | 1,234 / 2,082 (59.27%) | 9 | 0 | 4 | 0 | 21 | 7 | 0 | 0 | 2 | 0 |
| [htmllang – canvaslang](focused/canvaslang.json.gz) on `offscreentransfer` (recorded trees) | 1,234 / 2,082 (59.27%) | 1,251 / 2,082 (60.09%) | 17 | 0 | 2 | 0 | 18 | 0 | 0 | 0 | 0 | 0 |
| [linkheaderprefetch](focused/linkheaderprefetch.json.gz) on `canvaslang` (recorded trees) | 1,251 / 2,082 (60.09%) | 1,252 / 2,082 (60.13%) | 2 | 1 | 0 | 1 | 2 | 2 | 0 | 0 | 0 | 0 |
| [originagentcluster](focused/originagentcluster.json.gz) on `wasmmoduleclone` (recorded trees) | 1,049 / 1,628 (64.43%) | 1,120 / 1,628 (68.80%) | 71 | 0 | 0 | 0 | 312 | 4 | 0 | 0 | 0 | 0 |
| [innertextblocks – selectionspaces](focused/selectionspaces.json.gz) on `focusselection` (recorded trees) | 1,294 / 1,922 (67.33%) | 1,303 / 1,922 (67.79%) | 9 | 0 | 3 | 0 | 28 | 0 | 0 | 0 | 0 | 0 |
| [dropevents – drophtml](focused/drophtml.json.gz) on `weblocksnames` (recorded trees) | 1,199 / 1,814 (66.10%) | 1,199 / 1,814 (66.10%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [colrlayers](focused/colrlayers.json.gz) on `svgimagesize` (recorded trees) | 2,391 / 3,364 (71.08%) | 2,391 / 3,364 (71.08%) | 0 | 0 | 0 | 0 | 5 | 3 | 0 | 0 | 0 | 0 |
| [fontpalette](focused/fontpalette.json.gz) on `colrlayers` (recorded trees) | 2,391 / 3,364 (71.08%) | 2,415 / 3,364 (71.79%) | 26 | 2 | 24 | 0 | 174 | 1 | 0 | 0 | 0 | 0 |
| [colrpaint](focused/colrpaint.json.gz) on `fontpalette` (recorded trees) | 2,505 / 3,476 (72.07%) | 2,505 / 3,476 (72.07%) | 0 | 0 | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 |
| [fonttech](focused/fonttech.json.gz) on `colrpaint` (recorded trees) | 2,505 / 3,476 (72.07%) | 2,507 / 3,476 (72.12%) | 2 | 0 | 2 | 0 | 14 | 3 | 0 | 0 | 0 | 0 |
| [palettemix](focused/palettemix.json.gz) on `fonttech` (recorded trees) | 1,274 / 1,560 (81.67%) | 1,277 / 1,560 (81.86%) | 3 | 0 | 0 | 0 | 145 | 8 | 0 | 0 | 0 | 0 |
| [palettemixanim](focused/palettemixanim.json.gz) on `palettemix` (recorded trees) | 1,277 / 1,560 (81.86%) | 1,277 / 1,560 (81.86%) | 0 | 0 | 0 | 0 | 42 | 1 | 0 | 0 | 0 | 0 |
| [canvaspalette](focused/canvaspalette.json.gz) on `svgimagesize` (recorded trees) | 3,150 / 4,306 (73.15%) | 3,150 / 4,306 (73.15%) | 0 | 0 | 0 | 0 | 37 | 12 | 0 | 0 | 0 | 0 |
| [canvasglyphalpha](focused/canvasglyphalpha.json.gz) on `canvaspalette` (recorded trees) | 3,150 / 4,306 (73.15%) | 3,150 / 4,306 (73.15%) | 0 | 0 | 0 | 0 | 12 | 44 | 0 | 0 | 0 | 0 |
| [reportonlyonce – reporttoonce](focused/reporttoonce.json.gz) on `compatworkers` (recorded trees) | 776 / 1,104 (70.29%) | 782 / 1,104 (70.83%) | 6 | 0 | 3 | 0 | 6 | 0 | 0 | 0 | 0 | 1 |
| [widgetcsp](focused/widgetcsp.json.gz) on `querytransition` (recorded trees) | 780 / 1,152 (67.71%) | 781 / 1,152 (67.80%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [emptyselect](focused/emptyselect.json.gz) on `widgetcsp` (recorded trees) | 781 / 1,152 (67.80%) | 782 / 1,152 (67.88%) | 4 | 3 | 2 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| [selectcontain](focused/selectcontain.json.gz) on `emptyselect` (recorded trees) | 782 / 1,152 (67.88%) | 788 / 1,152 (68.40%) | 7 | 1 | 5 | 0 | 1 | 1 | 0 | 0 | 1 | 0 |
| [locationhandling](focused/locationhandling.json.gz) on `svgimagesize` (recorded trees) | 1,799 / 2,410 (74.65%) | 1,802 / 2,410 (74.77%) | 4 | 1 | 4 | 0 | 6 | 1 | 0 | 0 | 3 | 0 |
| [loadingpush](focused/loadingpush.json.gz) on `locationhandling` (recorded trees) | 1,802 / 2,410 (74.77%) | 1,809 / 2,410 (75.06%) | 7 | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 0 | 1 |
| [markerrestyle](focused/markerrestyle.json.gz) on `svgimagesize` (recorded trees) | 2,759 / 3,562 (77.46%) | 2,762 / 3,562 (77.54%) | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgtransformredraw](focused/svgtransformredraw.json.gz) on `svgcomputedtransform` (recorded trees) | 2,932 / 4,145 (70.74%) | 2,932 / 4,145 (70.74%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [markerdirection](focused/markerdirection.json.gz) on `workerfetchbody` (recorded trees) | 1,273 / 2,079 (61.23%) | 1,273 / 2,079 (61.23%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [markervertices](focused/markervertices.json.gz) on `markerdirection` (recorded trees) | 1,273 / 2,079 (61.23%) | 1,281 / 2,079 (61.62%) | 8 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [markerbounds](focused/markerbounds.json.gz) on `markervertices` (recorded trees) | 1,281 / 2,079 (61.62%) | 1,283 / 2,079 (61.71%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [markerhalfturn](focused/markerhalfturn.json.gz) on `markerbounds` (recorded trees) | 1,283 / 2,079 (61.71%) | 1,284 / 2,079 (61.76%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gridcontentsize](focused/gridcontentsize.json.gz) on `zoomtypedom` (recorded trees) | 5,256 / 6,529 (80.50%) | 5,262 / 6,529 (80.59%) | 6 | 0 | 2 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [gridrepeatlimits](focused/gridrepeatlimits.json.gz) on `gridcontentsize` (recorded trees) | 5,262 / 6,529 (80.59%) | 5,262 / 6,529 (80.59%) | 2 | 2 | 1 | 1 | 4 | 2 | 0 | 0 | 0 | 0 |
| [gridreplacedheight](focused/gridreplacedheight.json.gz) on `gridrepeatlimits` (recorded trees) | 5,265 / 6,529 (80.64%) | 5,264 / 6,529 (80.62%) | 1 | 2 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gridblockbasis](focused/gridblockbasis.json.gz) on `gridreplacedheight` (recorded trees) | 5,264 / 6,529 (80.62%) | 5,271 / 6,529 (80.73%) | 9 | 2 | 5 | 1 | 3 | 8 | 0 | 0 | 0 | 0 |
| [gridblockside](focused/gridblockside.json.gz) on `svgimagesize` (recorded trees) | 3,029 / 3,456 (87.64%) | 3,037 / 3,456 (87.88%) | 8 | 0 | 7 | 0 | 16 | 1 | 0 | 0 | 0 | 0 |
| [gridfirstsize](focused/gridfirstsize.json.gz) on `gridblockside` (recorded trees) | 3,037 / 3,456 (87.88%) | 3,044 / 3,456 (88.08%) | 7 | 0 | 6 | 0 | 15 | 0 | 0 | 0 | 0 | 0 |
| [trackselection – indexedsetter](focused/indexedsetter.json.gz) on `rtcdatachannels` (recorded trees) | 687 / 1,387 (49.53%) | 692 / 1,387 (49.89%) | 7 | 2 | 7 | 1 | 8 | 3 | 0 | 0 | 0 | 0 |
| [cueclass – mediaduration](focused/mediaduration.json.gz) on `indexedsetter` (recorded trees) | 692 / 1,387 (49.89%) | 703 / 1,387 (50.68%) | 11 | 0 | 1 | 0 | 136 | 1 | 0 | 0 | 10 | 0 |
| [canvasemoji – canvasjoinedemoji](focused/canvasjoinedemoji.json.gz) on `canvasglyphalpha` (recorded trees) | 3,550 / 4,856 (73.11%) | 3,551 / 4,856 (73.13%) | 1 | 0 | 1 | 0 | 8 | 43 | 0 | 0 | 0 | 0 |
| [webkitautofill – javascriptbaseurl](focused/javascriptbaseurl.json.gz) on `capturedeviceids` (recorded trees) | 3,688 / 5,256 (70.17%) | 3,868 / 5,256 (73.59%) | 181 | 1 | 153 | 0 | 1,273 | 15 | 0 | 0 | 15 | 1 |
| [inlinestylecopy](focused/inlinestylecopy.json.gz) on `svgimagesize` (recorded trees) | 1,882 / 2,280 (82.54%) | 1,882 / 2,280 (82.54%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [canvasfontpalette](focused/canvasfontpalette.json.gz) on `fonttech` (recorded trees) | 3,585 / 4,874 (73.55%) | 3,585 / 4,874 (73.55%) | 0 | 0 | 0 | 0 | 24 | 31 | 0 | 0 | 0 | 0 |
| [cellbaseline](focused/cellbaseline.json.gz) on `rtcdatachannels` (recorded trees) | 1,436 / 1,678 (85.58%) | 1,437 / 1,678 (85.64%) | 1 | 0 | 0 | 0 | 16 | 0 | 0 | 0 | 0 | 0 |
| [enumerablekeys](focused/enumerablekeys.json.gz) on `rtcdatachannels` (recorded trees) | 384 / 673 (57.06%) | 384 / 673 (57.06%) | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [navigationcorp](focused/navigationcorp.json.gz) on `compatworkers` (recorded trees) | 421 / 595 (70.76%) | 416 / 595 (69.92%) | 0 | 5 | 0 | 2 | 8 | 5 | 0 | 0 | 0 | 0 |
| [namespacelock](focused/namespacelock.json.gz) on `querytransition` (recorded trees) | 3,078 / 3,551 (86.68%) | 3,076 / 3,551 (86.62%) | 0 | 2 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| [idlecallbacks – eventtiming](focused/eventtiming.json.gz) on `svgimagesize` (recorded trees) | 2,397 / 3,791 (63.23%) | 2,493 / 3,791 (65.76%) | 96 | 0 | 63 | 0 | 179 | 0 | 0 | 0 | 3 | 3 |
| [compatservertiming](focused/compatservertiming.json.gz) on `svgimagesize` (recorded trees) | 83 / 188 (44.15%) | 83 / 188 (44.15%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [compatserviceworkers – compatflexbox](focused/compatflexbox.json.gz) on `svgimagesize` (recorded trees) | 2,321 / 2,834 (81.90%) | 2,323 / 2,834 (81.97%) | 3 | 1 | 2 | 1 | 3 | 4 | 0 | 0 | 0 | 1 |
| [variadicimports](focused/variadicimports.json.gz) on `opfssync` (recorded trees) | 116 / 138 (84.06%) | 115 / 138 (83.33%) | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gridrowbaseline](focused/gridrowbaseline.json.gz) on `svgimagesize` (recorded trees) | 4,773 / 5,645 (84.55%) | 4,779 / 5,645 (84.66%) | 6 | 0 | 2 | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [flexscrollbase](focused/flexscrollbase.json.gz) on `gridrowbaseline` (recorded trees) | 4,779 / 5,645 (84.66%) | 4,783 / 5,645 (84.73%) | 4 | 0 | 4 | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [svgcopycsp](focused/svgcopycsp.json.gz) on `svgtransformredraw` (recorded trees) | 2,006 / 2,793 (71.82%) | 2,006 / 2,793 (71.82%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgboxpref](focused/svgboxpref.json.gz) on `svgcopycsp` (recorded trees) | 2,006 / 2,793 (71.82%) | 2,006 / 2,793 (71.82%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgpercenttransform](focused/svgpercenttransform.json.gz) on `svgboxpref` (recorded trees) | 2,006 / 2,793 (71.82%) | 2,021 / 2,793 (72.36%) | 15 | 0 | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgcsstransform](focused/svgcsstransform.json.gz) on `svgpercenttransform` (recorded trees) | 2,021 / 2,793 (72.36%) | 2,021 / 2,793 (72.36%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtcsendlimit](focused/rtcsendlimit.json.gz) on `svgimagesize` (recorded trees) | 58 / 430 (13.49%) | 58 / 430 (13.49%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtclibwebrtc](focused/rtclibwebrtc.json.gz) on `rtcsendlimit` (recorded trees) | 58 / 430 (13.49%) | 58 / 430 (13.49%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtcupdate](focused/rtcupdate.json.gz) on `rtclibwebrtc` (recorded trees) | 58 / 430 (13.49%) | 61 / 430 (14.19%) | 3 | 0 | 2 | 0 | 35 | 0 | 0 | 0 | 1 | 0 |
| [rtcnomination](focused/rtcnomination.json.gz) on `rtcupdate` (recorded trees) | 52 / 430 (12.09%) | 53 / 430 (12.33%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| [rtcbuffer](focused/rtcbuffer.json.gz) on `rtcnomination` (recorded trees) | 53 / 430 (12.33%) | 54 / 430 (12.56%) | 1 | 0 | 1 | 0 | 21 | 0 | 0 | 0 | 0 | 0 |
| [shadowdocument – adoptedstylesheets](focused/adoptedstylesheets.json.gz) on `dropwdframepaint` (recorded trees) | 1,679 / 2,339 (71.78%) | 1,707 / 2,339 (72.98%) | 28 | 0 | 19 | 0 | 107 | 0 | 0 | 0 | 0 | 1 |
| [webdriverwidgetroot](focused/webdriverwidgetroot.json.gz) on `dropwdframepaint` (recorded trees) | 28 / 44 (63.64%) | 28 / 44 (63.64%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [sharedids](focused/sharedids.json.gz) on `capturedeviceids` (recorded trees) | 91 / 670 (13.58%) | 92 / 670 (13.73%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [textmetricsorder](focused/textmetricsorder.json.gz) on `svgimagesize` (recorded trees) | 3,091 / 4,209 (73.44%) | 3,103 / 4,209 (73.72%) | 12 | 0 | 12 | 0 | 61 | 0 | 0 | 0 | 0 | 0 |
| [textrunbounds](focused/textrunbounds.json.gz) on `textmetricsorder` (recorded trees) | 3,103 / 4,209 (73.72%) | 3,103 / 4,209 (73.72%) | 0 | 0 | 0 | 0 | 0 | 37 | 0 | 0 | 0 | 0 |
| [fieldsetdisplay](focused/fieldsetdisplay.json.gz) on `capturedeviceids` (recorded trees) | 2,550 / 3,641 (70.04%) | 2,556 / 3,641 (70.20%) | 6 | 0 | 5 | 0 | 11 | 0 | 0 | 0 | 0 | 0 |
| [mediarecorder](focused/mediarecorder.json.gz) on `capturedeviceids` (recorded trees) | 742 / 2,161 (34.34%) | 815 / 2,161 (37.71%) | 73 | 0 | 54 | 0 | 582 | 0 | 0 | 0 | 0 | 0 |
| [svgposter – quirksbodyscroll](focused/quirksbodyscroll.json.gz) | 24,136 / 31,064 (77.70%) | 24,464 / 31,064 (78.75%) | 330 | 2 | 279 | 1 | 1,474 | 2 | 0 | 0 | 0 | 0 |
| [columnflexswitch](focused/columnflexswitch.json.gz) | 1,886 / 2,203 (85.61%) | 1,887 / 2,203 (85.66%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [bidibreak](focused/bidibreak.json.gz) on `svgcsstransform` (recorded trees) | 1,733 / 2,604 (66.55%) | 1,736 / 2,604 (66.67%) | 3 | 0 | 1 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| [uprightisolate](focused/uprightisolate.json.gz) on `bidibreak` (recorded trees) | 1,736 / 2,604 (66.67%) | 1,736 / 2,604 (66.67%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [blobsliceurl – blobslicestream](focused/blobslicestream.json.gz) on `svgcsstransform` (recorded trees) | 282 / 380 (74.21%) | 282 / 380 (74.21%) | 0 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [decimalmismatch](focused/decimalmismatch.json.gz) on `svgcsstransform` (recorded trees) | 581 / 840 (69.17%) | 581 / 840 (69.17%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [drawimageclip](focused/drawimageclip.json.gz) on `svgcsstransform` (recorded trees) | 499 / 927 (53.83%) | 500 / 927 (53.94%) | 1 | 0 | 1 | 0 | 11 | 0 | 0 | 0 | 0 | 0 |
| [hasshadowroot](focused/hasshadowroot.json.gz) on `mediarecorder` (recorded trees) | 1,653 / 2,125 (77.79%) | 1,653 / 2,125 (77.79%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [replacementrestyle](focused/replacementrestyle.json.gz) on `hasshadowroot` (recorded trees) | 1,653 / 2,125 (77.79%) | 1,653 / 2,125 (77.79%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [hasfiltermarks](focused/hasfiltermarks.json.gz) on `replacementrestyle` (recorded trees) | 1,653 / 2,125 (77.79%) | 1,653 / 2,125 (77.79%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [keyframecustomnames – detachedanimations](focused/detachedanimations.json.gz) on `quirksbodyscroll` (recorded trees) | 2,580 / 3,474 (74.27%) | 2,580 / 3,474 (74.27%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [linkparse](focused/linkparse.json.gz) on `svgcsstransform` (recorded trees) | 1,781 / 2,413 (73.81%) | 1,781 / 2,413 (73.81%) | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [sheetorder](focused/sheetorder.json.gz) on `linkparse` (recorded trees) | 1,781 / 2,413 (73.81%) | 1,781 / 2,413 (73.81%) | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| [neverinvalid](focused/neverinvalid.json.gz) on `mediarecorder` (recorded trees) | 1,266 / 1,876 (67.48%) | 1,265 / 1,876 (67.43%) | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 | 0 |
| [openreferrer – popupname](focused/popupname.json.gz) on `svgcsstransform` (recorded trees) | 1,391 / 2,143 (64.91%) | 1,403 / 2,143 (65.47%) | 14 | 2 | 11 | 0 | 60 | 3 | 0 | 0 | 1 | 1 |
| [patternlinear](focused/patternlinear.json.gz) on `mediarecorder` (recorded trees) | 200 / 224 (89.29%) | 200 / 224 (89.29%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [popstate – optionevents](focused/optionevents.json.gz) on `dropwdframepaint` (recorded trees) | 1,934 / 2,649 (73.01%) | 1,950 / 2,649 (73.61%) | 18 | 2 | 16 | 2 | 26 | 4 | 0 | 0 | 1 | 0 |
| [redirectlimit](focused/redirectlimit.json.gz) on `opfssync` (recorded trees) | 569 / 801 (71.04%) | 569 / 801 (71.04%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [redirectcount](focused/redirectcount.json.gz) on `redirectlimit` (recorded trees) | 569 / 801 (71.04%) | 569 / 801 (71.04%) | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [rowspanattribute](focused/rowspanattribute.json.gz) on `mediarecorder` (recorded trees) | 739 / 810 (91.23%) | 739 / 810 (91.23%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [siblinginvalidation](focused/siblinginvalidation.json.gz) on `svgcsstransform` (recorded trees) | 5,000 / 6,133 (81.53%) | 4,999 / 6,133 (81.51%) | 0 | 1 | 0 | 0 | 2 | 7 | 0 | 0 | 1 | 0 |
| [stickyinline](focused/stickyinline.json.gz) on `svgcsstransform` (recorded trees) | 854 / 1,081 (79.00%) | 858 / 1,081 (79.37%) | 5 | 1 | 5 | 0 | 3 | 1 | 0 | 0 | 0 | 0 |
| [stickytable](focused/stickytable.json.gz) on `stickyinline` (recorded trees) | 858 / 1,081 (79.37%) | 862 / 1,081 (79.74%) | 5 | 1 | 5 | 0 | 2 | 1 | 0 | 0 | 0 | 0 |
| [stickyoversized](focused/stickyoversized.json.gz) on `stickytable` (recorded trees) | 862 / 1,081 (79.74%) | 866 / 1,081 (80.11%) | 4 | 0 | 3 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [stickyintransform](focused/stickyintransform.json.gz) on `stickyoversized` (recorded trees) | 866 / 1,081 (80.11%) | 866 / 1,081 (80.11%) | 1 | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| [stickyfixed](focused/stickyfixed.json.gz) on `stickyintransform` (recorded trees) | 866 / 1,081 (80.11%) | 870 / 1,081 (80.48%) | 4 | 0 | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [stickycontentbox](focused/stickycontentbox.json.gz) on `stickyfixed` (recorded trees) | 870 / 1,081 (80.48%) | 871 / 1,081 (80.57%) | 2 | 1 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [stickypadding](focused/stickypadding.json.gz) on `stickycontentbox` (recorded trees) | 871 / 1,081 (80.57%) | 876 / 1,081 (81.04%) | 5 | 0 | 4 | 0 | 146 | 0 | 0 | 0 | 0 | 0 |
| [subgridrelease – flowkeywords](focused/flowkeywords.json.gz) on `mediarecorder` (recorded trees) | 3,923 / 4,425 (88.66%) | 3,950 / 4,425 (89.27%) | 28 | 1 | 1 | 1 | 232 | 0 | 0 | 0 | 0 | 0 |
| [timerclear](focused/timerclear.json.gz) on `svgcsstransform` (recorded trees) | 2,445 / 2,834 (86.27%) | 2,445 / 2,834 (86.27%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtctransports](focused/rtctransports.json.gz) on `rtcbuffer` (recorded trees) | 63 / 430 (14.65%) | 68 / 430 (15.81%) | 5 | 0 | 4 | 0 | 78 | 1 | 0 | 0 | 1 | 0 |
| [rtcselectedpair](focused/rtcselectedpair.json.gz) on `rtctransports` (recorded trees) | 68 / 430 (15.81%) | 70 / 430 (16.28%) | 2 | 0 | 1 | 0 | 33 | 0 | 0 | 0 | 1 | 0 |
| [rtcchannelid](focused/rtcchannelid.json.gz) on `rtcselectedpair` (recorded trees) | 70 / 430 (16.28%) | 70 / 430 (16.28%) | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [rtcmaxmessagesize](focused/rtcmaxmessagesize.json.gz) on `rtcchannelid` (recorded trees) | 70 / 430 (16.28%) | 71 / 430 (16.51%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| [rtcgeneratecertificate](focused/rtcgeneratecertificate.json.gz) on `rtcmaxmessagesize` (recorded trees) | 71 / 430 (16.51%) | 72 / 430 (16.74%) | 1 | 0 | 1 | 0 | 34 | 0 | 0 | 0 | 0 | 0 |
| [rtcremotecertificates](focused/rtcremotecertificates.json.gz) on `rtcgeneratecertificate` (recorded trees) | 72 / 430 (16.74%) | 72 / 430 (16.74%) | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 1 |
| [rtccertificateclone](focused/rtccertificateclone.json.gz) on `rtcremotecertificates` (recorded trees) | 72 / 430 (16.74%) | 73 / 430 (16.98%) | 1 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [rtcicerestart](focused/rtcicerestart.json.gz) on `rtccertificateclone` (recorded trees) | 73 / 430 (16.98%) | 74 / 430 (17.21%) | 1 | 0 | 1 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [rtcgetstats](focused/rtcgetstats.json.gz) on `rtcicerestart` (recorded trees) | 74 / 430 (17.21%) | 77 / 430 (17.91%) | 3 | 0 | 2 | 0 | 31 | 0 | 0 | 0 | 0 | 0 |
| [rtcdatachanneltransfer](focused/rtcdatachanneltransfer.json.gz) on `rtcgetstats` (recorded trees) | 77 / 430 (17.91%) | 80 / 430 (18.60%) | 3 | 0 | 1 | 0 | 48 | 0 | 0 | 0 | 0 | 1 |
| [rtccsp](focused/rtccsp.json.gz) on `rtcdatachanneltransfer` (recorded trees) | 80 / 430 (18.60%) | 82 / 430 (19.07%) | 2 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 1 | 0 |
| [rtcdtlsfailure](focused/rtcdtlsfailure.json.gz) on `rtccsp` (recorded trees) | 82 / 430 (19.07%) | 83 / 430 (19.30%) | 1 | 0 | 1 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [rtcunload](focused/rtcunload.json.gz) on `rtcdtlsfailure` (recorded trees) | 83 / 430 (19.30%) | 85 / 430 (19.77%) | 2 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 1 |
| [rtcansweredids](focused/rtcansweredids.json.gz) on `rtcunload` (recorded trees) | 85 / 430 (19.77%) | 86 / 430 (20.00%) | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 1 | 0 |
| [rtcrelayonly](focused/rtcrelayonly.json.gz) on `rtcansweredids` (recorded trees) | 86 / 430 (20.00%) | 86 / 430 (20.00%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [rtcpranswer](focused/rtcpranswer.json.gz) on `rtcrelayonly` (recorded trees) | 86 / 430 (20.00%) | 87 / 430 (20.23%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [messageportstart](focused/messageportstart.json.gz) on `rtcpranswer` (recorded trees) | 87 / 430 (20.23%) | 87 / 430 (20.23%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| [rtcrestartanswer](focused/rtcrestartanswer.json.gz) on `messageportstart` (recorded trees) | 87 / 430 (20.23%) | 87 / 430 (20.23%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtcmediasections](focused/rtcmediasections.json.gz) on `rtcrestartanswer` (recorded trees) | 87 / 430 (20.23%) | 87 / 430 (20.23%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [rtclibtransports](focused/rtclibtransports.json.gz) on `rtcmediasections` (recorded trees) | 88 / 430 (20.47%) | 88 / 430 (20.47%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| [rtcreusedid – rtcdtlsrole](focused/rtcdtlsrole.json.gz) on `rtclibtransports` (recorded trees) | 101 / 430 (23.49%) | 102 / 430 (23.72%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [observerinitorder – rtclibplatforms](focused/rtclibplatforms.json.gz) on `rtcdtlsrole` (recorded trees) | 1,113 / 1,678 (66.33%) | 1,113 / 1,678 (66.33%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [compattable](focused/compattable.json.gz) on `svgcsstransform` (recorded trees) | 2,978 / 3,678 (80.97%) | 2,978 / 3,678 (80.97%) | 3 | 3 | 2 | 1 | 7 | 23 | 0 | 0 | 5 | 0 |
| [sharedtextsearch – findscroll](focused/findscroll.json.gz) on `svgcsstransform` (recorded trees) | 554 / 793 (69.86%) | 554 / 793 (69.86%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [inheritcontroller – partitionedcaches](focused/partitionedcaches.json.gz) on `svgcsstransform` (recorded trees) | 10,693 / 13,651 (78.33%) | 10,766 / 13,651 (78.87%) | 82 | 9 | 52 | 3 | 224 | 87 | 0 | 1 | 2 | 4 |
| [historysandbox – remotenavigation](focused/remotenavigation.json.gz) on `svgcsstransform` (recorded trees) | 1,860 / 2,326 (79.97%) | 1,882 / 2,326 (80.91%) | 25 | 3 | 17 | 2 | 45 | 3 | 0 | 0 | 0 | 0 |
| [numberkeys – selectkeys](focused/selectkeys.json.gz) on `svgcsstransform` (recorded trees) | 3,469 / 4,384 (79.13%) | 3,473 / 4,384 (79.22%) | 4 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [inertlinks – connectionallowlistnavigation](focused/connectionallowlistnavigation.json.gz) on `svgcsstransform` (recorded trees) | 3,479 / 4,343 (80.11%) | 3,506 / 4,343 (80.73%) | 33 | 6 | 2 | 3 | 170 | 17 | 0 | 0 | 3 | 1 |
| [connectionallowlistclient](focused/connectionallowlistclient.json.gz) on `connectionallowlistnavigation` (recorded trees) | 651 / 820 (79.39%) | 648 / 820 (79.02%) | 2 | 5 | 0 | 3 | 2 | 8 | 0 | 0 | 1 | 0 |
| [workerendmessages](focused/workerendmessages.json.gz) on `partitionedcaches` (recorded trees) | 1,392 / 1,677 (83.01%) | 1,391 / 1,677 (82.95%) | 0 | 1 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| [svgtexture](focused/svgtexture.json.gz) on `compressedteximage3d` (recorded trees) | 734 / 1,008 (72.82%) | 734 / 1,008 (72.82%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [editingattributes – emptysystemid](focused/emptysystemid.json.gz) on `svgcsstransform` (recorded trees) | 3,860 / 5,117 (75.43%) | 3,899 / 5,117 (76.20%) | 40 | 1 | 28 | 0 | 1,568 | 1 | 0 | 0 | 0 | 0 |
| [measuredirection](focused/measuredirection.json.gz) on `textrunbounds` (recorded trees) | 3,103 / 4,209 (73.72%) | 3,106 / 4,209 (73.79%) | 3 | 0 | 3 | 0 | 33 | 25 | 0 | 0 | 0 | 0 |
| [capturerange](focused/capturerange.json.gz) on `rtclibtransports` (recorded trees) | 96 / 425 (22.59%) | 96 / 425 (22.59%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [streamencoder](focused/streamencoder.json.gz) on `capturerange` (recorded trees) | 96 / 425 (22.59%) | 96 / 425 (22.59%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [nestedfixedreuse](focused/nestedfixedreuse.json.gz) on `mediarecorder` (recorded trees) | 2,854 / 3,298 (86.54%) | 2,854 / 3,298 (86.54%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [overconstrainederror – playtimeupdate](focused/playtimeupdate.json.gz) on `mediarecorder` (recorded trees) | 905 / 2,161 (41.88%) | 921 / 2,161 (42.62%) | 16 | 0 | 2 | 0 | 211 | 1 | 0 | 0 | 0 | 0 |
| [unscaledimages](focused/unscaledimages.json.gz) on `opfssync` (recorded trees) | 3,539 / 5,626 (62.90%) | 3,539 / 5,626 (62.90%) | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [sharedfont](focused/sharedfont.json.gz) on `svgcsstransform` (recorded trees) | 3,996 / 5,538 (72.16%) | 3,999 / 5,538 (72.21%) | 3 | 0 | 1 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| [textemphasis](focused/textemphasis.json.gz) on `svgcsstransform` (recorded trees) | 690 / 1,053 (65.53%) | 698 / 1,053 (66.29%) | 8 | 0 | 3 | 0 | 70 | 0 | 0 | 0 | 0 | 0 |
| [margintrim](focused/margintrim.json.gz) on `svgcsstransform` (recorded trees) | 11,026 / 13,365 (82.50%) | 11,078 / 13,365 (82.89%) | 53 | 1 | 41 | 0 | 42 | 1 | 0 | 0 | 0 | 0 |
| [animatedscreenshot – viewtransitionpaint](focused/viewtransitionpaint.json.gz) on `svgcsstransform` (recorded trees) | 1,402 / 2,217 (63.24%) | 1,727 / 2,217 (77.90%) | 325 | 0 | 303 | 0 | 476 | 2 | 0 | 0 | 2 | 6 |
| [viewtransitionrule – traversalswap](focused/traversalswap.json.gz) on `viewtransitionpaint` (recorded trees) | 1,727 / 2,217 (77.90%) | 1,801 / 2,217 (81.24%) | 76 | 2 | 72 | 1 | 115 | 0 | 0 | 0 | 1 | 0 |
| [viewtransitioninput](focused/viewtransitioninput.json.gz) on `traversalswap` (recorded trees) | 1,801 / 2,217 (81.24%) | 1,803 / 2,217 (81.33%) | 3 | 1 | 2 | 1 | 6 | 0 | 0 | 0 | 0 | 0 |
| [topanchormode](focused/topanchormode.json.gz) on `timerclear` (recorded trees) | 1,077 / 1,261 (85.41%) | 1,077 / 1,261 (85.41%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rtciceservers – removedroot](focused/removedroot.json.gz) | 4,167 / 5,537 (75.26%) | 4,167 / 5,537 (75.26%) | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| [ellipsisfallback – autospacebreak](focused/autospacebreak.json.gz) on `columnflexswitch` (recorded trees) | 2,613 / 3,736 (69.94%) | 2,614 / 3,736 (69.97%) | 1 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 | 0 |
| [borderpixelcentres](focused/borderpixelcentres.json.gz) on `unscaledimages` (recorded trees) | 3,540 / 5,626 (62.92%) | 3,541 / 5,626 (62.94%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [capturerevoked – captureprompts](focused/captureprompts.json.gz) on `playtimeupdate` (recorded trees) | 921 / 2,161 (42.62%) | 920 / 2,161 (42.57%) | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 | 0 |
| [columnstatic](focused/columnstatic.json.gz) on `svgcsstransform` (recorded trees) | 2,241 / 2,478 (90.44%) | 2,241 / 2,478 (90.44%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [cookiecontext](focused/cookiecontext.json.gz) on `partitionedcaches` (recorded trees) | 2,501 / 3,372 (74.17%) | 2,500 / 3,372 (74.14%) | 1 | 2 | 1 | 1 | 4 | 3 | 0 | 0 | 1 | 0 |
| [typedomprecision – finitetiles](focused/finitetiles.json.gz) on `columnflexswitch` (recorded trees) | 1,008 / 1,224 (82.35%) | 1,008 / 1,224 (82.35%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [movechildren](focused/movechildren.json.gz) on `timerclear` (recorded trees) | 1,137 / 1,422 (79.96%) | 1,138 / 1,422 (80.03%) | 1 | 0 | 0 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| [hasdependencies](focused/hasdependencies.json.gz) on `movechildren` (recorded trees) | 1,743 / 2,225 (78.34%) | 1,743 / 2,225 (78.34%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [textcombine](focused/textcombine.json.gz) on `columnflexswitch` (recorded trees) | 35 / 71 (49.30%) | 54 / 71 (76.06%) | 19 | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [textcombinenarrow](focused/textcombinenarrow.json.gz) on `textcombine` (recorded trees) | 54 / 71 (76.06%) | 57 / 71 (80.28%) | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [hoverremoved](focused/hoverremoved.json.gz) on `textcombinenarrow` (recorded trees) | 767 / 1,509 (50.83%) | 775 / 1,509 (51.36%) | 8 | 0 | 6 | 0 | 99 | 0 | 0 | 0 | 0 | 0 |
| [cursorendkey – keyestimates](focused/keyestimates.json.gz) on `mediarecorder` (recorded trees) | 802 / 827 (96.98%) | 802 / 827 (96.98%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mouseafterremoval](focused/mouseafterremoval.json.gz) on `hoverremoved` (recorded trees) | 775 / 1,509 (51.36%) | 778 / 1,509 (51.56%) | 3 | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [layouthover](focused/layouthover.json.gz) on `mouseafterremoval` (recorded trees) | 778 / 1,509 (51.56%) | 792 / 1,509 (52.49%) | 14 | 0 | 2 | 0 | 60 | 4 | 0 | 0 | 0 | 0 |
| [renderedlegend](focused/renderedlegend.json.gz) on `fieldsetdisplay` (recorded trees) | 2,556 / 3,641 (70.20%) | 2,580 / 3,641 (70.86%) | 24 | 0 | 15 | 0 | 94 | 1 | 0 | 0 | 0 | 0 |
| [legendbordergap](focused/legendbordergap.json.gz) on `renderedlegend` (recorded trees) | 2,580 / 3,641 (70.86%) | 2,589 / 3,641 (71.11%) | 9 | 0 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [downloadoffer – linkdownload](focused/linkdownload.json.gz) on `svgcsstransform` (recorded trees) | 1,819 / 2,228 (81.64%) | 1,831 / 2,228 (82.18%) | 17 | 5 | 9 | 2 | 36 | 33 | 0 | 0 | 1 | 0 |
| [mathunfloated – mathlinegap](focused/mathlinegap.json.gz) on `timerclear` (recorded trees) | 2,185 / 2,493 (87.65%) | 2,187 / 2,493 (87.73%) | 2 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [mediasignatures – opaquescripts](focused/opaquescripts.json.gz) on `partitionedcaches` (recorded trees) | 3,514 / 4,719 (74.46%) | 3,521 / 4,719 (74.61%) | 10 | 3 | 2 | 2 | 98 | 5 | 0 | 0 | 1 | 0 |
| [floatlinegap – pathsubpathstart](focused/pathsubpathstart.json.gz) on `quirksbodyscroll` (recorded trees) | 3,979 / 4,439 (89.64%) | 3,979 / 4,439 (89.64%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [percentminimum](focused/percentminimum.json.gz) on `legendbordergap` (recorded trees) | 3,747 / 4,826 (77.64%) | 3,749 / 4,826 (77.68%) | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [grouptransformbox – perspectivebox](focused/perspectivebox.json.gz) on `columnflexswitch` (recorded trees) | 2,580 / 3,474 (74.27%) | 2,580 / 3,474 (74.27%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [portclose – portclosesame](focused/portclosesame.json.gz) on `mediarecorder` (recorded trees) | 194 / 240 (80.83%) | 194 / 240 (80.83%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [ratioinline](focused/ratioinline.json.gz) on `ratiofloor` (recorded trees) | 3,750 / 4,826 (77.70%) | 3,767 / 4,826 (78.06%) | 17 | 0 | 15 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [ratiominimum](focused/ratiominimum.json.gz) on `ratioinline` (recorded trees) | 3,767 / 4,826 (78.06%) | 3,782 / 4,826 (78.37%) | 15 | 0 | 12 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [ratioabspos](focused/ratioabspos.json.gz) on `ratiominimum` (recorded trees) | 3,782 / 4,826 (78.37%) | 3,787 / 4,826 (78.47%) | 5 | 0 | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [ratiolimits](focused/ratiolimits.json.gz) on `ratioabspos` (recorded trees) | 3,787 / 4,826 (78.47%) | 3,801 / 4,826 (78.76%) | 14 | 0 | 14 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [ratioflexbox](focused/ratioflexbox.json.gz) on `ratiolimits` (recorded trees) | 3,801 / 4,826 (78.76%) | 3,803 / 4,826 (78.80%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [ratiogrid](focused/ratiogrid.json.gz) on `ratioflexbox` (recorded trees) | 3,803 / 4,826 (78.80%) | 3,808 / 4,826 (78.91%) | 5 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [ratioitem](focused/ratioitem.json.gz) on `ratiogrid` (recorded trees) | 3,808 / 4,826 (78.91%) | 3,816 / 4,826 (79.07%) | 8 | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rubylayout](focused/rubylayout.json.gz) on `uprightisolate` (recorded trees) | 1,736 / 2,604 (66.67%) | 1,860 / 2,604 (71.43%) | 128 | 4 | 35 | 2 | 71 | 7 | 0 | 0 | 0 | 0 |
| [rubyposition](focused/rubyposition.json.gz) on `rubylayout` (recorded trees) | 1,860 / 2,604 (71.43%) | 1,865 / 2,604 (71.62%) | 5 | 0 | 3 | 0 | 22 | 0 | 0 | 0 | 0 | 0 |
| [rubyalign](focused/rubyalign.json.gz) on `rubyposition` (recorded trees) | 1,865 / 2,604 (71.62%) | 1,869 / 2,604 (71.77%) | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rubyhidden](focused/rubyhidden.json.gz) on `rubyalign` (recorded trees) | 1,869 / 2,604 (71.77%) | 1,874 / 2,604 (71.97%) | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [rubydecoration](focused/rubydecoration.json.gz) on `rubyhidden` (recorded trees) | 1,874 / 2,604 (71.97%) | 1,875 / 2,604 (72.00%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [partitionedcookies – storageaccessdefault](focused/storageaccessdefault.json.gz) on `cookiecontext` (recorded trees) | 2,500 / 3,372 (74.14%) | 2,519 / 3,372 (74.70%) | 23 | 4 | 15 | 1 | 47 | 8 | 0 | 0 | 2 | 0 |
| [samesitecookies](focused/samesitecookies.json.gz) on `storageaccessdefault` (recorded trees) | 1,353 / 1,701 (79.54%) | 1,357 / 1,701 (79.78%) | 7 | 3 | 2 | 2 | 31 | 6 | 0 | 0 | 2 | 0 |
| [samesitelaxdefault](focused/samesitelaxdefault.json.gz) on `samesitecookies` (recorded trees) | 1,357 / 1,701 (79.78%) | 1,355 / 1,701 (79.66%) | 3 | 5 | 2 | 3 | 18 | 11 | 0 | 0 | 1 | 0 |
| [anywherebesidefloat – selectionwrapline](focused/selectionwrapline.json.gz) on `quirksbodyscroll` (recorded trees) | 3,979 / 4,439 (89.64%) | 3,979 / 4,439 (89.64%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [skippedlayout](focused/skippedlayout.json.gz) on `topanchormode` (recorded trees) | 1,796 / 2,198 (81.71%) | 1,798 / 2,198 (81.80%) | 2 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [svgcanvas](focused/svgcanvas.json.gz) on `svgtexture` (recorded trees) | 734 / 1,007 (72.89%) | 740 / 1,007 (73.49%) | 6 | 0 | 3 | 0 | 9 | 0 | 0 | 0 | 0 | 0 |
| [textcountprefix – xmlspacecollapse](focused/xmlspacecollapse.json.gz) on `columnflexswitch` (recorded trees) | 2,580 / 3,474 (74.27%) | 2,580 / 3,474 (74.27%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [navigationpref – historylisturls](focused/historylisturls.json.gz) on `topanchormode` (recorded trees) | 1,016 / 1,182 (85.96%) | 1,017 / 1,182 (86.04%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [skippedauto](focused/skippedauto.json.gz) on `skippedlayout` (recorded trees) | 1,798 / 2,198 (81.80%) | 1,806 / 2,198 (82.17%) | 8 | 0 | 6 | 0 | 13 | 0 | 0 | 0 | 0 | 0 |
| [openerpolicy – inheritedopenerpolicy](focused/inheritedopenerpolicy.json.gz) on `popupname` (recorded trees) | 1,403 / 2,143 (65.47%) | 1,491 / 2,143 (69.58%) | 91 | 3 | 80 | 1 | 294 | 10 | 0 | 0 | 0 | 0 |
| [openerpolicyreports – isolatedattribute](focused/isolatedattribute.json.gz) on `inheritedopenerpolicy` (recorded trees) | 1,491 / 2,143 (69.58%) | 1,507 / 2,143 (70.32%) | 19 | 3 | 18 | 2 | 62 | 5 | 0 | 0 | 3 | 0 |
| [openerpolicyreportallowlist](focused/openerpolicyreportallowlist.json.gz) on `isolatedattribute` (recorded trees) | 370 / 562 (65.84%) | 370 / 562 (65.84%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [svgclientrects – svgintersection](focused/svgintersection.json.gz) on `topanchormode` (recorded trees) | 4,657 / 5,801 (80.28%) | 4,692 / 5,801 (80.88%) | 35 | 0 | 26 | 0 | 818 | 0 | 0 | 0 | 1 | 0 |
| [svgserializelate](focused/svgserializelate.json.gz) on `svgintersection` (recorded trees) | 2,170 / 3,064 (70.82%) | 2,169 / 3,064 (70.79%) | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| [hittestcull](focused/hittestcull.json.gz) on `svgserializelate` (recorded trees) | 1,089 / 1,607 (67.77%) | 1,088 / 1,607 (67.70%) | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| [hittestindex](focused/hittestindex.json.gz) on `hittestcull` (recorded trees) | 1,088 / 1,607 (67.70%) | 1,088 / 1,607 (67.70%) | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [columnquirkheight – markerspanrow](focused/markerspanrow.json.gz) on `hittestindex` (recorded trees) | 4,016 / 4,439 (90.47%) | 4,016 / 4,439 (90.47%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [useragentgecko](focused/useragentgecko.json.gz) on `markerspanrow` (recorded trees) | 611 / 793 (77.05%) | 611 / 793 (77.05%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [webkitgradientline – navigationconnection](focused/navigationconnection.json.gz) on `topanchormode` (recorded trees) | 10,339 / 13,509 (76.53%) | 10,524 / 13,509 (77.90%) | 193 | 8 | 157 | 7 | 741 | 44 | 0 | 0 | 4 | 1 |
| [viewportdirtyroot – roundedlineheight](focused/roundedlineheight.json.gz) on `topanchormode` (recorded trees) | 12,266 / 14,995 (81.80%) | 12,581 / 14,995 (83.90%) | 325 | 10 | 268 | 9 | 168 | 6 | 0 | 0 | 0 | 0 |
| [randominmedia – clonedbaseurl](focused/clonedbaseurl.json.gz) on `topanchormode` (recorded trees) | 10,763 / 14,073 (76.48%) | 10,819 / 14,073 (76.88%) | 61 | 5 | 36 | 4 | 139 | 17 | 0 | 1 | 2 | 2 |
| [checkvisibilityauto](focused/checkvisibilityauto.json.gz) on `skippedauto` (recorded trees) | 1,806 / 2,198 (82.17%) | 1,811 / 2,198 (82.39%) | 5 | 0 | 2 | 0 | 10 | 0 | 0 | 0 | 0 | 0 |
| [softhyphen](focused/softhyphen.json.gz) on `topanchormode` (recorded trees) | 15,658 / 18,507 (84.61%) | 15,673 / 18,507 (84.69%) | 16 | 1 | 13 | 1 | 6 | 0 | 0 | 0 | 0 | 0 |
| [hyphensproperty](focused/hyphensproperty.json.gz) on `softhyphen` (recorded trees) | 15,673 / 18,507 (84.69%) | 15,689 / 18,507 (84.77%) | 16 | 0 | 11 | 0 | 278 | 0 | 0 | 0 | 0 | 0 |
| [svgclipinline – capsgroupcheck](focused/capsgroupcheck.json.gz) | 2,577 / 3,512 (73.38%) | 2,578 / 3,512 (73.41%) | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [bidicontrolfont](focused/bidicontrolfont.json.gz) on `hyphensproperty` (recorded trees) | 2,536 / 2,845 (89.14%) | 2,538 / 2,845 (89.21%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [unitfontrange](focused/unitfontrange.json.gz) on `topanchormode` (recorded trees) | 863 / 1,214 (71.09%) | 865 / 1,214 (71.25%) | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [backgroundcliptext](focused/backgroundcliptext.json.gz) on `topanchormode` (recorded trees) | 2,302 / 2,627 (87.63%) | 2,311 / 2,627 (87.97%) | 9 | 0 | 6 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [imagealttext](focused/imagealttext.json.gz) on `topanchormode` (recorded trees) | 1,115 / 1,299 (85.84%) | 1,122 / 1,299 (86.37%) | 7 | 0 | 4 | 0 | 12 | 1 | 0 | 0 | 0 | 0 |
| [inputimagecontent](focused/inputimagecontent.json.gz) on `imagealttext` (recorded trees) | 450 / 548 (82.12%) | 451 / 548 (82.30%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [restorefontsize](focused/restorefontsize.json.gz) on `topanchormode` (recorded trees) | 2,699 / 3,612 (74.72%) | 2,700 / 3,612 (74.75%) | 1 | 0 | 1 | 0 | 287 | 0 | 0 | 0 | 0 | 0 |
| [designmode](focused/designmode.json.gz) on `restorefontsize` (recorded trees) | 2,700 / 3,612 (74.75%) | 2,703 / 3,612 (74.83%) | 3 | 0 | 0 | 0 | 100 | 7 | 0 | 0 | 1 | 0 |
| [caretkeys](focused/caretkeys.json.gz) on `designmode` (recorded trees) | 2,703 / 3,612 (74.83%) | 2,708 / 3,612 (74.97%) | 5 | 0 | 3 | 0 | 48 | 0 | 0 | 0 | 0 | 1 |
| [linkedges](focused/linkedges.json.gz) on `caretkeys` (recorded trees) | 2,708 / 3,612 (74.97%) | 2,718 / 3,612 (75.25%) | 10 | 0 | 0 | 0 | 335 | 1 | 0 | 0 | 0 | 0 |
| [editableselectors](focused/editableselectors.json.gz) on `linkedges` (recorded trees) | 4,075 / 5,431 (75.03%) | 4,076 / 5,431 (75.05%) | 1 | 0 | 1 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [fontwithoutsize](focused/fontwithoutsize.json.gz) on `editableselectors` (recorded trees) | 4,080 / 5,430 (75.14%) | 4,080 / 5,430 (75.14%) | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [joinformatting](focused/joinformatting.json.gz) on `fontwithoutsize` (recorded trees) | 4,080 / 5,430 (75.14%) | 4,082 / 5,430 (75.17%) | 2 | 0 | 0 | 0 | 82 | 0 | 0 | 0 | 0 | 0 |
| [svguseexternal](focused/svguseexternal.json.gz) on `joinformatting` (recorded trees) | 1,265 / 1,932 (65.48%) | 1,277 / 1,932 (66.10%) | 12 | 0 | 8 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [webdrivermoves](focused/webdrivermoves.json.gz) on `svguseexternal` (recorded trees) | 1,619 / 2,835 (57.11%) | 1,619 / 2,835 (57.11%) | 0 | 0 | 0 | 0 | 32 | 0 | 0 | 0 | 0 | 0 |
| [svgusexlink](focused/svgusexlink.json.gz) on `topanchormode` (recorded trees) | 1,114 / 1,681 (66.27%) | 1,116 / 1,681 (66.39%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgusetarget – svgusecycle](focused/svgusecycle.json.gz) on `svgusexlink` (recorded trees) | 1,116 / 1,681 (66.39%) | 1,116 / 1,681 (66.39%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgviewtimeline](focused/svgviewtimeline.json.gz) on `svgintersection` (recorded trees) | 3,817 / 4,937 (77.31%) | 3,819 / 4,937 (77.35%) | 2 | 0 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [hiddenscroll](focused/hiddenscroll.json.gz) on `hyphensproperty` (recorded trees) | 2,839 / 5,421 (52.37%) | 2,840 / 5,421 (52.39%) | 4 | 3 | 2 | 1 | 3 | 3 | 0 | 0 | 1 | 0 |
| [firstletterfloat](focused/firstletterfloat.json.gz) on `hyphensproperty` (recorded trees) | 5,005 / 5,705 (87.73%) | 5,006 / 5,705 (87.75%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [accentcolor](focused/accentcolor.json.gz) on `hyphensproperty` (recorded trees) | 4,202 / 5,128 (81.94%) | 4,211 / 5,128 (82.12%) | 9 | 0 | 8 | 0 | 238 | 1 | 0 | 0 | 0 | 0 |
| [appearancenone](focused/appearancenone.json.gz) on `accentcolor` (recorded trees) | 4,416 / 5,388 (81.96%) | 4,432 / 5,388 (82.26%) | 16 | 0 | 15 | 0 | 463 | 1 | 0 | 0 | 0 | 0 |
| [checkablestretch](focused/checkablestretch.json.gz) on `appearancenone` (recorded trees) | 1,141 / 1,256 (90.84%) | 1,143 / 1,256 (91.00%) | 3 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [controlsnamespace – expectnolinkedresources](focused/expectnolinkedresources.json.gz) on `appearancenone` (recorded trees) | 9,767 / 10,095 (96.75%) | 9,946 / 10,095 (98.52%) | 182 | 3 | 143 | 1 | 549 | 16 | 0 | 0 | 1 | 0 |
| [hangingpunctuation – lazyunicoderange](focused/lazyunicoderange.json.gz) on `capsgroupcheck` (recorded trees) | 6,695 / 8,147 (82.18%) | 7,168 / 8,147 (87.98%) | 486 | 13 | 182 | 7 | 2,078 | 3 | 0 | 0 | 0 | 0 |
| [quotedfontface – pagedescriptorlist](focused/pagedescriptorlist.json.gz) on `lazyunicoderange` (recorded trees) | 7,282 / 8,290 (87.84%) | 7,293 / 8,290 (87.97%) | 12 | 1 | 3 | 0 | 612 | 4 | 0 | 0 | 0 | 0 |
| [anywhereboundary – systemfontlonghands](focused/systemfontlonghands.json.gz) on `pagedescriptorlist` (recorded trees) | 2,688 / 3,162 (85.01%) | 2,696 / 3,162 (85.26%) | 8 | 0 | 5 | 0 | 10 | 1 | 0 | 0 | 0 | 0 |
| [highlightcolormix – lineendkerning](focused/lineendkerning.json.gz) on `systemfontlonghands` (recorded trees) | 7,380 / 8,633 (85.49%) | 7,381 / 8,633 (85.50%) | 3 | 2 | 1 | 0 | 4 | 2 | 0 | 0 | 1 | 0 |
| [mergetextruns](focused/mergetextruns.json.gz) on `firstletterfloat` (recorded trees) | 7,793 / 10,015 (77.81%) | 7,793 / 10,015 (77.81%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [joinslices](focused/joinslices.json.gz) on `mergetextruns` (recorded trees) | 5,615 / 7,298 (76.94%) | 5,615 / 7,298 (76.94%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [skipink](focused/skipink.json.gz) on `topanchormode` (recorded trees) | 16,004 / 18,934 (84.53%) | 16,020 / 18,934 (84.61%) | 16 | 0 | 13 | 0 | 19 | 0 | 0 | 0 | 0 | 0 |
| [skipinkcache](focused/skipinkcache.json.gz) on `skipink` (recorded trees) | 16,522 / 18,934 (87.26%) | 16,522 / 18,934 (87.26%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [visitedlinks](focused/visitedlinks.json.gz) on `hyphensproperty` (recorded trees) | 1,475 / 1,732 (85.16%) | 1,486 / 1,732 (85.80%) | 12 | 1 | 8 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| [visitedhighlights](focused/visitedhighlights.json.gz) on `visitedlinks` (recorded trees) | 2,128 / 2,367 (89.90%) | 2,131 / 2,367 (90.03%) | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [listbox](focused/listbox.json.gz) on `expectnolinkedresources` (recorded trees) | 543 / 814 (66.71%) | 552 / 814 (67.81%) | 9 | 0 | 4 | 0 | 39 | 7 | 0 | 0 | 0 | 0 |
| [contentalttext – selectedcontent](focused/selectedcontent.json.gz) on `listbox` (recorded trees) | 10,935 / 13,031 (83.92%) | 11,032 / 13,031 (84.66%) | 98 | 1 | 24 | 0 | 269 | 2 | 0 | 0 | 0 | 0 |
| [plainbuttonlook](focused/plainbuttonlook.json.gz) on `meterappearance` (recorded trees) | 496 / 615 (80.65%) | 504 / 615 (81.95%) | 8 | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [activebuttons](focused/activebuttons.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [analysersilence](focused/analysersilence.json.gz) on `hyphensproperty` (recorded trees) | 204 / 363 (56.20%) | 204 / 363 (56.20%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [animationend – permissionspolicyheader](focused/permissionspolicyheader.json.gz) on `firstletterfloat` (recorded trees) | 1,318 / 2,054 (64.17%) | 1,597 / 2,054 (77.75%) | 282 | 3 | 215 | 3 | 2,479 | 11 | 0 | 0 | 2 | 1 |
| [capturerevokeorigin](focused/capturerevokeorigin.json.gz) on `hyphensproperty` (recorded trees) | 934 / 2,161 (43.22%) | 934 / 2,161 (43.22%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| [captureindicatorredraw](focused/captureindicatorredraw.json.gz) on `capturerevokeorigin` (recorded trees) | 934 / 2,161 (43.22%) | 935 / 2,161 (43.27%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| [captureindicatortime](focused/captureindicatortime.json.gz) on `captureindicatorredraw` (recorded trees) | 935 / 2,161 (43.27%) | 934 / 2,161 (43.22%) | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 2 | 1 |
| [captureclonesource](focused/captureclonesource.json.gz) on `captureindicatortime` (recorded trees) | 934 / 2,161 (43.22%) | 934 / 2,161 (43.22%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| [capturerelinquish](focused/capturerelinquish.json.gz) on `captureclonesource` (recorded trees) | 934 / 2,161 (43.22%) | 934 / 2,161 (43.22%) | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 2 | 0 |
| [capturepromptredraw](focused/capturepromptredraw.json.gz) on `capturerelinquish` (recorded trees) | 934 / 2,161 (43.22%) | 934 / 2,161 (43.22%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| [captureoneprompt](focused/captureoneprompt.json.gz) on `capturepromptredraw` (recorded trees) | 934 / 2,161 (43.22%) | 934 / 2,161 (43.22%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [capturedevicename](focused/capturedevicename.json.gz) on `captureoneprompt` (recorded trees) | 934 / 2,161 (43.22%) | 934 / 2,161 (43.22%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [capturedframes – rtch264](focused/rtch264.json.gz) on `rtcrtpsources` (recorded trees) | 483 / 774 (62.40%) | 490 / 774 (63.31%) | 7 | 0 | 7 | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [cues](focused/cues.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [waveshaper](focused/waveshaper.json.gz) on `firstletterfloat` (recorded trees) | 0 / 7 (0.00%) | 7 / 7 (100.00%) | 7 | 0 | 7 | 0 | 69 | 3 | 0 | 0 | 0 | 0 |
| [audioparams](focused/audioparams.json.gz) on `firstletterfloat` (recorded trees) | 0 / 4 (0.00%) | 4 / 4 (100.00%) | 4 | 0 | 4 | 0 | 34 | 5 | 0 | 0 | 0 | 0 |
| [audionodes](focused/audionodes.json.gz) on `firstletterfloat` (recorded trees) | 0 / 31 (0.00%) | 31 / 31 (100.00%) | 31 | 0 | 26 | 0 | 145 | 0 | 0 | 0 | 0 | 0 |
| [scriptprocessor](focused/scriptprocessor.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [audioworklet](focused/audioworklet.json.gz) on `firstletterfloat` (recorded trees) | 0 / 38 (0.00%) | 38 / 38 (100.00%) | 38 | 0 | 34 | 0 | 139 | 0 | 0 | 0 | 0 | 0 |
| [mediapolicy](focused/mediapolicy.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [livemedia](focused/livemedia.json.gz) on `firstletterfloat` (recorded trees) | 0 / 15 (0.00%) | 15 / 15 (100.00%) | 15 | 0 | 2 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| [videocallbacks](focused/videocallbacks.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 25 | 0 | 0 | 0 | 0 | 0 |
| [mediasource](focused/mediasource.json.gz) on `firstletterfloat` (recorded trees) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 0 | 5 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [clearkey](focused/clearkey.json.gz) on `firstletterfloat` (recorded trees) | 0 / 10 (0.00%) | 10 / 10 (100.00%) | 10 | 0 | 10 | 0 | 18 | 0 | 0 | 0 | 0 | 0 |
| [audiocodecs – mediacapabilities](focused/mediacapabilities.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 32 | 0 | 0 | 0 | 0 | 0 |
| [audiosession](focused/audiosession.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [artwork – speech](focused/speech.json.gz) on `firstletterfloat` (recorded trees) | 0 / 6 (0.00%) | 3 / 6 (50.00%) | 3 | 0 | 3 | 0 | 25 | 0 | 0 | 0 | 0 | 0 |
| [imagecapture](focused/imagecapture.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 3 | 0 | 22 | 0 | 0 | 0 | 0 | 0 |
| [encodedtransform – rootingfixes](focused/rootingfixes.json.gz) on `permissionspolicyheader` (recorded trees) | 1,597 / 2,054 (77.75%) | 1,705 / 2,054 (83.01%) | 109 | 1 | 62 | 0 | 788 | 132 | 0 | 0 | 0 | 0 |
| [measureendtime – initialfontsize](focused/initialfontsize.json.gz) on `rootingfixes` (recorded trees) | 1,705 / 2,054 (83.01%) | 1,730 / 2,054 (84.23%) | 25 | 0 | 14 | 0 | 194 | 2 | 0 | 0 | 0 | 0 |
| [painttimingorigin – inactiveremoteparent](focused/inactiveremoteparent.json.gz) on `initialfontsize` (recorded trees) | 153 / 334 (45.81%) | 153 / 334 (45.81%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [arraydescriptors – matchcontainer](focused/matchcontainer.json.gz) on `capsgroupcheck` (recorded trees) | 5,240 / 6,229 (84.12%) | 5,259 / 6,229 (84.43%) | 19 | 0 | 0 | 0 | 189 | 0 | 0 | 0 | 0 | 0 |
| [bidireopen](focused/bidireopen.json.gz) on `capsgroupcheck` (recorded trees) | 6,494 / 7,896 (82.24%) | 6,500 / 7,896 (82.32%) | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [blobcallbackroot – blocklineshaping](focused/blocklineshaping.json.gz) on `hyphensproperty` (recorded trees) | 10,491 / 11,841 (88.60%) | 10,497 / 11,841 (88.65%) | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mathfirstline](focused/mathfirstline.json.gz) on `blocklineshaping` (recorded trees) | 10,497 / 11,841 (88.65%) | 10,497 / 11,841 (88.65%) | 1 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| [blockrebuild](focused/blockrebuild.json.gz) on `hyphensproperty` (recorded trees) | 11,304 / 13,209 (85.58%) | 11,305 / 13,209 (85.59%) | 2 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| [appendinplace](focused/appendinplace.json.gz) on `blockrebuild` (recorded trees) | 13,075 / 14,356 (91.08%) | 13,073 / 14,356 (91.06%) | 0 | 2 | 0 | 0 | 1 | 3 | 0 | 0 | 0 | 0 |
| [blurmovesfocus](focused/blurmovesfocus.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [borderareaclip](focused/borderareaclip.json.gz) on `firstletterfloat` (recorded trees) | 0 / 18 (0.00%) | 18 / 18 (100.00%) | 18 | 0 | 13 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [borderimagefill](focused/borderimagefill.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [borderwidthfloor](focused/borderwidthfloor.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [boundingboxevents](focused/boundingboxevents.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [buttonselection](focused/buttonselection.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [canvasconicgradient – bitmapcolorconversion](focused/bitmapcolorconversion.json.gz) on `capsgroupcheck` (recorded trees) | 10,278 / 13,000 (79.06%) | 11,029 / 13,000 (84.84%) | 764 | 13 | 299 | 0 | 1,596 | 51 | 0 | 0 | 1 | 0 |
| [imagedecoder](focused/imagedecoder.json.gz) on `bitmapcolorconversion` (recorded trees) | 908 / 1,289 (70.44%) | 911 / 1,289 (70.67%) | 4 | 1 | 0 | 1 | 403 | 58 | 0 | 0 | 3 | 0 |
| [canvasorientation](focused/canvasorientation.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [capturetestsources – caretposition](focused/caretposition.json.gz) on `firstletterfloat` (recorded trees) | 0 / 8 (0.00%) | 8 / 8 (100.00%) | 8 | 0 | 5 | 0 | 25 | 0 | 0 | 0 | 0 | 0 |
| [caretafterline](focused/caretafterline.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [clipauto](focused/clipauto.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [collapsedbordercolors](focused/collapsedbordercolors.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [colorcalc](focused/colorcalc.json.gz) on `firstletterfloat` (recorded trees) | 0 / 10 (0.00%) | 10 / 10 (100.00%) | 10 | 0 | 3 | 0 | 214 | 0 | 0 | 0 | 0 | 0 |
| [legacycalc – colorinitial](focused/colorinitial.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [colormixcalc – computedpreserve3d](focused/computedpreserve3d.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [coniccalc](focused/coniccalc.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 1 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [consoleexception – containerresults](focused/containerresults.json.gz) on `hyphensproperty` (recorded trees) | 3,854 / 4,662 (82.67%) | 3,854 / 4,662 (82.67%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [counterinvolved](focused/counterinvolved.json.gz) on `hyphensproperty` (recorded trees) | 6,163 / 7,138 (86.34%) | 6,164 / 7,138 (86.35%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [markerrebuild](focused/markerrebuild.json.gz) on `counterinvolved` (recorded trees) | 6,164 / 7,138 (86.35%) | 6,164 / 7,138 (86.35%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [cssomfast](focused/cssomfast.json.gz) on `hyphensproperty` (recorded trees) | 4,184 / 5,103 (81.99%) | 4,184 / 5,103 (81.99%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [customstatesinvalidation – defaultnamespaceinis](focused/defaultnamespaceinis.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [delayedanimationeffects – detachedstate](focused/detachedstate.json.gz) on `hyphensproperty` (recorded trees) | 2,365 / 2,862 (82.63%) | 2,365 / 2,862 (82.63%) | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [inertrestyles](focused/inertrestyles.json.gz) on `detachedstate` (recorded trees) | 3,226 / 4,194 (76.92%) | 3,226 / 4,194 (76.92%) | 1 | 1 | 1 | 0 | 3 | 1 | 0 | 0 | 3 | 0 |
| [dynamicrangelimit](focused/dynamicrangelimit.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [emptyinvalidation](focused/emptyinvalidation.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [emptyplaceholder](focused/emptyplaceholder.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [fallbackcharacter](focused/fallbackcharacter.json.gz) on `hyphensproperty` (recorded trees) | 8,936 / 10,797 (82.76%) | 8,939 / 10,797 (82.79%) | 4 | 1 | 1 | 0 | 10 | 9 | 0 | 0 | 0 | 0 |
| [filterurl](focused/filterurl.json.gz) on `firstletterfloat` (recorded trees) | 4 / 41 (9.76%) | 37 / 41 (90.24%) | 37 | 4 | 22 | 1 | 288 | 0 | 0 | 0 | 0 | 0 |
| [svgmaskboxes](focused/svgmaskboxes.json.gz) on `firstletterfloat` (recorded trees) | 1 / 13 (7.69%) | 12 / 13 (92.31%) | 12 | 1 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [opaquebackdrop](focused/opaquebackdrop.json.gz) on `firstletterfloat` (recorded trees) | 0 / 20 (0.00%) | 20 / 20 (100.00%) | 20 | 0 | 19 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [maskborder](focused/maskborder.json.gz) on `firstletterfloat` (recorded trees) | 0 / 10 (0.00%) | 10 / 10 (100.00%) | 10 | 0 | 1 | 0 | 1,846 | 0 | 0 | 0 | 0 | 0 |
| [flatbackdropfilter](focused/flatbackdropfilter.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [flatten3dqueries – viewtransitionauto](focused/viewtransitionauto.json.gz) on `firstletterfloat` (recorded trees) | 0 / 4 (0.00%) | 4 / 4 (100.00%) | 4 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [flippedradii – focusringafterclick](focused/focusringafterclick.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [fragmenturl](focused/fragmenturl.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [framemediaqueries](focused/framemediaqueries.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 22 | 0 | 0 | 0 | 0 | 0 |
| [gradientstops – gridratiominimum](focused/gridratiominimum.json.gz) on `hyphensproperty` (recorded trees) | 2,755 / 2,971 (92.73%) | 2,756 / 2,971 (92.76%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [gridrepeatflow](focused/gridrepeatflow.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [hardedgemasks – hasinhost](focused/hasinhost.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [headingpseudo](focused/headingpseudo.json.gz) on `firstletterfloat` (recorded trees) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 0 | 0 | 0 | 228 | 0 | 0 | 0 | 0 | 0 |
| [mediapseudo](focused/mediapseudo.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [headingoffset](focused/headingoffset.json.gz) on `firstletterfloat` (recorded trees) | 1 / 5 (20.00%) | 5 / 5 (100.00%) | 4 | 0 | 0 | 0 | 130 | 0 | 0 | 0 | 0 | 0 |
| [partlang](focused/partlang.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [langlists](focused/langlists.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [hosthas](focused/hosthas.json.gz) on `firstletterfloat` (recorded trees) | 0 / 7 (0.00%) | 7 / 7 (100.00%) | 7 | 0 | 6 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [hslrange](focused/hslrange.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [hugecolormix](focused/hugecolormix.json.gz) on `firstletterfloat` (recorded trees) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 0 | 4 | 0 | 17 | 0 | 0 | 0 | 0 | 0 |
| [pngexif](focused/pngexif.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [iframematchmedia – iframetheme](focused/iframetheme.json.gz) on `firstletterfloat` (recorded trees) | 0 / 8 (0.00%) | 8 / 8 (100.00%) | 8 | 0 | 7 | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [importrule](focused/importrule.json.gz) on `firstletterfloat` (recorded trees) | 0 / 10 (0.00%) | 10 / 10 (100.00%) | 10 | 0 | 8 | 0 | 40 | 0 | 0 | 0 | 0 | 0 |
| [inlineboxpath](focused/inlineboxpath.json.gz) on `hyphensproperty` (recorded trees) | 5,836 / 6,997 (83.41%) | 5,837 / 6,997 (83.42%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [keyframebaseurl – langhas](focused/langhas.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [legacynone](focused/legacynone.json.gz) on `firstletterfloat` (recorded trees) | 0 / 8 (0.00%) | 8 / 8 (100.00%) | 8 | 0 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [colormixmissing – lightdarkimages](focused/lightdarkimages.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 23 | 0 | 0 | 0 | 0 | 0 |
| [linksizes](focused/linksizes.json.gz) on `capsgroupcheck` (recorded trees) | 455 / 566 (80.39%) | 454 / 566 (80.21%) | 0 | 1 | 0 | 1 | 2 | 0 | 0 | 0 | 1 | 0 |
| [fontascent](focused/fontascent.json.gz) on `linksizes` (recorded trees) | 2,668 / 3,681 (72.48%) | 2,675 / 3,681 (72.67%) | 8 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [systemfont](focused/systemfont.json.gz) on `fontascent` (recorded trees) | 2,675 / 3,681 (72.67%) | 2,675 / 3,681 (72.67%) | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [localname](focused/localname.json.gz) on `systemfont` (recorded trees) | 2,675 / 3,681 (72.67%) | 2,675 / 3,681 (72.67%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [boldadvance](focused/boldadvance.json.gz) on `localname` (recorded trees) | 2,675 / 3,681 (72.67%) | 2,675 / 3,681 (72.67%) | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [fonttracking](focused/fonttracking.json.gz) on `boldadvance` (recorded trees) | 2,675 / 3,681 (72.67%) | 2,675 / 3,681 (72.67%) | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| [cjkfallback](focused/cjkfallback.json.gz) on `fonttracking` (recorded trees) | 2,675 / 3,681 (72.67%) | 2,674 / 3,681 (72.64%) | 0 | 1 | 0 | 0 | 1 | 2 | 0 | 0 | 0 | 0 |
| [rotatescale](focused/rotatescale.json.gz) on `cjkfallback` (recorded trees) | 1,027 / 1,096 (93.70%) | 1,029 / 1,096 (93.89%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [wrapmincontent](focused/wrapmincontent.json.gz) on `rotatescale` (recorded trees) | 2,072 / 2,339 (88.58%) | 2,073 / 2,339 (88.63%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgredrawload](focused/svgredrawload.json.gz) on `wrapmincontent` (recorded trees) | 1,541 / 2,141 (71.98%) | 1,540 / 2,141 (71.93%) | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [casechange](focused/casechange.json.gz) on `svgredrawload` (recorded trees) | 2,340 / 3,046 (76.82%) | 2,339 / 3,046 (76.79%) | 0 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| [maskluminance – mathcontainerlengths](focused/mathcontainerlengths.json.gz) on `hyphensproperty` (recorded trees) | 833 / 969 (85.96%) | 833 / 969 (85.96%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [mediafeatures](focused/mediafeatures.json.gz) on `firstletterfloat` (recorded trees) | 0 / 8 (0.00%) | 8 / 8 (100.00%) | 8 | 0 | 7 | 0 | 14 | 0 | 0 | 0 | 0 | 0 |
| [missingpseudostyle](focused/missingpseudostyle.json.gz) on `firstletterfloat` (recorded trees) | 0 / 14 (0.00%) | 14 / 14 (100.00%) | 14 | 0 | 9 | 0 | 28 | 0 | 0 | 0 | 0 | 0 |
| [modalfullscreen](focused/modalfullscreen.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [movedoverflow – absoluteoverflow](focused/absoluteoverflow.json.gz) on `hiddenscroll` (recorded trees) | 4,689 / 6,624 (70.79%) | 4,689 / 6,624 (70.79%) | 3 | 3 | 1 | 0 | 2 | 4 | 0 | 0 | 1 | 0 |
| [overflowanchor – anchorscrolling](focused/anchorscrolling.json.gz) on `absoluteoverflow` (recorded trees) | 4,689 / 6,624 (70.79%) | 4,746 / 6,624 (71.65%) | 60 | 3 | 41 | 1 | 85 | 2 | 0 | 0 | 1 | 1 |
| [namelesscookies – multiprocessdefault](focused/multiprocessdefault.json.gz) on `hyphensproperty` (recorded trees) | 3,623 / 4,500 (80.51%) | 3,623 / 4,500 (80.51%) | 1 | 1 | 1 | 0 | 1 | 2 | 0 | 0 | 1 | 0 |
| [epochframes](focused/epochframes.json.gz) on `multiprocessdefault` (recorded trees) | 1,084 / 1,347 (80.48%) | 1,084 / 1,347 (80.48%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [redirectprocesses – schemefulprocesses](focused/schemefulprocesses.json.gz) on `multiprocessdefault` (recorded trees) | 1,378 / 1,974 (69.81%) | 1,377 / 1,974 (69.76%) | 1 | 2 | 1 | 1 | 1 | 4 | 0 | 0 | 1 | 0 |
| [namespaceclass](focused/namespaceclass.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [nestedblocks](focused/nestedblocks.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [nestedfallbacks](focused/nestedfallbacks.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| [noninvertiblematrix – nthoverflow](focused/nthoverflow.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [outlineinset](focused/outlineinset.json.gz) on `firstletterfloat` (recorded trees) | 0 / 9 (0.00%) | 9 / 9 (100.00%) | 9 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [inlineoutline](focused/inlineoutline.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [parserunload](focused/parserunload.json.gz) on `hyphensproperty` (recorded trees) | 3,843 / 4,820 (79.73%) | 3,844 / 4,820 (79.75%) | 5 | 4 | 4 | 3 | 5 | 3 | 1 | 0 | 3 | 0 |
| [permissioncallbackroot – listboxpicker](focused/listboxpicker.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [webkitplaceholder](focused/webkitplaceholder.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [plainboxes](focused/plainboxes.json.gz) on `hyphensproperty` (recorded trees) | 13,074 / 14,356 (91.07%) | 13,075 / 14,356 (91.08%) | 1 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 | 0 |
| [printcoloradjust](focused/printcoloradjust.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [propertydescriptors – pointeridl](focused/pointeridl.json.gz) on `hyphensproperty` (recorded trees) | 4,573 / 5,516 (82.90%) | 4,630 / 5,516 (83.94%) | 57 | 0 | 1 | 0 | 1,190 | 0 | 0 | 0 | 0 | 0 |
| [tabletreeorder](focused/tabletreeorder.json.gz) on `pointeridl` (recorded trees) | 508 / 564 (90.07%) | 510 / 564 (90.43%) | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [pseudokeyframes](focused/pseudokeyframes.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [putpremultiply](focused/putpremultiply.json.gz) on `hyphensproperty` (recorded trees) | 3,140 / 4,208 (74.62%) | 3,140 / 4,208 (74.62%) | 0 | 0 | 0 | 0 | 20 | 35 | 0 | 0 | 0 | 0 |
| [readpixelsrect](focused/readpixelsrect.json.gz) on `putpremultiply` (recorded trees) | 3,140 / 4,208 (74.62%) | 3,140 / 4,208 (74.62%) | 0 | 0 | 0 | 0 | 35 | 0 | 0 | 0 | 0 | 0 |
| [radiogroupuservalid – resolvedfragments](focused/resolvedfragments.json.gz) on `hyphensproperty` (recorded trees) | 1,002 / 1,197 (83.71%) | 1,001 / 1,197 (83.63%) | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| [cleanqueryreflow](focused/cleanqueryreflow.json.gz) on `resolvedfragments` (recorded trees) | 1,001 / 1,197 (83.63%) | 1,001 / 1,197 (83.63%) | 0 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 0 | 0 |
| [revertfromvar](focused/revertfromvar.json.gz) on `firstletterfloat` (recorded trees) | 0 / 4 (0.00%) | 4 / 4 (100.00%) | 4 | 0 | 4 | 0 | 7 | 0 | 0 | 0 | 0 | 0 |
| [rightanglegradients – opaqueparser](focused/opaqueparser.json.gz) on `hyphensproperty` (recorded trees) | 3,570 / 4,719 (75.65%) | 3,568 / 4,719 (75.61%) | 2 | 4 | 0 | 4 | 7 | 36 | 0 | 0 | 3 | 0 |
| [scriptrealm – shadowhostdirty](focused/shadowhostdirty.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [simplecssroot](focused/simplecssroot.json.gz) on `firstletterfloat` (recorded trees) | 2 / 3 (66.67%) | 1 / 3 (33.33%) | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [smallblockjobs](focused/smallblockjobs.json.gz) on `hyphensproperty` (recorded trees) | 6,229 / 6,759 (92.16%) | 6,230 / 6,759 (92.17%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [snapshotpixels](focused/snapshotpixels.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [startingstyleparent](focused/startingstyleparent.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [querystartingstyle](focused/querystartingstyle.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [storagearc](focused/storagearc.json.gz) on `capsgroupcheck` (recorded trees) | 278 / 300 (92.67%) | 278 / 300 (92.67%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [straybraces](focused/straybraces.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [substitutionfunctions – multicolbaselines](focused/multicolbaselines.json.gz) on `gridscrollratio` (recorded trees) | 3,714 / 3,948 (94.07%) | 3,728 / 3,948 (94.43%) | 14 | 0 | 0 | 0 | 23 | 0 | 0 | 0 | 0 | 0 |
| [painttimingframes](focused/painttimingframes.json.gz) on `multicolbaselines` (recorded trees) | 141 / 233 (60.52%) | 143 / 233 (61.37%) | 2 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [ifquerycycles – overscrollbehavior](focused/overscrollbehavior.json.gz) on `gridscrollratio` (recorded trees) | 33,210 / 39,257 (84.60%) | 33,376 / 39,257 (85.02%) | 190 | 24 | 95 | 13 | 1,330 | 498 | 0 | 0 | 1 | 0 |
| [svgexternalpaint](focused/svgexternalpaint.json.gz) on `webdrivermoves` (recorded trees) | 1,730 / 2,465 (70.18%) | 1,739 / 2,465 (70.55%) | 9 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgframefragment](focused/svgframefragment.json.gz) on `capsgroupcheck` (recorded trees) | 1,660 / 2,481 (66.91%) | 1,663 / 2,481 (67.03%) | 3 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [svgpagestyle](focused/svgpagestyle.json.gz) on `svgusecycle` (recorded trees) | 2,629 / 3,728 (70.52%) | 2,679 / 3,728 (71.86%) | 59 | 9 | 49 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| [linkpseudo](focused/linkpseudo.json.gz) on `svgpagestyle` (recorded trees) | 2,084 / 2,505 (83.19%) | 2,087 / 2,505 (83.31%) | 3 | 0 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [svgattributevar](focused/svgattributevar.json.gz) on `casechange` (recorded trees) | 1,366 / 1,878 (72.74%) | 1,366 / 1,878 (72.74%) | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [svgpropertiespref](focused/svgpropertiespref.json.gz) on `firstletterfloat` (recorded trees) | 1 / 34 (2.94%) | 34 / 34 (100.00%) | 33 | 0 | 31 | 0 | 297 | 0 | 0 | 0 | 0 | 0 |
| [svgtextanchor – svgtexthit](focused/svgtexthit.json.gz) on `svgpagestyle` (recorded trees) | 2,205 / 3,106 (70.99%) | 2,246 / 3,106 (72.31%) | 45 | 4 | 24 | 3 | 4,258 | 3 | 0 | 0 | 0 | 0 |
| [svgfontfallback](focused/svgfontfallback.json.gz) on `svgtexthit` (recorded trees) | 2,246 / 3,106 (72.31%) | 2,246 / 3,106 (72.31%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svginheritstyle](focused/svginheritstyle.json.gz) on `svgfontfallback` (recorded trees) | 2,246 / 3,106 (72.31%) | 2,246 / 3,106 (72.31%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgsharedimage](focused/svgsharedimage.json.gz) on `svginheritstyle` (recorded trees) | 2,718 / 3,726 (72.95%) | 2,718 / 3,726 (72.95%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [webdriverfocus – svglinkedviews](focused/svglinkedviews.json.gz) on `svgtexthit` (recorded trees) | 5,110 / 6,363 (80.31%) | 5,319 / 6,363 (83.59%) | 211 | 2 | 161 | 0 | 689 | 1 | 0 | 0 | 0 | 0 |
| [svgforeignobject](focused/svgforeignobject.json.gz) on `svglinkedviews` (recorded trees) | 5,319 / 6,363 (83.59%) | 5,358 / 6,363 (84.21%) | 43 | 4 | 29 | 3 | 23 | 0 | 0 | 0 | 0 | 0 |
| [objectviewbox](focused/objectviewbox.json.gz) on `firstletterfloat` (recorded trees) | 0 / 12 (0.00%) | 12 / 12 (100.00%) | 12 | 0 | 0 | 0 | 25 | 0 | 0 | 0 | 0 | 0 |
| [viewboxsnapshots](focused/viewboxsnapshots.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [resizehandle](focused/resizehandle.json.gz) on `firstletterfloat` (recorded trees) | 0 / 5 (0.00%) | 5 / 5 (100.00%) | 5 | 0 | 5 | 0 | 21 | 0 | 0 | 0 | 0 | 0 |
| [cornershape](focused/cornershape.json.gz) on `firstletterfloat` (recorded trees) | 0 / 148 (0.00%) | 148 / 148 (100.00%) | 148 | 0 | 3 | 0 | 777 | 0 | 0 | 0 | 0 | 0 |
| [cornerclipdescendants](focused/cornerclipdescendants.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [cornershapeedges](focused/cornershapeedges.json.gz) on `firstletterfloat` (recorded trees) | 0 / 8 (0.00%) | 8 / 8 (100.00%) | 8 | 0 | 0 | 0 | 25 | 0 | 0 | 0 | 0 | 0 |
| [depthhittest](focused/depthhittest.json.gz) on `firstletterfloat` (recorded trees) | 0 / 4 (0.00%) | 4 / 4 (100.00%) | 4 | 0 | 4 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [filterclips – maskimagecors](focused/maskimagecors.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [scrollclipradii](focused/scrollclipradii.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [splitinlineshadow](focused/splitinlineshadow.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgtransformstyle](focused/svgtransformstyle.json.gz) on `firstletterfloat` (recorded trees) | 0 / 21 (0.00%) | 21 / 21 (100.00%) | 21 | 0 | 11 | 0 | 50 | 0 | 0 | 0 | 0 | 0 |
| [externalsvgeffects](focused/externalsvgeffects.json.gz) on `firstletterfloat` (recorded trees) | 2 / 19 (10.53%) | 18 / 19 (94.74%) | 17 | 1 | 7 | 1 | 2 | 0 | 0 | 0 | 0 | 0 |
| [feimage](focused/feimage.json.gz) on `firstletterfloat` (recorded trees) | 0 / 7 (0.00%) | 7 / 7 (100.00%) | 7 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [filterprimitives](focused/filterprimitives.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [wholefilterregions – nestedbackdroproot](focused/nestedbackdroproot.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [backgroundtextmask](focused/backgroundtextmask.json.gz) on `firstletterfloat` (recorded trees) | 7 / 25 (28.00%) | 25 / 25 (100.00%) | 18 | 0 | 7 | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [coveredborder](focused/coveredborder.json.gz) on `firstletterfloat` (recorded trees) | 7 / 11 (63.64%) | 11 / 11 (100.00%) | 4 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [filterimage](focused/filterimage.json.gz) on `firstletterfloat` (recorded trees) | 1 / 10 (10.00%) | 9 / 10 (90.00%) | 9 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [lightdarkcursor](focused/lightdarkcursor.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [flattenedplane](focused/flattenedplane.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [inlineopacity](focused/inlineopacity.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [foreignobjectviewbox – inlinemaskslices](focused/inlinemaskslices.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [maskfonts](focused/maskfonts.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [shadowfontfaces](focused/shadowfontfaces.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [textarearesize](focused/textarearesize.json.gz) on `firstletterfloat` (recorded trees) | 0 / 3 (0.00%) | 3 / 3 (100.00%) | 3 | 0 | 2 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [svgtextanimations](focused/svgtextanimations.json.gz) on `svgforeignobject` (recorded trees) | 1,404 / 1,625 (86.40%) | 1,406 / 1,625 (86.52%) | 2 | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [svgrelativelengths](focused/svgrelativelengths.json.gz) on `svgtextanimations` (recorded trees) | 3,962 / 4,644 (85.31%) | 3,963 / 4,644 (85.34%) | 2 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgvisitedlinks](focused/svgvisitedlinks.json.gz) on `svgtextanimations` (recorded trees) | 71 / 123 (57.72%) | 71 / 123 (57.72%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svghugeshapes](focused/svghugeshapes.json.gz) on `svgvisitedlinks` (recorded trees) | 1,407 / 1,625 (86.58%) | 1,406 / 1,625 (86.52%) | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgsharpscale](focused/svgsharpscale.json.gz) on `svghugeshapes` (recorded trees) | 1,838 / 2,075 (88.58%) | 1,841 / 2,075 (88.72%) | 4 | 1 | 4 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [svgmarkerclip](focused/svgmarkerclip.json.gz) on `svgsharpscale` (recorded trees) | 94 / 102 (92.16%) | 95 / 102 (93.14%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svghtmlimage](focused/svghtmlimage.json.gz) on `svgmarkerclip` (recorded trees) | 2,707 / 3,067 (88.26%) | 2,710 / 3,067 (88.36%) | 4 | 1 | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| [svgusestyles](focused/svgusestyles.json.gz) on `svghtmlimage` (recorded trees) | 2,710 / 3,067 (88.36%) | 2,712 / 3,067 (88.43%) | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgoutlineinset – svgshapehits](focused/svgshapehits.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [cliptexthits](focused/cliptexthits.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [drawndisplay – maskelements](focused/maskelements.json.gz) on `firstletterfloat` (recorded trees) | 0 / 7 (0.00%) | 7 / 7 (100.00%) | 7 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgblendchanges](focused/svgblendchanges.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgimageeffects](focused/svgimageeffects.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [systemcolorpairs](focused/systemcolorpairs.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [tables3d](focused/tables3d.json.gz) on `firstletterfloat` (recorded trees) | 2 / 2 (100.00%) | 2 / 2 (100.00%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [taskdithering – templatestylesheets](focused/templatestylesheets.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [transformfunctionadd](focused/transformfunctionadd.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [transformprimitives](focused/transformprimitives.json.gz) on `firstletterfloat` (recorded trees) | 0 / 4 (0.00%) | 4 / 4 (100.00%) | 4 | 0 | 4 | 0 | 60 | 0 | 0 | 0 | 0 | 0 |
| [transplanttrace – typedsteps](focused/typedsteps.json.gz) on `firstletterfloat` (recorded trees) | 0 / 2 (0.00%) | 2 / 2 (100.00%) | 2 | 0 | 2 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| [easingcalc](focused/easingcalc.json.gz) on `firstletterfloat` (recorded trees) | 1 / 5 (20.00%) | 4 / 5 (80.00%) | 4 | 1 | 1 | 0 | 12 | 1 | 0 | 0 | 0 | 0 |
| [typedsvgnumbers](focused/typedsvgnumbers.json.gz) on `firstletterfloat` (recorded trees) | 0 / 6 (0.00%) | 6 / 6 (100.00%) | 6 | 0 | 1 | 0 | 25 | 0 | 0 | 0 | 0 | 0 |
| [typingendsclick – uneditablejoin](focused/uneditablejoin.json.gz) on `hyphensproperty` (recorded trees) | 1,114 / 1,488 (74.87%) | 1,114 / 1,488 (74.87%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [webkitgradientcalc](focused/webkitgradientcalc.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [webkittransformvalue – woff2sizehint](focused/woff2sizehint.json.gz) on `firstletterfloat` (recorded trees) | 0 / 1 (0.00%) | 1 / 1 (100.00%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pictureinpicture](focused/pictureinpicture.json.gz) on `firstletterfloat` (recorded trees) | 0 / 12 (0.00%) | 0 / 12 (0.00%) | 0 | 0 | 0 | 0 | 30 | 0 | 0 | 0 | 1 | 0 |
| [quirkmargins](focused/quirkmargins.json.gz) on `capsgroupcheck` (recorded trees) | 5,330 / 6,231 (85.54%) | 5,329 / 6,231 (85.52%) | 1 | 2 | 0 | 1 | 9 | 0 | 0 | 0 | 1 | 0 |
| [svguseevents](focused/svguseevents.json.gz) on `firstletterfloat` (recorded trees) | 654 / 772 (84.72%) | 656 / 772 (84.97%) | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [mathoperatoraccent](focused/mathoperatoraccent.json.gz) on `svguseevents` (recorded trees) | 656 / 772 (84.97%) | 657 / 772 (85.10%) | 1 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [urlstandard – debuggersecure](focused/debuggersecure.json.gz) on `hyphensproperty` (recorded trees) | 16,579 / 21,799 (76.05%) | 17,190 / 21,799 (78.86%) | 628 | 17 | 330 | 5 | 3,737 | 70 | 0 | 0 | 17 | 2 |
| [fontlayouttables – textareacolumns](focused/textareacolumns.json.gz) on `inactiveremoteparent` (recorded trees) | 2,881 / 3,722 (77.40%) | 2,893 / 3,722 (77.73%) | 12 | 0 | 9 | 0 | 21 | 3 | 0 | 0 | 0 | 0 |
| [maxageswitch – tidyspechosts](focused/tidyspechosts.json.gz) on `firstletterfloat` (recorded trees) | 3,697 / 4,340 (85.18%) | 3,697 / 4,340 (85.18%) | 2 | 2 | 2 | 0 | 33 | 7 | 0 | 0 | 0 | 1 |
| [inlineclippath – imageinputclip](focused/imageinputclip.json.gz) on `painttimingframes` (recorded trees) | 518 / 598 (86.62%) | 525 / 598 (87.79%) | 7 | 0 | 1 | 0 | 16 | 0 | 0 | 0 | 0 | 0 |
| [observablearrayfreeze – clearedbitmapclips](focused/clearedbitmapclips.json.gz) on `firstletterfloat` (recorded trees) | 8,382 / 9,693 (86.47%) | 8,388 / 9,693 (86.54%) | 6 | 0 | 1 | 0 | 71 | 15 | 0 | 0 | 1 | 0 |
| [navigationcanceling](focused/navigationcanceling.json.gz) on `firstletterfloat` (recorded trees) | 171 / 5,497 (3.11%) | 4,726 / 5,497 (85.97%) | 4,684 | 129 | 2,310 | 46 | 35,834 | 1,093 | 1 | 15 | 67 | 28 |
| [highlightroots – initialbodycolor](focused/initialbodycolor.json.gz) | 1,359 / 1,576 (86.23%) | 1,396 / 1,576 (88.58%) | 37 | 0 | 19 | 0 | 267 | 0 | 13 | 0 | 0 | 0 |
| [avifsignature](focused/avifsignature.json.gz) on `navigationcanceling` (recorded trees) | 4,340 / 5,456 (79.55%) | 4,338 / 5,456 (79.51%) | 3 | 5 | 1 | 4 | 19 | 24 | 3 | 3 | 0 | 1 |
| [nestedcheckpoint](focused/nestedcheckpoint.json.gz) on `firstletterfloat` (recorded trees) | 6,247 / 7,665 (81.50%) | 6,248 / 7,665 (81.51%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [backgroundsweep](focused/backgroundsweep.json.gz) on `nestedcheckpoint` (recorded trees) | 6,248 / 7,665 (81.51%) | 6,245 / 7,665 (81.47%) | 0 | 3 | 0 | 3 | 0 | 6 | 0 | 0 | 2 | 0 |
| [clientresults](focused/clientresults.json.gz) on `firstletterfloat` (recorded trees) | 6,247 / 7,665 (81.50%) | 6,247 / 7,665 (81.50%) | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| [microtaskbatches](focused/microtaskbatches.json.gz) on `clientresults` (recorded trees) | 6,247 / 7,665 (81.50%) | 6,247 / 7,665 (81.50%) | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [finishedworkers](focused/finishedworkers.json.gz) on `microtaskbatches` (recorded trees) | 6,247 / 7,665 (81.50%) | 6,248 / 7,665 (81.51%) | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [simplemarkup – hiddencontexts](focused/hiddencontexts.json.gz) on `navigationcanceling` (recorded trees) | 10,582 / 12,006 (88.14%) | 10,584 / 12,006 (88.16%) | 4 | 2 | 1 | 1 | 4 | 7 | 0 | 0 | 0 | 0 |
| [keptcontexts – unchangedtransitions](focused/unchangedtransitions.json.gz) on `hiddencontexts` (recorded trees) | 15,162 / 17,450 (86.89%) | 15,162 / 17,450 (86.89%) | 1 | 1 | 1 | 0 | 7 | 1 | 0 | 0 | 1 | 0 |
| [attributenames](focused/attributenames.json.gz) on `unchangedtransitions` (recorded trees) | 5,838 / 6,724 (86.82%) | 5,840 / 6,724 (86.85%) | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [activechain – fieldsetscrollarea](focused/fieldsetscrollarea.json.gz) on `initialbodycolor` (recorded trees) | 11,887 / 13,501 (88.05%) | 11,911 / 13,501 (88.22%) | 24 | 0 | 14 | 0 | 31 | 0 | 0 | 0 | 0 | 0 |
| [canvaslightdark – radiotabstop](focused/radiotabstop.json.gz) on `initialbodycolor` (recorded trees) | 3,029 / 4,090 (74.06%) | 3,084 / 4,090 (75.40%) | 56 | 1 | 4 | 1 | 106 | 1 | 0 | 0 | 0 | 0 |
| [gifnopalette](focused/gifnopalette.json.gz) on `navigationcanceling` (recorded trees) | 10,584 / 12,735 (83.11%) | 10,584 / 12,735 (83.11%) | 3 | 3 | 1 | 3 | 1 | 3 | 0 | 0 | 0 | 0 |
| [imageerrortask](focused/imageerrortask.json.gz) on `navigationcanceling` (recorded trees) | 6,320 / 7,358 (85.89%) | 6,320 / 7,358 (85.89%) | 1 | 1 | 0 | 1 | 8 | 3 | 2 | 2 | 1 | 0 |
| [flexlimit](focused/flexlimit.json.gz) on `navigationcanceling` (recorded trees) | 13,248 / 14,630 (90.55%) | 13,247 / 14,630 (90.55%) | 2 | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 1 | 0 |
| [selecttext](focused/selecttext.json.gz) on `navigationcanceling` (recorded trees) | 5,654 / 6,697 (84.43%) | 5,657 / 6,697 (84.47%) | 4 | 1 | 0 | 1 | 17 | 20 | 0 | 0 | 1 | 0 |
| [tabletext](focused/tabletext.json.gz) on `navigationcanceling` (recorded trees) | 5,654 / 6,697 (84.43%) | 5,652 / 6,697 (84.40%) | 3 | 5 | 1 | 1 | 7 | 30 | 0 | 0 | 2 | 0 |
| [webkitscrollbar](focused/webkitscrollbar.json.gz) on `navigationcanceling` (recorded trees) | 8,494 / 9,879 (85.98%) | 8,493 / 9,879 (85.97%) | 1 | 2 | 1 | 1 | 0 | 1 | 0 | 0 | 1 | 0 |
| [xmlcharacterreferences](focused/xmlcharacterreferences.json.gz) on `initialbodycolor` (recorded trees) | 1,976 / 2,107 (93.78%) | 1,976 / 2,107 (93.78%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [stylecancelorder – stacklimitrace](focused/stacklimitrace.json.gz) | 4,935 / 5,702 (86.55%) | 4,944 / 5,702 (86.71%) | 11 | 2 | 5 | 2 | 9 | 3 | 0 | 0 | 1 | 0 |
| [fieldsetscrollbar – reopenedframeload](focused/reopenedframeload.json.gz) on `fieldsetscrollarea` (recorded trees) | 11,909 / 13,498 (88.23%) | 11,913 / 13,498 (88.26%) | 4 | 0 | 3 | 0 | 4 | 1 | 0 | 0 | 2 | 0 |
| [closingremotewindow](focused/closingremotewindow.json.gz) on `reopenedframeload` (recorded trees) | 134 / 158 (84.81%) | 134 / 158 (84.81%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [storageclearer – quietprocessexit](focused/quietprocessexit.json.gz) on `avifsignature` (recorded trees) | 168 / 298 (56.38%) | 198 / 298 (66.44%) | 31 | 1 | 27 | 1 | 852 | 1 | 41 | 0 | 1 | 1 |
| [typeddates – lateclientresults](focused/lateclientresults.json.gz) | 2,224 / 2,636 (84.37%) | 2,229 / 2,636 (84.56%) | 5 | 0 | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [wdframeids](focused/wdframeids.json.gz) on `unchangedtransitions` (recorded trees) | 9 / 12 (75.00%) | 10 / 12 (83.33%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [featureissuenumbers – screenshotimagestall](focused/screenshotimagestall.json.gz) on `avifsignature` (recorded trees) | 7,105 / 7,841 (90.61%) | 7,105 / 7,841 (90.61%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [subtreefilter – treewalkerroot](focused/treewalkerroot.json.gz) on `attributenames` (recorded trees) | 5,840 / 6,724 (86.85%) | 5,843 / 6,724 (86.90%) | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| [swashsupports – verticaltextareascrollbar](focused/verticaltextareascrollbar.json.gz) on `unchangedtransitions` (recorded trees) | 34,995 / 39,257 (89.14%) | 35,082 / 39,257 (89.36%) | 91 | 4 | 61 | 2 | 74 | 0 | 0 | 0 | 0 | 0 |
| [innersvgclip – closedinactivedocument](focused/closedinactivedocument.json.gz) | 2,797 / 3,587 (77.98%) | 2,814 / 3,587 (78.45%) | 20 | 3 | 14 | 1 | 17 | 0 | 1 | 0 | 1 | 0 |
| [mathsizevalues](focused/mathsizevalues.json.gz) on `verticaltextareascrollbar` (recorded trees) | 594 / 620 (95.81%) | 596 / 620 (96.13%) | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [wdbidisession](focused/wdbidisession.json.gz) on `stacklimitrace` (recorded trees) | 3 / 7 (42.86%) | 6 / 7 (85.71%) | 3 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [hsllightness – svgmaskimages](focused/svgmaskimages.json.gz) on `avifsignature` (recorded trees) | 3,936 / 4,323 (91.05%) | 3,947 / 4,323 (91.30%) | 11 | 0 | 4 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| [canvascolors – canvasbatches](focused/canvasbatches.json.gz) on `treewalkerroot` (recorded trees) | 3,448 / 4,488 (76.83%) | 3,448 / 4,488 (76.83%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [bilinearbitmaps – islamiceras](focused/islamiceras.json.gz) on `avifsignature` (recorded trees) | 2,200 / 2,795 (78.71%) | 2,206 / 2,795 (78.93%) | 8 | 2 | 4 | 2 | 25 | 3 | 1 | 1 | 0 | 0 |
| [mirroredsubgridbaselines](focused/mirroredsubgridbaselines.json.gz) on `verticaltextareascrollbar` (recorded trees) | 2,865 / 3,055 (93.78%) | 2,866 / 3,055 (93.81%) | 1 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [alternativetextcounters](focused/alternativetextcounters.json.gz) on `mirroredsubgridbaselines` (recorded trees) | 257 / 286 (89.86%) | 258 / 286 (90.21%) | 1 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [moveformcallback](focused/moveformcallback.json.gz) on `quietprocessexit` (recorded trees) | 8 / 10 (80.00%) | 9 / 10 (90.00%) | 1 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| [wdloadstrategy](focused/wdloadstrategy.json.gz) on `quietprocessexit` (recorded trees) | 4 / 8 (50.00%) | 4 / 8 (50.00%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [textchangeonblur](focused/textchangeonblur.json.gz) on `quietprocessexit` (recorded trees) | 2 / 3 (66.67%) | 3 / 3 (100.00%) | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| [workletrequests – tapandemphasis](focused/tapandemphasis.json.gz) on `quietprocessexit` (recorded trees) | 2,144 / 2,702 (79.35%) | 2,166 / 2,702 (80.16%) | 22 | 0 | 14 | 0 | 52 | 0 | 0 | 0 | 0 | 0 |
| [workletupgrade – serializedbodytypes](focused/serializedbodytypes.json.gz) on `quietprocessexit` (recorded trees) | 5,048 / 5,848 (86.32%) | 5,062 / 5,848 (86.56%) | 20 | 6 | 8 | 5 | 64 | 10 | 0 | 0 | 0 | 0 |
| [blocksbelowfloats](focused/blocksbelowfloats.json.gz) | 13,412 / 14,356 (93.42%) | 13,410 / 14,356 (93.41%) | 0 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 |
| [blocksbesidefloats](focused/blocksbesidefloats.json.gz) | 13,410 / 14,356 (93.41%) | 13,412 / 14,356 (93.42%) | 3 | 1 | 2 | 0 | 1 | 0 | 0 | 0 | 1 | 0 |
| [floattreeinplace](focused/floattreeinplace.json.gz) | 13,412 / 14,356 (93.42%) | 13,411 / 14,356 (93.42%) | 1 | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| [framegroups – svgusecustompaint](focused/svgusecustompaint.json.gz) | 2,559 / 3,223 (79.40%) | 2,560 / 3,223 (79.43%) | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [cspadoption](focused/cspadoption.json.gz) on `quietprocessexit` (recorded trees) | 139 / 172 (80.81%) | 139 / 172 (80.81%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [csphandlerpositions](focused/csphandlerpositions.json.gz) on `cspadoption` (recorded trees) | 139 / 172 (80.81%) | 141 / 172 (81.98%) | 2 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [balancework](focused/balancework.json.gz) on `csphandlerpositions` (recorded trees) | 141 / 172 (81.98%) | 141 / 172 (81.98%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [processlocaldelivery](focused/processlocaldelivery.json.gz) on `balancework` (recorded trees) | 141 / 172 (81.98%) | 141 / 172 (81.98%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [closingwindowgroups](focused/closingwindowgroups.json.gz) on `processlocaldelivery` (recorded trees) | 141 / 172 (81.98%) | 141 / 172 (81.98%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [remotecloseauth](focused/remotecloseauth.json.gz) on `closingwindowgroups` (recorded trees) | 141 / 172 (81.98%) | 141 / 172 (81.98%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [selecttextrestore](focused/selecttextrestore.json.gz) on `remotecloseauth` (recorded trees) | 141 / 172 (81.98%) | 141 / 172 (81.98%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [popupopener](focused/popupopener.json.gz) | 792 / 1,134 (69.84%) | 798 / 1,134 (70.37%) | 6 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| [blockswithfloats](focused/blockswithfloats.json.gz) on `floattreeinplace` (recorded trees) | 13,411 / 14,356 (93.42%) | 13,411 / 14,356 (93.42%) | 2 | 2 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svglastdrawing](focused/svglastdrawing.json.gz) on `serializedbodytypes` (recorded trees) | 2,769 / 3,171 (87.32%) | 2,769 / 3,171 (87.32%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [svgdrawinprogress](focused/svgdrawinprogress.json.gz) on `svglastdrawing` (recorded trees) | 2,769 / 3,171 (87.32%) | 2,769 / 3,171 (87.32%) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pinchzoomcenter – framecanvas](focused/framecanvas.json.gz) | 3,646 / 4,466 (81.64%) | 3,647 / 4,466 (81.66%) | 1 | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| [inflowcontexts](focused/inflowcontexts.json.gz) on `blockswithfloats` (recorded trees) | 13,414 / 14,356 (93.44%) | 13,410 / 14,356 (93.41%) | 0 | 4 | 0 | 3 | 0 | 1 | 0 | 0 | 1 | 0 |
| [movedabsolutes](focused/movedabsolutes.json.gz) on `svgusecustompaint` (recorded trees) | 13,410 / 14,356 (93.41%) | 13,412 / 14,356 (93.42%) | 3 | 1 | 2 | 1 | 2 | 0 | 0 | 0 | 0 | 0 |
| [svgabandonedimages](focused/svgabandonedimages.json.gz) on `svgdrawinprogress` (recorded trees) | 2,769 / 3,171 (87.32%) | 2,767 / 3,171 (87.26%) | 0 | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| [svgdirectdrawing – blankframecanvas](focused/blankframecanvas.json.gz) | 2,947 / 3,269 (90.15%) | 2,946 / 3,269 (90.12%) | 1 | 2 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| [hiddenforeignobjects](focused/hiddenforeignobjects.json.gz) | 5,348 / 6,244 (85.65%) | 5,349 / 6,244 (85.67%) | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
