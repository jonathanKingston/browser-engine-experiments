# Replaying Acid3 and layout after the private 819-stage series

Use Python 3.10 or later and Git. This self-contained package supplies sixteen unnumbered source changes for the private experiments repository. The [manifest](manifest.json) binds each patch to its source review and records the earlier and reconciled patch digests. Keep this directory separate from the earlier 566-stage package.

## Prepare a new tracker offline

Set the following absolute paths before running the commands.

* **payload** is this directory. Verify its checksum list against a trusted private copy.
* **tracker** is the private checkout at the end of the numbered stages, before applying any Linux changes.
* **sources** contains local Git repositories named servo, stylo, taffy, csp, keyboard-types, xml5ever, usvg and html5ever. Supply any additional registry repository used by later stages as well. Keep html5ever separate from xml5ever. It must contain commit d7232d746d3112f08926d169591576bd12fe2fdf.
* **proposed** is a nonexistent destination under an existing directory, outside the inputs.

    (cd "$payload" && shasum -a 256 -c SHA256SUMS)
    python3 -I -B "$payload/rebase.py" --tracker "$tracker" \
      --sources "$sources" --through nooverflow --out "$proposed"
    (cd "$proposed" && shasum -a 256 -c SHA256SUMS)

Choose **zerometrics** to append the ten Acid3 changes alone. Choose **nooverflow** to include all six layout changes as well. Each invocation starts from the numbered tracker and requires an explicit endpoint and a new destination.

The sources option reconstructs every numbered stage from the pinned commits. To reuse an existing clean replay at the exact private tip, replace the sources option with the following two arguments.

    --replay "$base_replay" --html5ever "$sources/html5ever"

The staged mode checks the index, working tree and pinned revision of each active repository. It verifies every stage after 819 by reversing to the known boundary and reapplying. Both modes check each exported patch in both directions with exact tree IDs. The tool uses local Git objects and temporary indexes. It neither builds Servo nor runs tests.

## Source checks

The recognized histories are the [original private #151 parent](https://github.com/jonathanKingston/browser-engine-experiments/commit/159eaad61d31901a6f107fb841e1b863a9fe7460) and the corrected formatting projection with tracker tree dd388dbd03b3e55394044dad003dfb73ccc38195. Verification covers the ordered names, complete trees and patch hashes for the first 819 stages. Later private stages remain ahead of the Linux changes. The selected source profile and all input and output digests appear in the generated source.json. Use prefixes.json for complete per-stage trees.

| Parent at 819 | Servo after zerometrics | Servo after nooverflow |
| --- | --- | --- |
| Original | ec0dea34b2f677f2c504b15ca28681a9f2ec193b | 4913e9edbef1aec6b806ff2f3e7cf4fcc16963ef |
| Formatted | 2ae821d5bdd19d6b0b52fa647d91439bd8b215bd | b823f972127a944ee3fd997dcaec18a9fa26b8b9 |

The [textcount reconciliation](servo/acid3-local/textcount.patch) extends the SVGTextContentElement already present since private stage 658. It preserves LengthAdjust and the existing SVG text interfaces while adding getNumberOfChars and the XML whitespace hints. Review those interfaces and whitespace behavior together on the new parent. The other fifteen source changes retain the earlier diff content and context. Git blob IDs and line positions are regenerated as needed.

At a later tip, inspect the newly generated digests. A change to an existing hunk, ambiguous context, unexpected dependency mapping or unknown prefix stops preparation. Review the conflicting source manually and prepare a new verified package before continuing.

## Evidence

Preserve the original checkout and all saved reports. The output keeps original private pin records and the browser metadata needed by the source scripts. It excludes archived reports. The appended entries carry only names, source files and complete source trees. They have no new scores or WPT result claims. Keep the pinned suite, references and expectations unchanged. Run the formatting guard and fresh platform comparisons separately on each selected endpoint. Record the actual parent, platform and binary hash with each new report.
