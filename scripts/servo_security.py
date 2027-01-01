"""Show dated security review evidence, separately from WPT and dependency advisories."""
from collections import Counter


def _validation_records(saved, key, label, statuses, text_key):
    records = saved.get(key, [])
    for row in records:
        if any(not isinstance(row.get(field), str) or not row[field].strip()
               for field in ("id", text_key)):
            raise ValueError(f"Missing {label} identity or {text_key}")
        if not isinstance(row.get("evidence"), list) or not row["evidence"] or any(
                not isinstance(path, str) or not path.strip() for path in row["evidence"]):
            raise ValueError(f"Missing {label} evidence")
    if len({row["id"] for row in records}) != len(records):
        raise ValueError(f"Duplicate {label}")
    if any(row.get("status") not in statuses for row in records):
        raise ValueError(f"Unknown {label} status")
    return [dict(row) for row in records]


def _followup_validations(saved, label):
    followups = _validation_records(saved, "followup_validations", label, {"verified"}, "summary")
    if any(not isinstance(row.get("source_commit"), str) or not row["source_commit"].strip()
           for row in followups):
        raise ValueError(f"Missing {label} source commit")
    return followups


def review_measure(saved, pins):
    findings = saved["findings"]
    if len({row["id"] for row in findings}) != len(findings):
        raise ValueError("Duplicate security finding")
    if any(row["status"] not in ("open", "fixed") for row in findings):
        raise ValueError("Unknown security finding status")
    if any(row["engine"] not in ("servo", "blitz") for row in findings):
        raise ValueError("Unknown security finding engine")
    candidates = []
    for row in findings:
        if row["status"] == "fixed" or not row.get("candidate"):
            continue
        candidate = row["candidate"]
        if "validation_summary" in candidate and (
                not isinstance(candidate["validation_summary"], str) or not candidate["validation_summary"].strip()):
            raise ValueError("Missing candidate validation summary")
        # Keep explicit candidate source coordinates separate from this dated review.
        candidates.append({**candidate, "finding_id": row["id"],
                           "finding_title": row.get("title", row["id"]), "engine": row["engine"],
                           "finding_status": row["status"], "reviewed_commit": saved["commit"],
                           "reviewed_tree": saved["trees"].get(row["engine"])})
    blockers = [row for row in _validation_records(
        saved, "validation_blockers", "validation blocker", {"open", "resolved"}, "title")
        if row["status"] == "open"]
    followups = _followup_validations(saved, "security review follow-up validation")
    opened = [row for row in findings if row["engine"] == "servo" and row["status"] == "open"]
    blitz = sum(row["engine"] == "blitz" and row["status"] == "open" for row in findings)
    blitz_noun = "finding" if blitz == 1 else "findings"
    priorities = Counter(row["priority"] for row in opened)
    confirmed = sum(row.get("runtime_source_confirmed", False) for row in opened)
    paired = sum(row.get("candidate", {}).get("paired_runtime") == "pass" for row in opened)
    historical = saved["servo"] != pins["servo"] or saved["trees"] != pins["patches"][-1]["trees"]
    note = (f"Partial source review on {saved['date']}, through {saved['stage']}, "
            f"repository {saved['commit'][:10]}. "
            + (", ".join(f"{count} {priority}" for priority, count in sorted(priorities.items())) or "No")
            + f" open Servo findings; {blitz} additional Blitz {blitz_noun} counted separately. ")
    fixed = [row for row in findings if row["status"] == "fixed"]
    if fixed:
        note += f"{len(fixed)} of the review's {len(findings)} findings are fixed in the active series. "
    if confirmed:
        noun = "finding" if confirmed == 1 else "findings"
        note += f"Exact-source probes confirm {confirmed} {noun} on the reviewed main tree. "
    if paired:
        noun = "candidate" if paired == 1 else "candidates"
        note += f"{paired} {noun} passed paired regression probes on their recorded source trees. "
    for candidate in candidates:
        if candidate.get("validation_summary"):
            note += f"{candidate['finding_title']} candidate: {candidate['validation_summary'].strip()} "
    if candidates:
        note += "Candidate validation does not close findings in the active series. "
    if blockers:
        noun = "blocker" if len(blockers) == 1 else "blockers"
        note += (f"{len(blockers)} open validation {noun}, separate from security findings: "
                 + "; ".join(row["title"] for row in blockers) + ". ")
    for row in followups:
        note += f"Separate verified validation at {row['source_commit'][:10]}: {row['summary'].strip()} "
    if followups:
        note += "These follow-ups do not change security finding counts or WPT scores. "
    if saved.get("same_pin_unpatched_browser_comparison"):
        note += "Separate unpatched-pin policy probes confirm patch attribution. "
    else:
        note += "Candidate checks are separate from an unpatched-pin browser comparison. "
    note += "No complete per-patch runtime or fresh sanitizer validation; this is not a security score."
    if historical:
        note += " The active source trees have changed since this review."
    noun = "finding" if len(opened) == 1 else "findings"
    return {"value": f"{len(opened)} open {noun}", "note": note, "historical": historical,
            "candidates": candidates, "validation_blockers": blockers, "followup_validations": followups}


def pending_measure(saved):
    records = [row for row in saved["records"] if "file" in row]
    total = saved["summary"]["tracked_patch_files"]
    if len(records) != total or len({row["file"] for row in records}) != total:
        raise ValueError("Pending validation must account for every patch exactly once")
    counts = Counter(row["status"] for row in records)
    allowed = {"pass", "tree_mismatch", "apply_failed", "before_object_missing"}
    if counts.keys() - allowed:
        raise ValueError("Unknown pending validation outcome")
    followups = _followup_validations(saved, "pending follow-up validation")
    note = (f"Recorded-input replay on {saved['date']}, repository {saved['commit'][:10]}: "
            f"{counts['pass']} matched, {counts['tree_mismatch']} output-tree mismatches, "
            f"{counts['apply_failed']} application failures, {counts['before_object_missing']} unavailable input trees. "
            "Unavailable inputs are not failed patches. This dated snapshot is not a runtime or security pass rate.")
    for row in followups:
        note += f" Verified follow-up at {row['source_commit'][:10]}: {row['summary'].strip()}"
    if followups:
        note += " These follow-ups do not replace the recorded-input replay counts."
    return {"value": f"{counts['pass']} of {total} trees matched", "note": note, "historical": True,
            "followup_validations": followups}
