# Refreshing Engine progress

Save the complete public result with its usual harness and submit the evidence for
review. Check the stage, build, machine, suite version, whole population and date
in the result diff. A lower score from a complete run is valid. No percentage,
HTML, digest or publication commit is needed for an ordinary result update.

## What runs

* The existing Servo dashboard job on pull requests builds the report once.
  It also checks the report it just wrote with package.py --check-pr. That
  read-only job cannot publish. Its preview stays outside the uploaded report.
* On main, skim-pages.yml generates the report directly from the reviewed checkout
  with servo_dashboard.build(). No run ID, remote artifact, PR output or browser
  request supplies Skim evidence. The separate deployment job rejects a superseded
  main SHA. The github-pages environment and token permissions are unchanged.
* package.py verifies the 12 approved source files, then derives only
  dashboard/data.json, dashboard/index.html and dashboard/notices.txt in a fresh
  directory. It checks the local data hashes, inline script hashes, source revision,
  timestamp and license text again. The checkout and approved reference edition
  stay unchanged. A failed build makes no upload, so the preceding site stays up.
* pages.yml keeps the scheduled and manual comparison reports separate.
  Those artifacts expire after 14 days. The public browser comparison is the
  independently dated, reviewed site/dashboard/latest.json. Refresh it only after
  reviewing its source, date, notice and integrity hashes. Peer runs never
  advance a native, benchmark or full WPT measurement.

## Where results come from

Paths below are relative to servo/. The renderer reads readiness.json and the
existing saved-report readers in scripts/servo_dashboard.py. The source-run link,
notices and result links identify the reviewed revision for the edition.

| Check | Accepted evidence and limits |
| --- | --- |
| Full and settled WPT | results/full/runs.json and the hashed base and deltas, pins.json and results/reference.tsv.gz. The renderer validates parents, sources, platform and URL inventory. Complete and settled counts come from the same rows. Full history must be append-only. |
| WebDriver and accessibility WPT | Settled WPT only. Classic, BiDi and interoperability must sum to the complete run's WebDriver subset. Core-AAM and HTML-AAM use the same run. Focused pairs and pending experiments remain estimates or separate evidence. |
| Screen readers | results/screenreader.json. Save both series and series-default with the same --stage and binary using scripts/servo_screenreader.py as in notes/screen-readers.md. The checked Linux pair predating build fields is identified by its exact digest. Recompute the ten fixtures and all 155 checks. AT-SPI measures the interface. Listening, other platforms and component-only tests cannot substitute for these runs. |
| Real sites | results/sites.json, the complete ordered sites.txt sample, matching browsers and load limit. Chrome reach determines the displayed denominator. Only counts, public sample URLs and the outcome fields for the table are needed. Keep recordings, response bodies and diagnostic logs out of the repository. |
| Library apps | libraries/series.json, verified trees and the entire step list. Only first-try passes count. Missing steps block publication. |
| Speed and graphics | results/speedometer.json and results/jetstream.json use the pinned suite, machine and paired rounds. results/benchmarks.json supplies MotionMark completion only. results/extra/webgpu.tsv.gz is the historical two-run sample. WebGL has its own suite and report. |
| Other checks | The existing readers supply media, pageload, footprint, TLS, privacy, flakiness, process modes, isolation, security, releases and related measures from results/. Labels use the recorded stage or date when available. Fuzzing and Downloads are historical note-based figures. Unsupported or unmeasured entries stay separate. |

Review a new population, platform, suite version or changed schema explicitly
before updating the reference and its checks. Individual source dates belong
to their own tests. The headline dates the saved results, and the full run
also carries the date of the full-run ledger commit.

## Reviewing dashboard changes

Keep the engineering notes in site/dashboard/index.html separate from the measured
report. For each topic link the public issue or pull request, check its status and
date, and move completed work to the changelog with its test evidence and limits.
For a template change, review the HTML diff and update its SHA-256 in package.py.
If an inline script changes, update its CSP hash first. Never change a digest to
accept an unexplained difference.

The Chrome comparison uses the latest complete settled run and the pinned
reference, not latest.json. The two directional differences must reconcile
with the pass totals. Compare gains and losses only across compatible full runs.
Check #development and #engines at narrow and wide widths in the preview.

## Local checks

Use a full checkout with Python 3.11 or newer. Run these from the repository root.
The first command runs lightweight checks. The second reproduces the sealed site
template. The third builds the complete edition from committed results without
running any browser suite. Choose fresh output directories. The local run ID is
only a placeholder for the source link and must never be used for deployment.

    python3 -I -m unittest discover -s .github/pages
    python3 -I .github/pages/package.py .runs/skim-reference
    GITHUB_SHA="$(git rev-parse HEAD)" GITHUB_RUN_ID=1 python3 -I .github/pages/package.py .runs/skim-preview --refresh

Serve the output over local HTTP and check /dashboard/, #readiness and #removals.
A failed input should be fixed or reverted through review. Do not republish
an older workflow run over a newer release or approve raw recordings, secrets,
local paths or private receipts.
