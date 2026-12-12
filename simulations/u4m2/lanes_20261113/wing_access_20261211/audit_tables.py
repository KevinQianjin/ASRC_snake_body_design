"""Cross-check an unpacked delivery with the Python standard library only.

This verifies the exported data, not the rod model. Use verify_release.py
inside the repository for mechanics and replay-payload checks.
"""

from collections import Counter, defaultdict
from pathlib import Path
import csv, gzip, hashlib, itertools, json, math
import xml.etree.ElementTree as ET

R = Path(__file__).resolve().parent / "results"


def load(path):
    return json.loads((R / path).read_text())


def table(path):
    with (R / path).open(newline="") as f:
        return list(csv.DictReader(f))


def close(a, b):
    assert math.isclose(float(a), float(b), abs_tol=1e-7, rel_tol=0), (a, b)


def audit():
    cov = load("coverage.json")
    status = {r["id"]: r for r in table("fasteners.csv")}
    assert len(status) == 168 and len(table("fasteners.csv")) == 168
    assert Counter(r["evidence"] for r in status.values()) == cov["evidence"]
    ids = {i for i, t in status.items() if t["evidence"] == "Verified round trip"}
    assert len(ids) == cov["source_panel_round_trips"]
    assert {i for i, t in status.items() if t["new_pass"] == "1"} == set(cov["new"]) <= ids
    assert (
        set(load("selected_static.json"))
        == set(cov["static_only"])
        == {i for i, t in status.items() if t["evidence"] == "Loaded hold only"}
    )
    root = ET.parse(R / "coverage_map.svg").getroot()
    titles = [e.text.split(" | ")[0] for e in root.findall(".//{*}g/{*}title")]
    assert sorted(titles) == sorted(status)
    backlog = table("open_targets.csv")
    assert len(backlog) == len(status) - len(ids)
    assert {r["id"] for r in backlog} == set(status) - ids
    assert all(r["evidence"] == status[r["id"]]["evidence"] for r in backlog)
    ports = table("target_port_status.csv")
    assert len(ports) == 504
    assert {(r["id"], r["port"]) for r in ports} == set(
        itertools.product(status, ["oval", "rib-1", "rib-2"])
    )
    assert {r["id"] for r in ports if r["status"] == "Verified round trip"} == ids
    for r in ports:
        if r["status"] == "Verified round trip":
            assert r["receipt_sha256"] == status[r["id"]]["receipt_sha256"]
    plan = load("inspection_schedule.json")
    seen = set()
    for run in plan["runs"]:
        assert set(run["new_fasteners_in_display_order"]) == set(run["targets"]) - seen
        seen.update(run["targets"])
    assert seen == ids and len(plan["runs"]) == plan["minimum_entries"]
    assert sum(len(r["targets"]) for r in plan["runs"]) == plan["exposures"]
    close(sum(r["duration_s"] for r in plan["runs"]), plan["selected_time_s"])
    close(plan["separate_time_s"] - plan["selected_time_s"], plan["nominal_time_saved_s"])
    margins = table("operating_margins.csv")
    for v in load("tension_reserve.json")["thresholds"]:
        keep = {
            r["id"]
            for r in margins
            if float(r["min_N"]) >= v["floor_N"] and float(r["max_N"]) <= v["ceiling_N"]
        }
        assert len(keep) == v["fasteners"] and keep == set(v["ids"])
    shifts = table("fixture_sensitivity.csv")
    assert len(shifts) == cov["perturbations"] == 12 * len(cov["new"])
    assert {(s["id"], s["translation_axis"], float(s["offset_mm"])) for s in shifts} == set(
        itertools.product(cov["new"], "XYZ", [-1.0, -0.5, 0.5, 1.0])
    )
    assert sum(s["status"] == "boundary pass" for s in shifts) == cov["perturbations_passing"]
    routes = {x["id"]: x for x in table("new_routes.csv")}
    checks = {q["id"]: q for q in load("checks.json")}
    traces = defaultdict(list)
    for r in table("new_timeline.csv"):
        traces[r["id"]].append(r)
    assert set(routes) == set(traces) == set(checks) == set(cov["new"])
    receipt_ids = []
    with gzip.open(R / "receipts.json.gz", "rt") as f:
        for item in json.load(f):
            route = item["trace"]
            i = route["target_id"]
            receipt_ids.append(i)
            packed = json.dumps(route, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
            assert (
                hashlib.sha256(packed).hexdigest()
                == item["trace_sha256"]
                == routes[i]["trace_sha256"]
                == status[i]["receipt_sha256"]
                == checks[i]["trace_sha256"]
            )
    assert sorted(receipt_ids) == sorted(routes)
    for i, rows in traces.items():
        assert rows[0]["phase"] == "Insertion" and rows[-1]["phase"] == "Returned outside"
        close(rows[0]["time_s"], 0)
        close(rows[-1]["time_s"], checks[i]["end_after_s"])
        names = [k for k in rows[0] if k.endswith("_N")]
        commands = [k for k in rows[0] if k.endswith("_command_mm")]
        assert len(names) == len(commands) == 12
        duration = Counter()
        for left, right in itertools.pairwise(rows):
            dt = float(right["time_s"]) - float(left["time_s"])
            assert dt > 0
            duration[left["phase"]] += dt
            if left["phase"] == "Heating and imaging":
                close(right["time_s"], routes[i]["capture_s"])
        close(duration["Heating and imaging"], 10.0)
        close(duration["Settling"], 1.5)
        close(duration["Steer and feed"], duration["Reverse steering and feed"])
        close(duration["Insertion"], duration["Withdrawal"])
        for k in (
            names + commands + ["head_x_mm", "head_y_mm", "head_z_mm", "axis_x", "axis_y", "axis_z"]
        ):
            close(rows[0][k], rows[-1][k])
        force = [float(r[k]) for r in rows for k in names]
        close(min(force), routes[i]["tension_min_N"])
        close(max(force), routes[i]["tension_max_N"])
        assert 2.5 <= min(force) <= max(force) <= 30.0
        assert max(float(r["M6_deg"]) for r in rows) <= 27.0
        assert (
            min(float(r[k]) for r in rows for k in ["body_bound_mm", "head_bound_mm", "rear_bound_mm"])
            >= 5.0
        )
        for k in commands:
            assert all(math.isfinite(float(r[k])) for r in rows)
    viewer = load("viewer_test.json")
    assert viewer["played_entries"] == len(plan["runs"]) and viewer["reviewed_targets"] == len(ids)
    assert viewer["new_targets_checked"] == cov["new"] and not viewer["page_errors"]
    print(
        "Reconciled",
        len(status),
        "fasteners,",
        len(ports),
        "port records,",
        len(ids),
        "verified IDs,",
        len(routes),
        "new routes,",
        sum(map(len, traces.values())),
        "timeline rows and",
        len(shifts),
        "fixture perturbations.",
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    audit()
