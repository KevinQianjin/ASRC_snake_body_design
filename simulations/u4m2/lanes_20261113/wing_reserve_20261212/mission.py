"""Replay each port crossing and every station, including inserted shape changes.

The loaded state changes at a fixed fixture transform. Turns use one loaded
state and a translation plus world yaw, which preserves gravity. The checker
reuses the frozen bay, optical and dynamics routines from the earlier study.
"""

from audit import (
    Q,
    qs,
    slot,
    optical_proof,
    loads,
    matrix,
    rate_bound,
    ROPE,
    bridge,
    feed,
    np,
)
import kinematics as kin
from kinematics import poses as locked_shapes
from cast import pos
import audit
from bay import save
from guards import OUT, H


def outside_pose(s, e):
    if "port_q" not in e:
        return feed(s)
    a, b = np.array(e["port_q"])
    assert np.max(abs(a)) == 0.0 and b[3] == 0.0
    delta = b[:3]
    end = pos(s, delta)
    if e.get("slide"):
        axis = s[0][1] - s[0][0]
        axis = axis / np.linalg.norm(axis)
        end[0][0] -= (delta @ axis) * axis
        assert 0.0 < (end[0][1] - end[0][0]) @ axis < 2100.0
    return end


def within(sample):
    assert 2.50 <= min(sample["tensions_N"]) <= max(sample["tensions_N"]) <= 28.0
    assert sample["bend_deg"][-2] <= 100.0 and sample["bend_deg"][-1] <= 25.0
    assert max(sample["bend_deg"][:4]) <= 100.0
    assert (
        sample["self_gap_mm"] >= 0.0
        and sample["tangent"] > 1.0e-7
        and sample["residual_Nm"] <= 2.0e-7
    )


def compile_plan(folder=OUT, states=None):
    audit.audit_one = audit_one
    audit.make_shapes = locked_shapes
    audit.fresh = kin.fresh
    audit.OUT = folder
    audit.STATE_PATH = folder / "states" if states is None else states
    audit.J = H
    save(folder / "fixed_base.json", [])
    audit.compile_plan()


def audit_one(w, g, ts, G, job, d, samp):
    entry = job["entry"]
    name = entry["source"]
    mode = entry["mode"]
    rootq = Q(entry)
    stages = []
    events = []
    clock = 0.0
    for item in samp:
        within(item)
    full = locked_shapes(g, d)
    sh = full[: entry.get("access_count", len(full))]
    assert len(sh) >= 1
    assert mode in ("axial", "steer", "fixture")
    anchor = qs(sh[0], rootq)

    def emit(a, b, label, gaps, rigid=None, duration=None, angular_floor=0.0):
        nonlocal clock
        assert min(gaps) >= 5.0 and np.isfinite(gaps).all()
        if stages:
            for k in [
                "root_mm",
                "nodes_mm",
                "support_mm",
                "head_frame",
                "tensions_N",
                "commands_mm",
            ]:
                np.testing.assert_allclose(
                    stages[-1]["b"][k], a[k], atol=1e-6, rtol=0.0
                )
        sec = (
            max(rate_bound(a, b, rigid), angular_floor)
            if duration is None
            else duration
        )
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

    def turn(s, qa, qb, label, index=0):
        rc, mg = G.proof(s, [qa, qb])
        assert rc == 0, (job["name"], label, qa, qb, rc)
        a, b = qs(s, qa), qs(s, qb)
        emit(slot(a, samp, index), slot(b, samp, index), label, mg[0], matrix([qa, qb]))

    def chord(a, b, i, j, label, qa=None, qb=None):
        rc, mg = bridge(G, a, b)
        assert rc == 0, (job["name"], label, i, j, rc)
        angular = 0.0
        if i != j:
            qa = rootq if qa is None else qa
            qb = rootq if qb is None else qb
            u, v = kin.get(d, i, qa), kin.get(d, j, qb)
            for state, actual in ((u, a), (v, b)):
                np.testing.assert_allclose(
                    kin.rear(state), actual[0][0], atol=1.0e-6, rtol=0.0
                )
            angular = kin.frame_rule(u, v)[1] / 10.0
        emit(slot(a, samp, i), slot(b, samp, j), label, mg, angular_floor=angular)
        if i != j:
            stages[-1]["state_transform"] = [matrix(qa), matrix(qb)]
            stages[-1]["rotation_bound_deg"] = angular * 10.0

    if mode == "fixture":
        q = entry["q"]
        np.testing.assert_allclose(q[0], np.zeros(4), atol=1e-9)
        for i in range(len(q) - 1, 0, -1):
            turn(anchor, q[i], q[i - 1], "Move support into bay")
    else:
        shapes = [qs(s, rootq) for s in sh]
        outside = outside_pose(shapes[-1], entry)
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
    current = 0
    for k, v in enumerate(job["path"]):
        q = np.asarray(v["q"])
        index = v.get("idx", 0)
        assert 0 <= index < len(full)
        if index != current:
            a = qs(full[current], q0)
            b = qs(full[index], q)
            chord(a, b, current, index, "Steer between views", q0, q)
            current = index
        elif k and np.linalg.norm(q - q0) > 1.0e-8:
            turn(full[current], q0, q, "Traverse between views", current)
        q0 = q
        if "id" in v:
            s = qs(full[current], q)
            rc, gap = G.proof(s, np.zeros((2, 4)))
            assert rc == 0
            target = ts[v["id"]]
            opt = optical_proof(w, g, target, s)
            f = slot(s, samp, current)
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
    assert current == 0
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
        M5_peak_deg=float(bends[:, -2].max()),
        in_bay_changes=sum(v["phase"] == "Steer between views" for v in stages),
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
        support_chord_total_mm=float(
            np.linalg.norm(np.diff(rear, axis=0), axis=1).sum()
        ),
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
