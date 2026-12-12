"""Cross-check an unpacked delivery with the Python standard library only.

This verifies the exported data, not the rod model. Use bash reproduce.sh --check
inside the repository for replay-payload checks or --resolve to rerun the mechanics.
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
    assert plan["repeated_exposures"] == 0 and plan["exposures"] == len(ids)
    assert plan["fasteners"] == len(ids) and plan["open_fasteners"] == len(backlog)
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
    lower = {i for i, t in status.items() if t["area"] == "1" and float(t["native_y_mm"]) < -310.0}
    assert set(cov["lower_strip"]["verified"]) == lower & ids
    assert set(cov["lower_strip"]["open"]) == lower - ids
    assert len(lower) == cov["lower_strip"]["total"]
    for area in cov["areas"]:
        members = {i for i, t in status.items() if int(t["area"]) == area["area"]}
        assert len(members) == area["local_holds"]
        assert len(members & ids) == area["source_aperture_passes"]
    assert cov["new_trace_knots"] == sum(int(t["knots"]) for t in routes.values())
    assert cov["new_independent_states"] == sum(int(t["independent_states"]) for t in routes.values())
    batch = table("continuation.csv")
    previous = {i for i, r in status.items() if r["previous_evidence"] != "Verified round trip"}
    assert len(batch) == len(previous) == 41
    assert {r["id"] for r in batch} == previous
    assert {r["id"] for r in batch if r["accepted_source"]} == set(routes)
    assert all(int(r["nonlinear_fits"]) > 0 for r in batch)
    windows = table("window_screen.csv")
    assert len(windows) == 123 and sum(int(r["rigid_tests"]) for r in windows) == 3030720
    assert {(r["id"], r["port"]) for r in windows} == set(
        itertools.product(previous, ["oval", "rib-1", "rib-2"])
    )
    assert sum(int(r["withdrawal_attempts"]) for r in batch) == len(table("withdrawal_trials.csv"))
    for r in table("bore_checks.csv"):
        gap = float(r["adapter_clearance_mm"])
        assert float(r["grid_0p1_lower_mm"]) - 1e-5 <= gap <= float(r["grid_0p1_upper_mm"]) + 1e-5
        assert abs(float(r["witness_error_mm"])) < 1e-5
    with gzip.open(R / "partial_circular_paths.json.gz", "rt") as f:
        partial = json.load(f)
    stops = table("circular_stops.csv")
    assert len(stops) == 6 * len(partial)
    for v in stops:
        close(partial[v["trial"]]["depth"][-1], v["last_depth_mm"])
        assert float(v["body_4_sub_lower_mm"]) <= float(v["body_32_sub_lower_mm"]) + 1e-6
        assert float(v["body_32_sub_lower_mm"]) <= float(v["body_32_sub_upper_mm"])
    refined = {k for k, v in routes.items() if v["clearance_method"] == "refined body and swept shaft"}
    assert (
        refined
        == set(cov["refined_method_ids"])
        == {i for i, v in routes.items() if v["access"] == "rib-2"}
    )
    assert cov["original_method_total"] == len(ids) - len(refined) == 135
    assert {x["id"] for x in stops} & routes.keys() <= refined
    if refined:
        assert load("refined_check.json") == checks["A2-003"]
        with gzip.open(R / "refined_receipt.json.gz", "rt") as f:
            circular = json.load(f)
        assert circular["trace_sha256"] == checks["A2-003"]["trace_sha256"]
        assert len(checks["A2-003"]["checked_edges"]) == 103
        runs = [r for r in plan["runs"] if "A2-003" in r["targets"]]
        assert len(runs) == 1 and set(runs[0]["targets"]) == refined
        if len(refined) > 1:
            trip = load("circular_pass.json")
            assert trip["port"] == "rib-2" and trip["external_setups"] == 1
            assert [q["id"] for q in trip["events"]] == runs[0]["targets"]
            close(trip["duration_s"], runs[0]["duration_s"])
            previous = -2.0
            for q in trip["events"]:
                assert q["trace_sha256"] == checks[q["id"]]["trace_sha256"]
                assert q["exposure_start_s"] >= previous + 1.5 - 1e-8
                close(q["capture_s"] - q["exposure_start_s"], 10.0)
                previous = q["capture_s"]
            for k in refined - {"A2-003"}:
                suffix = load(k + "_suffix.json")
                assert suffix["trials"][-1]["sha256"] == checks[k]["trace_sha256"]
                assert suffix["shared_sha256"] == checks["A2-003"]["trace_sha256"]
        combined = table("circular_timeline.csv")
        assert combined[0]["phase"] == "Insertion" and combined[-1]["phase"] == "Returned outside"
        assert all(float(v["time_s"]) > float(u["time_s"]) for u, v in itertools.pairwise(combined))
        for k, v in combined[0].items():
            if k not in ("phase", "id", "time_s"):
                if not k.endswith("_bound_mm"):
                    close(v, combined[-1][k])
        close(combined[-1]["time_s"], trip["duration_s"])
        shots = [r for r in combined if r["phase"] == "Heating and imaging"]
        assert [r["id"] for r in shots] == runs[0]["targets"]
        for r, e in zip(shots, trip["events"], strict=True):
            close(r["time_s"], e["exposure_start_s"])
            reference = next(v for v in traces[r["id"]] if v["phase"] == "Heating and imaging")
            for k in r:
                if k.endswith(("_N", "_command_mm")) or k.startswith(
                    ("head_x", "head_y", "head_z", "axis_")
                ):
                    close(r[k], reference[k])
        assert all(
            min(float(r[k]) for k in ("body_bound_mm", "head_bound_mm", "rear_bound_mm")) >= 5
            for r in combined
        )
        rear = load("rear_sweep.json")
        assert 5 <= rear["bound_mm"] <= rear["analytic_gap_mm"] <= rear["bound_mm"] + 0.05001
    with gzip.open(R / "refined_paths.json.gz", "rt") as f:
        exploratory = json.load(f)
    dense = table("refined_trials.csv")
    assert len(dense) == len(exploratory)
    for v in dense:
        assert v["label"] in exploratory
        close(v["end_depth_mm"], exploratory[v["label"]]["depth"][-1])
        assert v["id"] not in routes or v["id"] in refined
    exposure = {r["id"]: r for r in table("exposures.csv")}
    assert set(exposure) == set(routes)
    for ident, e in exposure.items():
        q = routes[ident]
        assert int(e["camera_first_hits"]) == int(e["heating_first_hits"]) == 5
        assert e["trace_sha256"] == q["trace_sha256"]
        gaps = [float(e[f"standoff_{j}_mm"]) for j in range(1, 10)]
        assert min(gaps) >= 3.0 and max(gaps) <= 28.0
        close(e["standalone_finish_s"], q["capture_s"])
        assert abs(min(gaps) - float(q["standoff_min_mm"])) < 1.0e-6
        assert abs(max(gaps) - float(q["standoff_max_mm"])) < 1.0e-6
    focus = table("view_offsets.csv")
    assert len(focus) == 24
    for v in focus:
        lost = set(v["failed_views"].split())
        assert lost <= routes.keys()
        assert len(routes) - len(lost) == int(v["qualified_views"])
        assert set(v["failed_circular_views"].split()) == lost & refined
        assert int(v["all_circular_views_preserved"]) == int(not (lost & refined))
    slide = table("axial_windows.csv")
    assert len(slide) == 21 and sum(int(s["translations"]) for s in slide) == 2128967
    assert {s["id"] for s in slide if int(s["static_hits"])} == {"A2-003", "A2-006"}
    trials = table("branch_trials.csv")
    assert set(t["id"] for t in trials) >= {r["id"] for r in backlog}
    for r in trials:
        q = load(r["trial"])
        assert q["id"] == r["id"] and len(q["history"]) == int(r["iterations"])
        assert len(q["options"]) == int(r["capture_fits"])
    viewer = load("viewer_test.json")
    assert viewer["round_port_captures"] == len(refined)
    assert viewer["continuation_buttons"] == 41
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
