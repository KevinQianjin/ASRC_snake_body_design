"""Check the exported schedules and continuous support travel outside the motion solver."""

from pathlib import Path
import csv, gzip, hashlib, json
import numpy as np

BASE = Path(__file__).resolve().parent / "results"


OLD = BASE.parent.parent / "wing_oval_20261212/results"


def load(p):
    return (
        json.loads(gzip.decompress(p.read_bytes())) if p.suffix == ".gz" else json.loads(p.read_bytes())
    )


def csv_rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def follow(e):
    a, b = e["a"], e["b"]
    pa = np.array(a["support_mm"])
    pb = np.array(b["support_mm"])
    if not e["rigid"]:
        return np.vstack((pa, pb)), 0.0
    q, r = map(np.array, e["rigid"])
    # Enclose any continuous extrema by arc sagitta on a fine temporal grid.
    angle = r[3] - q[3]
    n = max(1, int(np.ceil(abs(angle) * 1000.0)))
    t = np.linspace(0.0, 1.0, n + 1)
    v = pa - q[:3]
    c, s = np.cos(angle * t), np.sin(angle * t)
    P = (
        np.stack([v[0] * c + v[2] * s, np.full_like(c, v[1]), -v[0] * s + v[2] * c], axis=1)
        + q[:3]
        + t[:, None] * (r - q)[:3]
    )
    assert np.linalg.norm(P[-1] - pb) < 1.0e-6
    return P, float(np.hypot(v[0], v[2]) * (1 - np.cos(0.5 * abs(angle) / n)))


def validate(folder):
    m = load(folder / "metrics.json")
    plan = load(folder / "sweeps.json")
    assert sha(folder / "sweeps.json") == m["step_hash"]
    for k, h in m["source_hashes"].items():
        assert sha(BASE / "states" / (k + ".npz")) == h
    events = csv_rows(folder / "captures.csv")
    commands = csv_rows(folder / "commands.csv")
    assert len(commands) == m["recorded_frames"] and len(plan) == m["entries"]
    assert len(events) == 168 and sorted(r["id"] for r in events) == sorted(
        t["id"] for t in load(OLD / "bay/targets.json")
    )
    runs = load(folder / "mission.json.gz")
    assert len(runs) == m["entries"]
    output = []
    bounds = []
    all_keys = []
    elapsed = 0.0
    for label, run in runs.items():
        sequence = run["stages"]
        assert sequence[0]["start_s"] == 0 and sequence[-1]["end_s"] == run["duration_s"]
        for i, e in enumerate(sequence):
            if i:
                assert e["start_s"] == sequence[i - 1]["end_s"]
            assert min(e["gaps_mm"]) >= 5.0 and e["end_s"] > e["start_s"]
            for v in (e["a"], e["b"]):
                assert (
                    min(v["tensions_N"]) >= 2.5 and len(v["tensions_N"]) == len(v["commands_mm"]) == 12
                )
                assert v["residual_Nm"] <= 2.0e-7 and v["tangent"] > 1.0e-7
                F = np.asarray(v["head_frame"])
                assert abs(np.linalg.det(F) - 1.0) < 1.0e-7
        for stop in run["events"]:
            all_keys.append(stop["id"])
            phase = next(q for q in sequence if q["end_s"] == stop["capture_s"])
            assert phase["phase"] == "Heating and imaging" and phase["a"] == phase["b"]
            assert (
                phase["start_s"] == stop["heat_start_s"]
                and abs(phase["end_s"] - phase["start_s"] - 10.0) < 1.0e-8
            )
            assert abs(stop["elapsed_capture_s"] - elapsed - stop["capture_s"]) < 1.0e-7
        elapsed += run["duration_s"]
        parts, err = zip(*(follow(e) for e in sequence))
        pts = np.vstack(parts)
        pad = 2 * max(err)
        spans = np.ptp(pts, axis=0)
        bounds.append((label, pts.min(axis=0) - max(err), pts.max(axis=0) + max(err)))
        assert pad < 0.001 and pts[:, 1].max() < -25.5
        output.append(
            dict(
                run=label,
                x_span_mm=spans[0],
                y_span_mm=spans[1],
                z_span_mm=spans[2],
                max_span_underestimate_mm=pad,
                travel_mm=np.linalg.norm(np.diff(pts, axis=0), axis=1).sum(),
            )
        )
    assert abs(elapsed - m["duration_s"]) < 1.0e-7 and all_keys == [e["id"] for e in events]
    bounds.append(
        ("Combined", np.min([x[1] for x in bounds], axis=0), np.max([x[2] for x in bounds], axis=0))
    )
    write_csv(
        folder / "rear_support.csv",
        [
            dict(run=k, axis=a, lower_mm=lo[i], upper_mm=hi[i], span_mm=hi[i] - lo[i])
            for k, lo, hi in bounds
            for i, a in enumerate("XYZ")
        ],
    )
    with (folder / "fixture.csv").open("w", newline="") as f:
        table = csv.DictWriter(f, fieldnames=output[0].keys())
        table.writeheader()
        table.writerows(output)
    print(
        folder.name,
        "total support distance",
        round(sum(e["travel_mm"] for e in output), 2),
        "max spans",
        np.round(np.max([[q["x_span_mm"], q["y_span_mm"], q["z_span_mm"]] for q in output], axis=0), 3),
    )


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def screen(folder, tag, controlled=True):
    q = csv_rows(folder / "commands.csv")
    r = csv_rows(folder / "passes.csv")
    v = csv_rows(folder / "captures.csv")
    caps = load(folder / "metrics.json")
    names = [k for k in q[0] if k.endswith("_N")]
    assert len(names) == 12
    perpass = []
    for row in r:
        subset = [x for x in q if x["run"] == row["run"]]
        N = np.array([[float(s[k]) for k in names] for s in subset])
        elapsed = np.array([float(s["run_s"]) for s in subset])
        assert np.all(np.diff(elapsed) > 0) and abs(elapsed[-1] - float(row["duration_s"])) < 1.0e-7
        assert np.min(N) >= 2.5
        M5 = max(float(s["M5_deg"]) for s in subset)
        M6 = max(float(s["M6_deg"]) for s in subset)
        assert abs(float(row["tension_max_N"]) - N.max()) < 1.0e-8
        if controlled:
            assert N.max() <= 30.0 and M5 <= 105.0 and M6 <= 27.0
            assert all(
                float(s["tangent"]) > 1.0e-7 and float(s["residual_Nm"]) <= 2.0e-7 for s in subset
            )
        perpass.append(
            dict(
                run=row["run"],
                views=int(row["stops"]),
                max_N=N.max(),
                min_N=N.min(),
                peak_rope=names[N.argmax() % 12][:-2],
                M5_deg=M5,
                M6_deg=M6,
                high_margin_N=30.0 - N.max(),
                low_margin_N=N.min() - 2.5,
                M5_margin_deg=105.0 - M5,
                M6_margin_deg=27.0 - M6,
            )
        )
    assert sum(r["views"] for r in perpass) == 168
    for e in v:
        assert 3.0 <= float(e["standoff_min_mm"]) <= float(e["standoff_max_mm"]) <= 28.0
        assert [
            int(e[k]) for k in ["matched_camera_rays", "matched_heating_rays", "front_grid_rays"]
        ] == [5, 5, 9]
        assert float(e["max_hit_error_mm"]) <= 0.85 and float(e["line_to_nonadjacent_arm_min_mm"]) > 0
    if controlled:
        for r in load(folder / "mission.json.gz").values():
            m = r["stages"]
            assert np.max(np.asarray(m[0]["a"]["nodes_mm"])[:, 1]) + 31.5 <= -30.999
            for k in ["root_mm", "nodes_mm", "head_frame", "commands_mm", "support_mm", "tensions_N"]:
                np.testing.assert_allclose(m[0]["a"][k], m[-1]["b"][k], atol=1.0e-7, rtol=0.0)
            for i, e in enumerate(m):
                if e["phase"] == "Heating and imaging":
                    assert (
                        m[i - 1]["phase"] == "Settle"
                        and abs(e["start_s"] - m[i - 1]["start_s"] - 1.5) < 1.0e-7
                    )
                delta = e["end_s"] - e["start_s"]
                assert (
                    np.max(np.abs(np.subtract(e["a"]["commands_mm"], e["b"]["commands_mm"])))
                    <= 12.0 * delta + 1.0e-7
                )
                for field in ["support_mm", "root_mm"]:
                    assert (
                        np.linalg.norm(np.subtract(e["a"][field], e["b"][field]))
                        <= 30.0 * delta + 1.0e-6
                    )
                if e["rigid"]:
                    a, b = e["rigid"]
                    assert np.rad2deg(abs(a[3] - b[3])) <= 10 * delta + 1.0e-6
        write_csv(folder / "headroom.csv", perpass)
    levels = [
        (40, 65, 110),
        (38, 40, 108),
        (36, 38, 107),
        (35, 35, 106),
        (32, 30, 105),
        (30, 27, 105),
        (29.9, 27, 105),
        (29.8, 27, 105),
        (30, 26.9, 105),
        (30, 27, 104),
        (30, 27, 100),
        (28, 25, 100),
    ]
    ladder = []
    for f, m6, m5 in levels:
        passing = [k for k in perpass if k["max_N"] <= f and k["M5_deg"] <= m5 and k["M6_deg"] <= m6]
        ladder.append(
            dict(
                schedule=tag,
                cap_N=f,
                M6_deg=m6,
                M5_deg=m5,
                passing_views=sum(p["views"] for p in passing),
                passing_runs=len(passing),
                failed_runs=" ".join(p["run"][-2:] for p in perpass if p not in passing),
            )
        )
    return ladder


def main():
    assert sha(OLD / "bay/scene.npz") == load(OLD / "registration.json")["mesh_sha256"]
    assert sha(OLD / "ASRC-single-oval-bay.step") == load(OLD / "cad_check.json")["sha256"]
    allrows = []
    methods = [
        ("Previous balanced", OLD / "balanced"),
        ("Previous active", OLD),
        ("Initial constrained", BASE / "first"),
        ("Grouped", BASE / "grouped"),
        ("Selected", BASE),
    ]
    table = []
    for tag, path in methods:
        controlled = not tag.startswith("Previous")
        if controlled:
            validate(path)
        allrows.extend(screen(path, tag, controlled))
        x = load(path / "metrics.json")
        aux = csv_rows(path / "fixture.csv")
        table.append(
            dict(
                schedule=tag,
                views=x["unique_acquisitions"],
                entries=x["entries"],
                multiple=x["entries_multiple"],
                largest=x["peak_stops"],
                nominal_s=x["duration_s"],
                dwell_s=x["heat_s"] + x["settle_s"],
                motion_s=x["duration_s"] - 1932.0,
                max_tension_N=x["maximums"]["tension_max_N"],
                max_M6_deg=x["maximums"]["max_M6_deg"],
                max_module_deg=x["maximums"]["max_module_deg"],
                support_mm=sum(float(v["travel_mm"]) for v in aux),
                swept_edges=x["swept_edges"],
            )
        )
    assert min(int(q["stops"]) for q in csv_rows(BASE / "passes.csv")) >= 2
    m = load(BASE / "metrics.json")
    assert abs(m["duration_s"] - float(csv_rows(BASE / "candidates.csv")[0]["nominal_s"])) < 1.0e-7
    write_csv(BASE / "limits.csv", allrows)
    write_csv(BASE / "comparison.csv", table)
    mids = csv_rows(BASE / "midpoints.csv")
    expected = {
        (p["run"], p["source"], i)
        for p in csv_rows(BASE / "passes.csv")
        if p["entry"] == "steer"
        for i in range(int(p["states"]) - 1)
    }
    assert len(mids) == len(expected) == 328
    assert {(m["run"], m["source"], int(m["state_from"])) for m in mids} == expected
    rope_names = [k for k in csv_rows(BASE / "commands.csv")[0] if k.endswith("_N")]
    assert len(rope_names) == 12
    for m in mids:
        assert (m["pass_all"], m["left_rc"], m["right_rc"]) == ("1", "0", "0")
        t = [float(m[k]) for k in rope_names]
        assert all(2.5 <= v <= 30.0 for v in t)
        assert max(t) == float(m["max_N"]) and min(t) == float(m["min_N"])
        assert 0 <= float(m["M5_deg"]) <= 105.0 and 0 <= float(m["M6_deg"]) <= 27.0
        assert 0 <= float(m["residual_Nm"]) <= 2.0e-7 and float(m["tangent"]) > 1.0e-7
        assert float(m["self_gap_mm"]) >= 0.0 and np.isfinite(float(m["max_delta_mm"]))
    print("Half-step equilibrium checks", len(mids), "failures", 0)
    changes = csv_rows(BASE / "changeovers.csv")
    scenario = csv_rows(BASE / "setup_comparison.csv")[-1]
    assert len(changes) == 13 and scenario["schedule"] == "Selected"
    for i, e in enumerate(changes, 1):
        assert e["from_pass"] == f"Run {i:02}" and e["to_pass"] == f"Run {i + 1:02}"
        estimate = max(
            float(e[k]) / v
            for k, v in [
                ("rear_mm", 30),
                ("root_mm", 30),
                ("frame_deg", 10),
                ("max_winch_change_mm", 12),
            ]
        )
        assert abs(estimate - float(e["scenario_s"])) < 1.0e-7
    assert (
        abs(
            sum(float(q["scenario_s"]) for q in changes)
            + table[-1]["nominal_s"]
            - float(scenario["ranked_scenario_s"])
        )
        < 1.0e-6
    )
    print("Reconciled all five schedules. Three capped ledgers verified.")


if __name__ == "__main__":
    main()
