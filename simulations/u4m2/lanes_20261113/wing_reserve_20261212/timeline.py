"""Make one continuous simulation clock. Keep below-bay travel separate from each inspection."""

import csv, gzip, json, sys
from pathlib import Path
from itertools import pairwise, chain
import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parent
ROPE = [f"{b}_{d}" for b in "ABC" for d in ["up", "right", "down", "left"]]


def read(p):
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def table(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def put(p, rows):
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def save(p, d):
    b = json.dumps(d, separators=(",", ":"), allow_nan=False).encode()
    if p.suffix == ".gz":
        b = gzip.compress(b, mtime=0)
    p.write_bytes(b)


def same(a, b):
    for k in [
        "nodes_mm",
        "support_mm",
        "root_mm",
        "head_frame",
        "commands_mm",
        "tensions_N",
        "bend_deg",
    ]:
        np.testing.assert_allclose(a[k], b[k], rtol=0.0, atol=1.0e-6)


def assert_load(s):
    assert min(s["tensions_N"]) >= 2.5 and max(s["tensions_N"]) <= 26.0
    assert (
        s["bend_deg"][-2] <= 98.0
        and s["bend_deg"][-1] <= 24.0
        and max(s["bend_deg"][:4]) <= 100.0
    )
    assert (
        s["residual_Nm"] <= 2.0e-7 and s["tangent"] > 1.0e-7 and s["self_gap_mm"] >= 0.0
    )


def feature(r, f):
    u = np.array([float(r[q + "_N"]) for q in ROPE])
    assert np.isfinite(u).all() and u.min() >= 2.5 and u.max() <= 26.0
    assert (
        abs(u.min() - float(r["min_N"])) < 1.0e-6
        and abs(u.max() - float(r["max_N"])) < 1.0e-6
    )
    assert float(r["M5_deg"]) <= 98.0 and float(r["M6_deg"]) <= 24.0
    assert (
        int(r["pass_all"])
        and float(r["residual_Nm"]) <= 2.0e-7
        and float(r["self_gap_mm"]) >= 0
        and float(r["tangent"]) > 1.0e-7
    )
    return [f, u.tolist(), [float(r[k]) for k in ["M5_deg", "M6_deg"]]]


def compose(src, out, require_checks=True):
    out.mkdir(parents=True, exist_ok=True)
    groups = read(src / "mission.json.gz")
    metrics = read(src / "metrics.json")
    changes = table(src / "exterior/changeovers.csv")
    ext = read(src / "exterior/transfers.json.gz")
    assert len(changes) == len(ext) == 11 and list(ext) == list(groups)[:-1]
    quarter = table(src / "intermediate.csv") if require_checks else []
    links = table(src / "exterior/intermediate.csv") if require_checks else []
    for row in links:
        edge = ext[f"Run {int(row['transfer']):02d}"][int(row["segment"])]
        edge.setdefault("extra", []).append(feature(row, float(row["fraction"])))
    for row in quarter:
        for j in map(int, row["edge_indices"].split()):
            edge = groups[row["run"]]["stages"][j]
            t = float(row["fraction"])
            forward = edge["a"]["state_ix"] == int(row["state_from"])
            assert {edge["a"]["state_ix"], edge["b"]["state_ix"]} == {
                int(row["state_from"]),
                int(row["state_to"]),
            }
            edge.setdefault("extra", []).append(feature(row, t if forward else 1.0 - t))
    station = []
    commands = []
    passes = []
    all_pts = []
    clock = 0.0
    total_motion = 0
    prev = None
    for n, (k, r) in enumerate(groups.items(), 1):
        s = r["result"]
        assert k == s["run"]
        inset = r["duration_s"]
        s["scan_s"] = inset
        add = ext.get(k, [])
        s["transfer_s"] = add[-1]["end_s"] if add else 0.0
        if add:
            assert abs(s["transfer_s"] - float(changes[n - 1]["s"])) < 1.0e-6
        s["start_s"] = clock
        for e in r["events"]:
            e["elapsed_capture_s"] = e["capture_s"] + clock
            assert (
                e["matched_camera_rays"] == 5
                and e["matched_heating_rays"] == 5
                and e["front_grid_rays"] == 9
            )
            assert e["standoff_min_mm"] >= 3.0 and e["standoff_max_mm"] <= 28.0
            station.append(dict(order=len(station) + 1, **e))
        for edge in add:
            for f in ["start_s", "end_s"]:
                edge[f] += inset
            for f in ["a", "b"]:
                p = edge[f].copy()
                p["state_ix"] += s["states"]
                edge[f] = p
            edge["transfer"] = True
            r["stages"].append(edge)
        r["duration_s"] = inset + s["transfer_s"]
        s["duration_s"] = r["duration_s"]
        last = 0.0
        samples = []
        for j, e in enumerate(r["stages"]):
            assert abs(e["start_s"] - last) < 1.0e-7 and e["end_s"] > e["start_s"]
            last = e["end_s"]
            a, b = e["a"], e["b"]
            if prev is not None:
                same(a, prev)
            prev = b
            gap = e["gaps_mm"]
            assert min(gap) >= 5.0
            total_motion += int(e["phase"] not in ["Heating and imaging", "Settle"])
            for q in [a, b]:
                assert_load(q)
            if "extra" in e:
                e["extra"].sort(key=lambda x: x[0])
                assert [q[0] for q in e["extra"]] == [0.25, 0.5, 0.75]
            if require_checks and ("state_transform" in e or e.get("transfer")):
                assert len(e["extra"]) == 3
            for t, p0 in (
                ((e["start_s"], a), (e["end_s"], b)) if j == 0 else [(e["end_s"], b)]
            ):
                xyz = p0["nodes_mm"][-1]
                axis = np.array(p0["head_frame"])[:, 0]
                commands.append(
                    dict(
                        run=k,
                        elapsed_s=t + clock,
                        run_s=t,
                        phase=e["phase"],
                        state=p0["state_ix"],
                        **{
                            param + "_" + axisname + unit: y
                            for param, arr, unit in [
                                ("head", xyz, "_mm"),
                                ("axis", axis, ""),
                                ("support", p0["support_mm"], "_mm"),
                                ("root", p0["root_mm"], "_mm"),
                            ]
                            for axisname, y in zip("xyz", arr)
                        },
                        **{v + "_N": y for v, y in zip(ROPE, p0["tensions_N"])},
                        **{v + "_mm": y for v, y in zip(ROPE, p0["commands_mm"])},
                        **{
                            v + "_deg": y
                            for v, y in zip(
                                ["U1", "U2", "U3", "U4", "M5", "M6"], p0["bend_deg"]
                            )
                        },
                        tangent=p0["tangent"],
                        residual_Nm=p0["residual_Nm"],
                        self_gap_mm=p0["self_gap_mm"],
                        body_bound_mm=gap[0],
                        probe_bound_mm=gap[1],
                        shaft_bound_mm=gap[2],
                    )
                )
                samples.append((t, p0["tensions_N"], p0["bend_deg"][-2:]))
            for f, T, B in e.get("extra", []):
                samples.append((e["start_s"] + (e["end_s"] - e["start_s"]) * f, T, B))
        assert abs(last - r["duration_s"]) < 1.0e-6
        peak = max(samples, key=lambda row: max(row[1]))
        m5 = max(samples, key=lambda row: row[2][0])
        m6 = max(samples, key=lambda row: row[2][1])
        s.update(
            tension_min_N=min(min(q[1]) for q in samples),
            tension_max_N=max(peak[1]),
            peak_rope=ROPE[int(np.argmax(peak[1]))],
            M5_peak_deg=m5[2][0],
            max_M6_deg=m6[2][1],
            first_peak_s=peak[0],
            peak_m5_s=m5[0],
            peak_m6_s=m6[0],
        )
        span = np.ptp(
            [e["a"]["support_mm"] for e in r["stages"]] + [prev["support_mm"]], axis=0
        )
        for xy, v in zip("xyz", span):
            s["support_" + xy + "_span_mm"] = v
        clock += last
        passes.append(
            dict(
                run=k,
                panel=s["panel"],
                views=s["stops"],
                **{
                    fld: s[fld]
                    for fld in [
                        "start_s",
                        "scan_s",
                        "transfer_s",
                        "duration_s",
                        "tension_min_N",
                        "tension_max_N",
                        "peak_rope",
                        "M5_peak_deg",
                        "max_M6_deg",
                        "first_peak_s",
                        "peak_m5_s",
                        "peak_m6_s",
                        "in_bay_changes",
                    ]
                },
                end_s=clock,
                sequence=" ".join(s["ids"]),
            )
        )
    assert len(set(x["id"] for x in station)) == len(station) == 168
    assert [i["id"] for i in station] == [i["id"] for i in table(src / "captures.csv")]
    assert (
        abs(clock - metrics["duration_s"] - sum(float(i["s"]) for i in changes))
        < 1.0e-5
    )
    metrics.update(
        scan_s=metrics["duration_s"],
        transfer_s=clock - metrics["duration_s"],
        duration_s=clock,
        swept_edges=total_motion,
        recorded_frames=len(commands),
        exterior_edges=sum(map(len, ext.values())),
        interior_quarter_checks=len(quarter),
        exterior_quarter_checks=len(links),
    )
    for k in ["tension_max_N", "max_M6_deg", "M5_peak_deg"]:
        metrics["maximums"][k] = max(r[k] for r in passes)
    metrics["minimums"]["tension_min_N"] = min(r["tension_min_N"] for r in passes)
    for k, group, fn in [
        ("max_residual_Nm", "maximums", max),
        ("minimum_tangent", "minimums", min),
        ("min_self_mm", "minimums", min),
    ]:
        f = {
            "max_residual_Nm": "residual_Nm",
            "minimum_tangent": "tangent",
            "min_self_mm": "self_gap_mm",
        }[k]
        metrics[group][k] = fn(float(i[f]) for i in chain(commands, quarter, links))
    save(out / "mission.json.gz", groups)
    save(out / "metrics.json", metrics)
    for f, r in [
        ("passes", passes),
        ("captures", station),
        ("commands", commands),
        ("changeovers", changes),
        ("in_pass_checks", quarter),
        ("transfer_checks", links),
    ]:
        if r:
            put(out / (f + ".csv"), r)
    print(
        "Full mission",
        len(passes),
        len(station),
        len(commands),
        total_motion,
        round(clock, 4),
        metrics["maximums"],
        metrics["minimums"],
    )


if __name__ == "__main__":
    compose(Path(sys.argv[1]), Path(sys.argv[2]))
