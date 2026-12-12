"""Rank exterior changes by an explicit simultaneous-axis repositioning estimate."""

from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from cast import pos, feed, standard, yaw
from connect import qs, Q
from audit_caps import locked_shapes, OUT
from timing import estimate
from tour import cycle
from shots import load_profile
from types import SimpleNamespace
from bay import save, read
import csv


def exterior(job, base):
    e = job["entry"]
    n = e["source"]
    f = base / "states" / (n + ".npz")
    d = standard(dict(np.load(f))) if f.exists() else load_profile(n)
    g = SimpleNamespace(probe=SimpleNamespace(height=24.0, width=32.0, span=np.array([24.0, 32.0])))
    sh = locked_shapes(g, d)
    i = 0 if e["mode"] == "fixture" else -1
    a = qs(sh[i], Q(e))
    ang = e["rot_deg"]
    if e["mode"] == "fixture":
        a = qs(a, e["q"][-1])
        ang += np.rad2deg(e["q"][-1][3])
    elif "port_q" in e:
        a = pos(a, np.array(e["port_q"][-1][:3]))
    else:
        a = feed(a)
    assert max(a[0][1:, 1].max() + 31.5, a[1][:, 1].max()) <= -30.999
    return a[0][0], a[0][1], yaw(ang) @ d["base"], d["rest"][i]


def move(a, b):
    dx = np.linalg.norm(a[0] - b[0])
    dr = np.linalg.norm(a[1] - b[1])
    ang = np.rad2deg(Rotation.from_matrix(a[2] @ b[2].T).magnitude())
    mm = abs(a[3] - b[3]).max()
    return dict(
        rear_mm=dx,
        root_mm=dr,
        frame_deg=ang,
        max_winch_change_mm=mm,
        scenario_s=max(dx / 30.0, dr / 30.0, ang / 10.0, mm / 12.0),
    )


def matrix(plan, base):
    s = [exterior(q, base) for q in plan]
    return np.array([[move(a, b)["scenario_s"] for b in s] for a in s])


def best_order(plan, base=OUT):
    m = matrix(plan, base)
    c = np.pad(m, ((1, 0), (1, 0)))
    order = cycle(c)[1:-1]
    seq = [k - 1 for k in order]
    if plan[seq[0]]["name"] > plan[seq[-1]]["name"]:
        seq.reverse()
    cost = sum(m[k, j] for k, j in zip(seq, seq[1:]))
    return [plan[i] for i in seq], float(cost)


def ledger(plan, base, folder):
    s = [exterior(q, base) for q in plan]
    items = [
        dict(from_pass=q["run"], to_pass=k["run"], **move(a, b))
        for q, k, a, b in zip(plan, plan[1:], s, s[1:])
    ]
    with (folder / "changeovers.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(items[0]))
        w.writeheader()
        w.writerows(items)
    return sum(q["scenario_s"] for q in items)


if __name__ == "__main__":
    from audit_caps import OLD

    samples = []
    for name, source, base in [
        ("Previous balanced", OLD / "balanced", OLD),
        ("Previous active", OLD, OLD),
        ("Initial constrained", OUT / "first", OUT),
        ("Grouped", OUT / "grouped", OUT),
        ("Selected", OUT, OUT),
    ]:
        plan = read(source / "sweeps.json")
        d = matrix(plan, base)
        v = sum(d[k - 1, k] for k in range(1, len(plan)))
        ordered, q = best_order(plan, base)
        if source == OUT:
            assert abs(q - v) < 1.0e-6
            assert abs(ledger(plan, base, source) - q) < 1.0e-6
        t = read(source / "metrics.json")["duration_s"]
        samples.append(
            dict(
                schedule=name,
                nominal_s=t,
                in_order_reposition_s=v,
                ranked_reposition_s=q,
                in_order_scenario_s=v + t,
                ranked_scenario_s=q + t,
                ranked_original_pass_numbers=" ".join(a["run"][-2:] for a in ordered),
            )
        )
        print(name, round(v, 3), round(q, 3), round(q + t, 3))
    with (OUT / "setup_comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(samples[0]))
        w.writeheader()
        w.writerows(samples)
