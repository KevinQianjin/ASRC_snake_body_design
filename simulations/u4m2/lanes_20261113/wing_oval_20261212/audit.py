"""Replay the reduced search solution, check every sweep, and export station evidence."""

import json, hashlib, csv, sys, gzip
from pathlib import Path
from bay import J, OUT, scene, read, save, np
from connect import data, Q, qs, Geometry, make_shapes
from cast import bridge, feed, yaw, spin, optical_test
from limits import limit
from common import new_model, inject
from rod_catalog import FixedWinch, COIL_PLANE_MM, LENS_PLANE_MM, HEAD_COM_MM
from scipy.spatial.transform import Rotation
from time import monotonic

ROPE = [f"{b}_{direction}" for b in "ABC" for direction in ["up", "right", "down", "left"]]


def table(name, values):
    with (OUT / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def matrix(v):
    return np.array(v).tolist()


def loads(s):
    return dict(zip([r + "_N" for r in ROPE], s["tensions_N"]))


def fresh(d):
    b = d["base"]
    assert b[1, 0] > 0.01 and abs(np.linalg.det(b) - 1) < 1e-7
    m = new_model()
    m.plant.orient(b)
    m.winch = FixedWinch(m.plant)
    sam = []
    with limit(np.inf, True):
        for i, z in enumerate(d["z"]):
            R = d["rest"][i].reshape(3, 4) / 1000.0
            f = m.winch.drive.force(z, R)
            K = m.winch.drive.stability(z, R, f)
            ix, x = inject(m, b, z, R * 1000.0, K)
            np.testing.assert_allclose(x.nodes, d["nodes"][i], atol=2.0e-6, rtol=0.0)
            np.testing.assert_allclose(x.frames[-1], d["frames"][i, -1], atol=1.0e-7, rtol=0.0)
            np.testing.assert_allclose(x.force, d["tension"][i], atol=2.0e-6, rtol=0.0)
            np.testing.assert_allclose(x.bend, d["bend"][i], atol=1.0e-6, rtol=0.0)
            assert x.residual <= 2e-7 and min(x.force) >= 2.5 and x.self_gap >= 0.0 and K > 1e-7
            sam.append(
                dict(
                    tensions_N=x.force.tolist(),
                    commands_mm=x.rest.tolist(),
                    bend_deg=x.bend.tolist(),
                    tangent=float(K),
                    residual_Nm=float(x.residual),
                    self_gap_mm=float(x.self_gap),
                )
            )
    return sam


def optical_proof(w, g, t, s):
    coil = optical_test(w, g, t, s)
    if coil is None:
        raise ValueError("thermal footprint or camera failed " + t["id"])
    tip = s[0][-1]
    axis = s[2][0]
    i = t["owner"]
    p = w.centers[5 * i : 5 * i + 5]
    assert len(p) == 5
    lens = tip + LENS_PLANE_MM * axis
    face = tip + COIL_PLANE_MM * axis
    src = np.vstack((np.tile(lens, (5, 1)), p - np.outer((p - face) @ axis, axis)))
    target = np.vstack([p, p])
    distance, tri = w.first_hit(src, target)
    assert np.all(tri >= 0) and np.all(w.part_ids[tri] == i)
    error = np.max(np.abs(distance - np.linalg.norm(target - src, axis=1)))
    assert error <= 0.85 + 1e-8 and 3.0 <= coil[0] <= coil[1] <= 28.0
    # Include the shaft and all non-adjacent sections in the line-of-sight
    # check. The terminal module joins the camera housing directly.
    nodes = s[0][:-8]
    seg = np.diff(nodes, axis=0)
    y = src[:, None] + (target - src)[:, None] * np.linspace(0.0, 1.0, 33)[None, :, None]
    rel = y[:, :, None] - nodes[:-1]
    u = np.clip((rel * seg).sum(axis=3) / (seg**2).sum(axis=1), 0.0, 1.0)
    gap = (
        np.linalg.norm(rel - seg * u[:, :, :, None], axis=3) - np.r_[20.0, np.repeat(31.5, len(seg) - 1)]
    )
    gap = (gap.min(axis=(1, 2)) - np.linalg.norm(target - src, axis=1) / 64.0).min()
    assert gap > 0.0, (t["id"], gap)
    return dict(
        standoff_min_mm=float(coil[0]),
        standoff_max_mm=float(coil[1]),
        matched_camera_rays=5,
        matched_heating_rays=5,
        front_grid_rays=9,
        max_hit_error_mm=float(error),
        line_to_nonadjacent_arm_min_mm=float(gap),
    )


def slot(shape, samp, i):
    return dict(
        **samp[i],
        state_ix=i,
        support_mm=matrix(shape[0][0]),
        root_mm=matrix(shape[0][1]),
        nodes_mm=matrix(shape[0][1:]),
        head_frame=matrix(shape[2].T),
    )


def rate_bound(a, b, rigid):
    # A nominal simulation clock only. The fixture receives a separate
    # velocity budget, including the additional speed from yaw about +Y.
    distance = max(float(np.linalg.norm(np.subtract(a[k], b[k]))) for k in ["root_mm", "support_mm"])
    turns = 0.0
    if rigid:
        u, v = np.array(rigid)
        dr = abs(u[3] - v[3])
        r = max(np.linalg.norm((np.asarray(a[k]) - u[:3])[[0, 2]]) for k in ["support_mm", "root_mm"])
        distance = max(distance, np.linalg.norm(u[:3] - v[:3]) + dr * r)
        turns = np.rad2deg(dr) / 10.0
    return max(
        float(distance) / 30.0,
        float(np.max(np.abs(np.subtract(a["commands_mm"], b["commands_mm"])))) / 12.0,
        turns,
        0.001,
    )


def audit_one(w, g, ts, G, job, d, samp):
    entry = job["entry"]
    name = entry["source"]
    mode = entry["mode"]
    rootq = Q(entry)
    stages = []
    events = []
    clock = 0.0
    sh = make_shapes(g, d)
    anchor = qs(sh[0], rootq)

    def emit(a, b, label, gaps, rigid=None, duration=None):
        nonlocal clock
        assert min(gaps) >= 5.0 and np.isfinite(gaps).all()
        if stages:
            for k in ["root_mm", "nodes_mm", "support_mm", "head_frame", "tensions_N", "commands_mm"]:
                np.testing.assert_allclose(stages[-1]["b"][k], a[k], atol=1e-6, rtol=0.0)
        sec = rate_bound(a, b, rigid) if duration is None else duration
        stages.append(
            dict(
                start_s=clock,
                end_s=clock + sec,
                phase=label,
                a=a,
                b=b,
                gaps_mm=matrix(gaps),
                rigid=rigid,
            )
        )
        clock += sec

    def turn(s, qa, qb, label):
        rc, mg = G.proof(s, [qa, qb])
        assert rc == 0, (job["name"], label, qa, qb, rc)
        a, b = qs(s, qa), qs(s, qb)
        emit(slot(a, samp, 0), slot(b, samp, 0), label, mg[0], matrix([qa, qb]))

    def chord(a, b, i, j, label):
        rc, mg = bridge(G, a, b)
        assert rc == 0, (job["name"], label, i, j, rc)
        emit(slot(a, samp, i), slot(b, samp, j), label, mg)

    if mode == "fixture":
        q = entry["q"]
        np.testing.assert_allclose(q[0], np.zeros(4), atol=1e-9)
        for i in range(len(q) - 1, 0, -1):
            turn(anchor, q[i], q[i - 1], "Move support into bay")
    else:
        shapes = [qs(s, rootq) for s in sh]
        outside = feed(shapes[-1])
        assert outside is not None
        chord(outside, shapes[-1], len(sh) - 1, len(sh) - 1, "Insert from below")
        for i in range(len(sh) - 1, 0, -1):
            chord(shapes[i], shapes[i - 1], i, i - 1, "Steer and feed")
    inbound = list(stages)
    exterior = stages[0]["a"]
    assert np.max(np.asarray(exterior["nodes_mm"])[:, 1]) + 31.5 <= -30.999
    outside = qs(anchor, entry["q"][-1]) if mode == "fixture" else outside
    assert outside[1][:, 1].max() <= -30.999 and outside[0][0, 1] < -25.5
    assert np.linalg.norm(job["path"][0]["q"] - rootq) < 1e-6
    q0 = rootq
    for k, v in enumerate(job["path"]):
        q = np.asarray(v["q"])
        if k and np.linalg.norm(q - q0) > 1.0e-8:
            turn(sh[0], q0, q, "Traverse between views")
        q0 = q
        if "id" in v:
            s = qs(sh[0], q)
            rc, gap = G.proof(s, np.zeros((2, 4)))
            assert rc == 0
            target = ts[v["id"]]
            opt = optical_proof(w, g, target, s)
            f = slot(s, samp, 0)
            emit(f, f, "Settle", gap[0], duration=1.5)
            start = clock
            emit(f, f, "Heating and imaging", gap[0], duration=10.0)
            h = np.array(f["nodes_mm"][-1])
            a = np.asarray(f["head_frame"])[:, 0]
            events.append(
                dict(
                    id=v["id"],
                    run=job["run"],
                    stop=len(events) + 1,
                    heat_start_s=start,
                    capture_s=clock,
                    x_mm=h[0],
                    y_mm=h[1],
                    z_mm=h[2],
                    axis_x=a[0],
                    axis_y=a[1],
                    axis_z=a[2],
                    yaw_deg=np.rad2deg(np.arctan2(a[2], a[0])),
                    pitch_deg=np.rad2deg(np.arcsin(np.clip(a[1], -1, 1))),
                    **opt,
                    **loads(f),
                )
            )
    np.testing.assert_allclose(q0, rootq, atol=1.0e-7, rtol=0.0)
    if mode == "fixture":
        for i in range(1, len(entry["q"])):
            turn(anchor, entry["q"][i - 1], entry["q"][i], "Move support out")
    else:
        for i in range(len(sh) - 1):
            chord(shapes[i], shapes[i + 1], i, i + 1, "Reverse steering")
        chord(shapes[-1], outside, len(sh) - 1, len(sh) - 1, "Withdraw")
    for k in ["nodes_mm", "head_frame", "support_mm", "commands_mm", "tensions_N"]:
        np.testing.assert_allclose(stages[0]["a"][k], stages[-1]["b"][k], atol=1e-7)
    ids = [e["id"] for e in events]
    fr = [z["a"] for z in stages] + [stages[-1]["b"]]
    ten = np.array([f["tensions_N"] for f in fr])
    bends = np.array([f["bend_deg"] for f in fr])
    rear = np.array([f["support_mm"] for f in fr])
    angle = float(np.rad2deg(np.arccos(np.clip(d["base"][1, 0], -1.0, 1.0))))
    dur = clock
    peak, r = np.unravel_index(ten.argmax(), ten.shape)
    row = dict(
        run=job["run"],
        panel=ids[0][:2],
        stops=len(ids),
        source=name,
        entry=mode,
        states=len(samp),
        duration_s=dur,
        first_capture_s=events[0]["capture_s"],
        last_capture_s=events[-1]["capture_s"],
        first_peak_s=stages[peak]["start_s"],
        tilt_from_vertical_deg=angle,
        sweep_min_mm=float(np.min([v["gaps_mm"] for v in stages])),
        tension_max_N=float(ten.max()),
        tension_min_N=float(ten.min()),
        peak_rope=ROPE[r],
        max_M6_deg=float(bends[:, -1].max()),
        max_module_deg=float(bends.max()),
        minimum_tangent=float(min(f["tangent"] for f in fr)),
        max_residual_Nm=float(max(f["residual_Nm"] for f in fr)),
        min_self_mm=float(min(f["self_gap_mm"] for f in fr)),
        support_x_span_mm=np.ptp(rear[:, 0]),
        support_y_span_mm=np.ptp(rear[:, 1]),
        support_z_span_mm=np.ptp(rear[:, 2]),
        support_chord_total_mm=float(np.linalg.norm(np.diff(rear, axis=0), axis=1).sum()),
        support_max_y_mm=rear[:, 1].max(),
        entry_time_s=inbound[-1]["end_s"],
        edges=len(stages) - 2 * len(events),
    )
    print(
        job["run"],
        mode,
        len(events),
        "stops",
        round(clock, 1),
        "s",
        "max N",
        round(ten.max(), 2),
        "M6",
        round(bends[:, -1].max(), 2),
    )
    return dict(
        stages=stages,
        events=events,
        result=dict(**row, ids=ids, access="oval"),
        duration_s=dur,
        section_mm=[24, 32],
        entry="oval",
        capture_s=events[0]["capture_s"],
    )


def compile_plan():
    import shutil

    w, ports, ts = scene()
    g = ports["oval"]
    G = Geometry(w)
    jobs = read(OUT / "sweeps.json")
    runs = {}
    samples = {}
    selected = {}
    final = globals().get("STATE_PATH", OUT / "states")
    final.mkdir(exist_ok=True)
    for job in jobs:
        n = job["entry"]["source"]
        src = final / (n + ".npz")
        if n not in samples:
            if not src.exists():
                q = J / "profiles" / src.name
                if not q.exists():
                    q = J / "holds" / src.name
                shutil.copyfile(q, src)
            from cast import standard

            d = standard(dict(np.load(src)))
            selected[n] = digest(src)
            cache = J / "audited" / (n + ".json")
            if "--use-cache" in sys.argv and cache.exists() and read(cache)["hash"] == selected[n]:
                x = read(cache)["values"]
            else:
                print("Checking", n, len(d["z"]))
                x = fresh(d)
                cache.parent.mkdir(exist_ok=True)
                save(cache, dict(hash=selected[n], values=x))
            samples[n] = d, x
        v = audit_one(w, g, ts, G, job, *samples[n])
        runs[job["run"]] = v
    events = [e for r in runs.values() for e in r["events"]]
    assert len(events) == len(set(e["id"] for e in events)) == len(ts) == 168
    assert all(e["capture_s"] - e["heat_start_s"] >= 10.0 - 1.0e-8 for e in events)
    summary = [
        {k: v for k, v in q["result"].items() if k not in ["ids", "access"]} for q in runs.values()
    ]
    for e in summary:
        e["sequence"] = " ".join(runs[e["run"]]["result"]["ids"])
    knot_rows = []
    elapsed = 0
    for k, v in runs.items():
        for e in v["events"]:
            e["elapsed_capture_s"] = elapsed + e["capture_s"]
        for i, stage in enumerate(v["stages"]):
            for end in ["a", "b"]:
                if i > 0 and end == "a":
                    continue
                p = stage[end]
                node = p["nodes_mm"][-1]
                axis = np.asarray(p["head_frame"])[:, 0]
                knot_rows.append(
                    dict(
                        run=k,
                        run_s=stage["start_s"] if end == "a" else stage["end_s"],
                        phase=stage["phase"],
                        equilibrium=p["state_ix"],
                        head_x_mm=node[0],
                        head_y_mm=node[1],
                        head_z_mm=node[2],
                        axis_x=axis[0],
                        axis_y=axis[1],
                        axis_z=axis[2],
                        **{
                            f"{a}_{u}_mm": x
                            for a in ["root", "support"]
                            for u, x in zip("xyz", p[a + "_mm"])
                        },
                        **loads(p),
                        **dict(zip([x + "_mm" for x in ROPE], p["commands_mm"])),
                        **dict(
                            zip(
                                [n + "_deg" for n in ["U1", "U2", "U3", "U4", "M5", "M6"]], p["bend_deg"]
                            )
                        ),
                        tangent=p["tangent"],
                        residual_Nm=p["residual_Nm"],
                        body_bound_mm=stage["gaps_mm"][0],
                        probe_bound_mm=stage["gaps_mm"][1],
                        shaft_bound_mm=stage["gaps_mm"][2],
                    )
                )
        elapsed += v["duration_s"]
    table("passes.csv", summary)
    table("captures.csv", events)
    table("commands.csv", knot_rows)
    checks = (
        [read(x) for x in sorted((J / "verified").glob("*.json"))]
        if (J / "verified").is_dir()
        else read(OUT / "fixed_base.json")
    )
    save(OUT / "fixed_base.json", checks)
    save(OUT / "mission.json.gz", runs)
    boundary = sum(len(v[1]) for v in samples.values())
    m = dict(
        source_hashes=selected,
        unique_acquisitions=len(events),
        by_area={k: sum(e["id"].startswith(k) for e in events) for k in ("A1", "A2", "A3")},
        captures_by_entry_type={
            k: sum(s["stops"] for s in summary if s["entry"] == k) for k in ("steer", "fixture", "axial")
        },
        independent_fixed_base=[e["id"] for e in checks],
        fixed_base_knots=sum(e["recorded_knots"] for e in checks),
        entries=len(runs),
        entries_multiple=sum(r["stops"] > 1 for r in summary),
        peak_stops=max(r["stops"] for r in summary),
        unique_profile_knots=boundary,
        recorded_frames=len(knot_rows),
        swept_edges=sum(r["edges"] for r in summary),
        duration_s=elapsed,
        heat_s=10.0 * len(events),
        settle_s=1.5 * len(events),
        step_hash=digest(OUT / "sweeps.json"),
        standoff_min_mm=min(r["standoff_min_mm"] for r in events),
        standoff_max_mm=max(r["standoff_max_mm"] for r in events),
        nonlocal_ray_gap_mm=min(r["line_to_nonadjacent_arm_min_mm"] for r in events),
        max_target_hit_error_mm=max(r["max_hit_error_mm"] for r in events),
        minimums={
            k: min(r[k] for r in summary)
            for k in [
                "sweep_min_mm",
                "minimum_tangent",
                "tension_min_N",
                "min_self_mm",
                "tilt_from_vertical_deg",
            ]
        },
        maximums={
            k: max(r[k] for r in summary)
            for k in [
                "max_residual_Nm",
                "tension_max_N",
                "max_M6_deg",
                "max_module_deg",
                "support_x_span_mm",
                "support_y_span_mm",
                "support_z_span_mm",
                "tilt_from_vertical_deg",
            ]
        },
        runs_above_30N=sum(r["tension_max_N"] > 30 for r in summary),
        runs_above_27deg=sum(r["max_M6_deg"] > 27 for r in summary),
    )
    save(OUT / "metrics.json", m)
    print("Complete audit", len(events), len(jobs), elapsed)


if __name__ == "__main__":
    compile_plan()
