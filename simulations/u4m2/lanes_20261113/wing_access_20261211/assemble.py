"""Join checked evidence without altering any of the dated parent studies."""

import csv
import json
import numpy as np
from common import J, O, R, ev, inject, new_model, prior, scene
from active_motion import Rejected
from aim_windows import optical
from aperture_motion import corners
from collections import Counter
from place_routes import FAILURES
from port_study import NativeClearance, digest, read_gz, save
from publish_replay import timeline
from publish_replay import ROPE_NAMES
from mission_schedule import build
import shutil, platform, importlib.metadata as metadata


def read(path):
    return json.loads(path.read_text())


def table(path, records):
    with path.open("w", newline="") as s:
        out = csv.DictWriter(s, fieldnames=list(records[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(records)


def selected():
    items = []
    checks = []
    sources = {}
    for f in sorted((J / "verified").glob("*.json")):
        report = read(f)
        (item,) = read_gz(J / "receipts" / (f.stem + ".json.gz"))
        route = item["trace"]
        i = route["target_id"]
        assert report["id"] == i and report["trace_sha256"] == digest(route) == item["trace_sha256"]
        assert i not in sources
        assert report["force_min_N"] >= 2.5 and report["force_max_N"] <= 30.0
        assert report["minimum_boundary_scaled_tangent"] > 1e-7 and report["max_M6_deg"] <= 27.0
        assert report["residual_Nm"] <= 2.0e-7 and min(report["minimum_recorded_swept_gaps_mm"]) >= 5.0
        assert report["sections_checked"] == 3 and min(report["lowest_spatial_rim_gaps_mm"]) >= 5.0
        assert all(e["forward_knots"] == e["reverse_knots"] for e in report["checked_edges"])
        items.append(item)
        checks.append(report)
        sources[i] = f.stem
    return items, checks, sources


def holds(w, gates, t, exclude):
    picked = {i: h for i, h in read(O / "selected_static.json").items() if i not in exclude}
    inputs = {}
    for f in sorted((J / "holds").glob("*.npz")):
        d = dict(np.load(f))
        i = str(d["id"])
        label = str(d["port"])
        if i in exclude:
            continue
        g = gates[label]
        b = d["base"]
        x = d["root"]
        support = x - b[:, 0] * 1020.0
        guard = NativeClearance(g, b[:, 0], support)
        m = new_model(guard)
        m.plant.orient(b)
        z = d["z"]
        rest = d["rest"].reshape(3, 4) / 1000.0
        force = m.winch.drive.force(z, rest)
        stiff = m.winch.drive.stability(z, rest, force)
        k, s = inject(m, b, z, d["rest"], stiff)
        ns = x + s.nodes @ b.T
        F = b @ s.frames[-1]
        assert b[:, 0] @ g.normal < 0.0 and support @ g.normal > g.x + 5.0
        coil = ev(w, g, t[i], ns, F)
        gaps = guard.static(w, ns, F)
        inputs[f.stem] = dict(
            id=i,
            port=label,
            z=z.tolist(),
            rest_mm=d["rest"].tolist(),
            root=x.tolist(),
            base=b.tolist(),
            gaps_mm=list(gaps),
            standoff_mm=coil.tolist(),
            forces_N=s.force.tolist(),
            equilibrium_residual_Nm=s.residual,
            scaled_tangent=stiff,
            bend_deg=s.bend.tolist(),
        )
        if i in picked and min(picked[i]["gaps_mm"]) >= min(gaps):
            continue
        picked[i] = dict(
            nodes_mm=ns.tolist(),
            head_frame=F.tolist(),
            support_mm=support.tolist(),
            entry=label,
            tensions_N=s.force.tolist(),
            gaps_mm=list(gaps),
            coil_mm=coil.tolist(),
            turn_deg=np.degrees(np.arccos(np.clip(s.frames[-1, 0, 0], -1, 1))),
            bend_deg=s.bend.tolist(),
            scaled_tangent=stiff,
            equilibrium_residual_Nm=s.residual,
        )
    save(R / "open_states.json.gz", inputs)
    save(R / "selected_static.json", picked)
    return picked


def dataset(w, ports, t, items, checks, paths, active):
    reports = {r["id"]: r for r in checks}
    # Preserve the original target/port records and add the search counts as
    # separate columns. The prior attempted withdrawal is not a motion proof.
    finder = read(O / "finder.json")
    register = []
    status = []
    summaries = {
        x: [read(p) for p in sorted((J / x).glob("*.json"))]
        for x in ("screens", "dense", "free", "refit", "borrow", "logs", "failures")
    }
    summaries["adapter"] = read(J / "rail.json")
    summaries["transition_trials"] = read(J / "shortcuts.json")
    save(R / "search_records.json.gz", summaries)
    table(R / "adapter_screen.csv", summaries["adapter"])
    sweeps = {(s["id"], s["port"]): s for pair in summaries["screens"] for s in pair}
    dense = {(s["id"], s["port"]): s for pair in summaries["dense"] for s in pair}
    assert len(sweeps) == 76 * 3
    tries = summaries["refit"] + summaries["free"]
    for row in finder:
        i = row["id"]
        d = t[i]
        hit = paths.get(i)
        hold = active.get(i)
        assert d["area"] == row["area"]
        row["status"] = "full" if hit else "static" if hold else "local"
        for q in row["ports"]:
            label = q["port"]
            key = (i, label)
            old = q["status"]
            prior_withdrawal = q["longest_tested_withdrawal_mm"]
            prior_rejection = q["frequent_rejection"]
            records = [v for v in tries if (v["id"], v["port"]) == key]
            motions = [v for v in summaries["logs"] if (v["id"], v["port"]) == key]
            counts = sweeps.get(key, {}).get("counts", {})
            focus = dense.get(key, {}).get("counts", {})
            if hit and label == hit["entry_label"]:
                q.update(
                    status="Verified round trip",
                    receipt_sha256=digest(hit),
                    frequent_rejection="",
                    longest_tested_withdrawal_mm=None,
                )
            elif hold and label == hold["entry"]:
                q.update(
                    status="Loaded hold only", frequent_rejection="No independently checked full return"
                )
            elif q["status"] == "Alternative not sampled this run":
                q["status"] = "Unverified alternative"
            register.append(
                dict(
                    id=i,
                    area=d["area"],
                    port=label,
                    status=q["status"],
                    prior_status=old,
                    placed=counts.get("placed", 0),
                    owner_matches=counts.get("all_five_native_owner_passes", 0),
                    dense_placed=focus.get("placed", 0),
                    dense_owner_matches=focus.get("all_five_native_owner_passes", 0),
                    refits=len(records),
                    new_loaded_refits=sum(a["result"] == "loaded" for a in records),
                    backward_searches=len(motions),
                    proposal_count=sum(v["status"] == "proposal" for v in motions),
                    prior_withdrawal_mm=prior_withdrawal,
                    prior_frequent_rejection=prior_rejection,
                    receipt_sha256=q["receipt_sha256"],
                )
            )
        result = (
            "Verified round trip"
            if hit
            else "Loaded hold only"
            if hold
            else "Geometric candidate"
            if any(q["status"] == "Geometric candidate" for q in row["ports"])
            else "Probe only"
        )
        status.append(
            dict(
                id=i,
                area=d["area"],
                native_x_mm=d["center_mm"][0],
                native_y_mm=d["center_mm"][1],
                native_z_mm=d["center_mm"][2],
                evidence=result,
                opening=hit["entry_label"] if hit else hold["entry"] if hold else "",
                new_pass=int(i in reports),
                receipt_sha256=digest(hit) if hit else "",
            )
        )
    assert len(register) == 504 and len(status) == len(t) == 168
    table(R / "target_port_status.csv", register)
    table(R / "fasteners.csv", status)
    save(J / "stage/finder.json", finder)
    return status, summaries


def stress_and_trace(w, ports, item, report, rows, snapshots):
    r = item["trace"]
    i = r["target_id"]
    gate = ports[r["entry_label"]]
    view = timeline(w, gate.probe, r, gate)
    first = view["stages"][0]["a"]
    last = view["stages"][-1]["b"]
    for k in first:
        np.testing.assert_allclose(first[k], last[k], rtol=0, atol=2.0e-7)
    assert abs(view["duration_s"] - report["end_after_s"]) < 1.0e-7
    knots = [k for e in (r["entry"], *r["steering"]) for k in e["knots"]]
    b = np.asarray(r["root_frame"])
    np.array(knots[-1]["root_mm"])
    a = b[:, 0]
    s = np.array(r["support_mm"])
    roots = np.array([k["root_mm"] for k in knots])
    delta = roots - s
    assert np.max(np.linalg.norm(delta - (delta @ a)[:, None] * a, axis=1)) < 1.0e-6
    assert min(delta @ a) >= 0.0 and max(delta @ a) <= 1084.0 + 1.0e-9
    assert min(k["scaled_tangent"] for k in knots) > 1.0e-7
    n = np.array(knots[-1]["nodes_mm"])
    n[-1]
    F = np.array(knots[-1]["head_frame"])
    aim = ev(w, gate, w.records[r["capture_owner"]], n, F)
    np.testing.assert_allclose(aim, view["coil_mm"], rtol=0, atol=5.0e-5)
    entry = view["stages"][0]["a"]
    front = np.array(entry["nodes_mm"])
    exterior = (
        min(
            (front @ gate.normal).min() - 31.5,
            (corners(gate.probe, front[-1], np.array(entry["head_frame"])) @ gate.normal).min(),
        )
        - gate.x
    )
    assert exterior > 0.0
    rows.append(
        dict(
            id=i,
            access=gate.label,
            knots=len(knots),
            independent_states=report["independently_reconstructed_states"],
            capture_s=view["capture_s"],
            return_s=view["duration_s"],
            turn_deg=view["pose_turn_deg"],
            yaw_change_deg=view["yaw_pitch_change_deg"][0],
            pitch_change_deg=view["yaw_pitch_change_deg"][1],
            tip_by_steering_mm=view["tip_from_steering_mm"],
            feed_while_steering_mm=view["feed_assist_mm"],
            maximum_support_extension_mm=max(delta @ a),
            exterior_margin_mm=exterior,
            tension_min_N=view["rope_min_N"],
            tension_max_N=view["rope_max_N"],
            max_M6_deg=view["max_M6_bend_deg"],
            residual_Nm=report["residual_Nm"],
            min_tangent=min(k["scaled_tangent"] for k in knots),
            body_mm=view["gaps_mm"][0],
            head_mm=view["gaps_mm"][1],
            rear_mm=view["gaps_mm"][2],
            minimum_rim_mm=min(report["lowest_spatial_rim_gaps_mm"]),
            standoff_min_mm=aim[0],
            standoff_max_mm=aim[1],
            trace_sha256=item["trace_sha256"],
        )
    )
    for stage in view["stages"]:
        record(snapshots, i, stage["start_s"], stage["phase"], stage["a"], stage["gaps_mm"])
    record(snapshots, i, view["duration_s"], "Returned outside", last, view["stages"][-1]["gaps_mm"])
    return view


def record(snapshots, i, sec, phase, k, gaps):
    h = k["nodes_mm"][-1]
    matrix = k["head_frame"]
    row = dict(
        id=i,
        time_s=sec,
        phase=phase,
        head_x_mm=h[0],
        head_y_mm=h[1],
        head_z_mm=h[2],
        axis_x=matrix[0][0],
        axis_y=matrix[1][0],
        axis_z=matrix[2][0],
        M6_deg=k["bend_deg"][-1],
        body_bound_mm=gaps[0],
        head_bound_mm=gaps[1],
        rear_bound_mm=gaps[2],
    )
    for j, rope in enumerate(ROPE_NAMES):
        key = rope.replace(" ", "_").replace("-", "_")
        row[key + "_N"] = k["tensions_N"][j]
        row[key + "_command_mm"] = k["commands_mm"][j]
    snapshots.append(row)


def sensitivity(w, ports, items):
    out = []
    for item in items:
        p = item["trace"]
        b = np.array(p["root_frame"])
        s = np.array(p["support_mm"])
        knots = [e["knots"][-1] for e in (p["entry"], *p["steering"])]
        i = p["target_id"]
        g = ports[p["entry_label"]]
        for axis, v in zip("XYZ", np.eye(3)):
            for size in (-1.0, -0.5, 0.5, 1.0):
                delta = v * size
                guard = NativeClearance(g, b[:, 0], s + delta)
                reason = "boundary pass"
                worst = 42.0
                try:
                    for j, k in enumerate(reversed(knots)):
                        ns = np.asarray(k["nodes_mm"]) + delta
                        frame = np.asarray(k["head_frame"])
                        if not j:
                            ev(w, g, w.records[p["capture_owner"]], ns, frame)
                        gaps = guard.static(w, ns, frame)
                        worst = min(worst, *gaps)
                        if min(gaps) < 5.0:
                            raise Rejected("static guard")
                except FAILURES as e:
                    reason = str(e)
                out.append(
                    dict(
                        id=i,
                        translation_axis=axis,
                        offset_mm=size,
                        status=reason,
                        minimum_boundary_mm=worst if reason == "boundary pass" else "",
                    )
                )
    table(R / "fixture_sensitivity.csv", out)
    return out


def enroute(w, ports, items, t, old):
    knots = [
        (item["trace"]["target_id"], e, k, q)
        for item in items
        for e, edge in enumerate(item["trace"]["steering"])
        for k, q in enumerate(edge["knots"])
    ]
    heads = np.array([k["nodes_mm"][-1] for *_, k in knots])
    frames = np.array([k["head_frame"] for *_, k in knots])
    probe = ports["oval"].probe
    output = []
    for key, tar in sorted(t.items()):
        flags = Counter()
        good, coil = optical(w, probe, tar["owner"], heads, frames, flags)
        events = [
            dict(source=knots[j][0], edge=knots[j][1], knot=knots[j][2], standoff_mm=c.tolist())
            for j, c in zip(good, coil)
            if knots[j][0] != key
        ]
        output.append(dict(id=key, knots=len(knots), other_sources=events, already_verified=key in old))
    save(R / "enroute.json.gz", output)
    return output


def pairings(w, ports, en, paths):
    from enroute_sorties import make
    from mission_schedule import standalone

    events = {}
    for row in en:
        if row["id"] not in paths:
            continue
        for v in row["other_sources"]:
            if v["knot"] == 0:
                continue
            events.setdefault(v["source"], {}).setdefault(
                row["id"], dict(steering_edge=v["edge"], knot=v["knot"], coil_mm=v["standoff_mm"])
            )
    durations = {i: standalone(r) for i, r in paths.items()}
    extra = {}
    for i, holds in events.items():
        p = paths[i]
        gate = ports[p["entry_label"]]
        summary, view = make(w, gate, p, holds, paths, durations)
        extra[summary["id"]] = (summary, view)
    save(R / "shared_additions.json", [dict(summary=s, view=v) for s, v in extra.values()])
    return extra


def stage(items, checks, extra):
    stage = J / "stage"
    stage.mkdir(exist_ok=True)
    for name in ("connected_replays.json.gz", "alternate_receipts.json.gz"):
        shutil.copyfile(O / name, stage / name)
    save(stage / "route_receipts.json.gz", read_gz(O / "route_receipts.json.gz") + items)
    save(stage / "route_checks.json", read(O / "route_checks.json") + checks)
    shared = {x["id"]: (x, None) for x in read(O / "connected_pairs.json")}
    assert set(shared).isdisjoint(extra)
    shared.update(extra)
    save(
        stage / "connected_replays.json.gz",
        read_gz(O / "connected_replays.json.gz") + read(R / "shared_additions.json"),
    )
    plan = build(stage, shared)
    save(stage / "inspection_schedule.json", plan)
    for name in ("inspection_schedule.json", "operating_margins.csv", "tension_reserve.json"):
        shutil.copyfile(stage / name, R / name)
    return plan


def save_checkpoint():
    items, checks, sources = selected()
    save(R / "receipts.json.gz", items)
    save(R / "checks.json", checks)
    save(R / "provenance.json", sources)
    return items, checks, sources


def main():
    w, ports, t = scene()
    items, checks, sources = save_checkpoint()
    paths = prior()
    for item in items:
        p = item["trace"]
        key = p["target_id"]
        assert key not in paths
        paths[key] = p
    print("total", len(paths), "new", len(items))
    en = enroute(w, ports, items, t, paths)
    extra = pairings(w, ports, en, paths)
    plan = stage(items, checks, extra)
    print("schedule", plan["minimum_entries"], plan["selected_time_s"])
    rest = holds(w, ports, t, paths)
    status, summaries = dataset(w, ports, t, items, checks, paths, rest)
    rows = []
    snapshots = []
    for item, check in zip(items, checks, strict=True):
        stress_and_trace(w, ports, item, check, rows, snapshots)
    print("new traces", len(rows), len(snapshots))
    table(R / "new_routes.csv", rows)
    table(R / "new_timeline.csv", snapshots)
    print("enroute", [(r["id"], len(r["other_sources"])) for r in en if r["other_sources"]])
    tests = sensitivity(w, ports, items)
    print("offset screens", len(tests), sum(1 for r in tests if r["status"] == "boundary pass"))
    save(J / "stage/selected_static.json", rest)
    areas = [
        dict(
            area=i,
            local_holds=sum(r["area"] == i for r in t.values()),
            source_aperture_passes=sum(t[k]["area"] == i for k in paths),
        )
        for i in (1, 2, 3)
    ]
    lower = sorted(i for i, r in t.items() if r["area"] == 1 and r["center_mm"][1] < -310.0)
    assert len(lower) == 38
    assert set(lower) <= set(v["id"] for v in summaries["free"])
    cov = dict(
        marked_fasteners=168,
        local_probe_acquisitions=168,
        previous=90,
        source_panel_round_trips=len(paths),
        installed_round_trips=0,
        new=list(sources),
        static_only=sorted(rest),
        areas=areas,
        entry_counts=dict(Counter(r["entry_label"] for r in paths.values())),
        lower_strip=dict(
            total=len(lower),
            verified=sorted(set(paths) & set(lower)),
            open=sorted(set(lower) - set(paths)),
        ),
        evidence=dict(Counter(r["evidence"] for r in status)),
        registered_surface_coverage=None,
        new_route_checks=len(checks),
        new_trace_knots=sum(v["recorded_knots"] for v in checks),
        new_independent_states=sum(v["independently_reconstructed_states"] for v in checks),
        sensitivity_scope="Rigid fixture translations at each motion boundary, with acquisition rays at the final pose only.",
        perturbations=len(tests),
        perturbations_passing=sum(v["status"] == "boundary pass" for v in tests),
        archived_pending_alternative="A3-023 failed forward gap reproduction. Max deviation 0.0000137240948 mm, allowed 0.000010 mm. Its original accepted trace is retained.",
    )
    print(cov["evidence"], cov["areas"])
    save(J / "stage/coverage.json", cov)
    save(R / "coverage.json", cov)
    for kind in ("refit", "free", "logs"):
        assert not any("nan" in json.dumps(v).lower() for v in summaries[kind])
    packages = [
        "numpy",
        "scipy",
        "numba",
        "vtk",
        "trimesh",
        "python-fcl",
        "shapely",
        "embreex",
        "cadquery",
        "playwright",
        "reportlab",
        "pymupdf",
        "llvmlite",
        "rtree",
        "mapbox-earcut",
        "manifold3d",
        "networkx",
        "cadquery-ocp",
        "matplotlib",
    ]
    versions = {}
    for name in packages:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    save(
        R / "runtime.json",
        dict(
            base="74ccd538ac4410073796e46f19fd75250a73a725",
            python=platform.python_version(),
            packages=versions,
            gravity_m_s2=9.81,
            head_kg=0.5,
            axial_COM_mm=28.0,
            body_diameter_mm=63.0,
            probe_mm=[24.0, 32.0, 66.0],
            gap_mm=5.0,
            mesh_allowance_mm=0.5,
            force_N=[2.5, 30.0],
            M6_limit_deg=27.0,
            roll_and_pitch="Free during fixture selection. Fixed once an approach starts.",
            intermediate_loads="Optimization only. Accepted trajectories use the full gravity vector.",
        ),
    )


if __name__ == "__main__":
    main()
