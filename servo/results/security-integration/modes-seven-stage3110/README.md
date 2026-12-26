This packet preserves the completed full404×4 and52-tab baseline/candidate comparison on current3110. Both endpoints passed source, binary, resource, harness, and final input postchecks. All52 tab outcomes passed on both builds.

The seven-stage candidate is **not accepted**: `/html/browsers/windows/embedded-opener-remove-frame.html` / `opener of discarded nested browsing context` changed from PASS to FAIL in all four matched WPT runs. The remaining varying assertions are the baseline clipboard WPT tests; unchanged cookie failure messages contain different random values.

`evidence.tar.gz` contains raw and normalized reports, commands, logs, named comparisons, source/build manifests, and frozen runner inputs. `packet.json` lists every retained file and SHA256. Staged executables/resources are excluded; their complete identities and resource hashes remain in the verification records. Absolute paths inside original records describe the actual run and have not been rewritten. No dashboard batch was saved.

`evidence.tar.gz` (60 MB) is left out of `main` to keep clones small. It is in [the original branch](https://github.com/jonathanKingston/browser-engine-experiments/blob/49dc940bca6d105f460ce6f920aaa8dd86b6991f/servo/results/security-integration/modes-seven-stage3110/evidence.tar.gz), and `packet.json` has its hash.
