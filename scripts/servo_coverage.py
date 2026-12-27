"""Join the coverage plan to saved evidence without combining unlike counts."""
from collections import Counter


def build(checklist, plan, libraries):
    groups = {group["name"]: group["checks"] for group in checklist}
    assigned = Counter(row["group"] for row in plan if "group" in row)
    if set(assigned) != set(groups) or any(count != 1 for count in assigned.values()):
        raise ValueError("Coverage plan must name every readiness group exactly once")
    if len({row["id"] for row in plan}) != len(plan):
        raise ValueError("Duplicate coverage domain")
    return {"domains": [{**row, "checks": groups.get(row.get("group"), [])} for row in plan],
            "libraries": library_rows(libraries) if libraries is not None else None}


def library_rows(saved):
    """Read historical app summaries, apart from WPT and library-native suites."""
    browsers = saved["browsers"]
    names = ("patched", "base", "chromium")
    if not all(name in browsers for name in names):
        raise ValueError("Library results need patched, base and Chromium controls")
    apps = set(browsers["patched"])
    if not apps or any(set(browsers[name]) != apps for name in names):
        raise ValueError("Library browsers must report the same nonempty app inventory")
    tries = saved["tries"]
    if type(tries) is not int or tries < 1:
        raise ValueError("Invalid library repeat count")
    rows = []
    for app in sorted(apps):
        row = {"name": app}
        for name in names:
            result = browsers[name][app]
            passed, failed = result["passed"], result["failed"]
            if type(passed) is not int or passed < 0:
                raise ValueError(f"Invalid library pass count for {app}")
            for repeat in failed.values():
                failures, attempts = map(int, repeat.split("/"))
                if not 0 < failures <= attempts <= tries:
                    raise ValueError(f"Invalid library failure repeats for {app}")
            row[name] = {"passed": passed, "total": passed + len(failed), "failed": failed}
        if len({row[name]["total"] for name in names}) != 1:
            raise ValueError(f"Different library denominators for {app}")
        rows.append(row)
    return {**{key: saved[key] for key in ("series", "servo", "tries")}, "rows": rows}
