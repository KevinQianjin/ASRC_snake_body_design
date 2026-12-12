"""Join local optimizations to the 41-target register without promoting partial evidence."""

from restore import R
from assemble import table
from collections import Counter
import csv, json


def rows(name):
    with (R / name).open() as f:
        return list(csv.DictReader(f))


def explain(item):
    k = item["id"]
    if k == "A2-030":
        return "Recover body and probe clearance together at the last two stops. Compare a changed approach or a different fixture."
    if k in {"A2-033", "A2-036"}:
        return "Re-centre the body in all three circular sections. Recover the full probe clearance and view."
    if k.startswith("A2"):
        return "Use a different support orientation or entry, then solve a new approach. The fixed upper fixture exhausts the load or bend reserve."
    if k in {"A1-024", "A1-052", "A1-056"}:
        return "Change the approach earlier. Check view ownership and the full probe box before connecting to the existing trajectory."
    return "Try an earlier inboard branch and different fixture roll to reduce M6 bend. Check all 12 loads before the reverse sweep."


def expand(batch):
    grouped = {}
    records = []
    for pat in ("*_via_A1-*.json", "A2-*_branches.json", "A2-*_trim.json", "A2-*_narrow.json"):
        for f in sorted(R.glob(pat)):
            q = json.loads(f.read_text())
            k = q["id"]
            last = q["history"][-1]
            count = Counter(v["status"] for v in q["history"])
            row = dict(
                id=k,
                seed=q["source"],
                trial=f.name,
                iterations=len(q["history"]),
                capture_fits=len(q["options"]),
                outcomes=" | ".join(f"{s} ({n})" for s, n in sorted(count.items())),
                last_screen=last["status"],
                last_bend_deg=last.get("bend", ""),
                last_min_N=last.get("force", ["", ""])[0],
                last_max_N=last.get("force", ["", ""])[1],
                last_body_bound_mm=last.get("body_mm", ""),
                last_probe_plane_mm=last.get("probe_plane_mm", ""),
                scope="Search only",
            )
            grouped.setdefault(k, []).append(row)
            records.append(row)
    table(R / "branch_trials.csv", records)
    axial = {v["id"]: v for v in rows("axial_windows.csv")}
    for item in batch:
        k = item["id"]
        subset = grouped.get(k, [])
        v = axial.get(k, {})
        item.update(
            axial_tests=v.get("translations", 0),
            axial_hits=v.get("static_hits", 0),
            control_fits=len(subset),
            fitted_endpoints=sum(v["capture_fits"] for v in subset),
            control_trials=" | ".join(z["trial"] for z in subset),
            method=("original" if item["opening"] == "oval" else "refined body and swept shaft")
            if item["accepted_source"]
            else "",
        )
    backlog = rows("open_targets.csv")
    for item in backlog:
        k = item["id"]
        records = grouped[k]
        item["additional_branch_tests"] = " | ".join(v["trial"] for v in records)
        item["final_branch_screens"] = " | ".join(v["last_screen"] for v in records)
        item["recommended_next_check"] = explain(item)
    table(R / "open_targets.csv", backlog)
