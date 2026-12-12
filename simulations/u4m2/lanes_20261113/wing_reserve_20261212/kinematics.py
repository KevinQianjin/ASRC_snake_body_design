"""Load records, shaft-constrained base frame and winch interpolation for moving supports."""

import numpy as np
from scipy.spatial.transform import Rotation
from refit_loads import FixedWinch, make_record
from aperture_motion import corners
from cast import dbl
from connect import qs
from limits import limit
from common import new_model, inject
from audit_caps import locked_shapes
from types import SimpleNamespace
import audit

fake = SimpleNamespace(
    probe=SimpleNamespace(height=24.0, width=32.0, span=np.array([24.0, 32.0]))
)
KEYS = ("z", "rest", "tension", "nodes", "frames", "root", "bend", "residual")


def get(d, i, q=None):
    b = base_at(d, i)
    r = {k: d[k][i] for k in KEYS if k in d}
    if len(r["frames"]) == 49:
        r["frames"] = r["frames"][::8]
    v = shaft_at(d, i)
    if q is not None:
        t = np.asarray(q)
        Y = Rotation.from_rotvec([0.0, t[3], 0.0]).as_matrix()
        b = Y @ b
        r["root"] = Y @ r["root"] + t[:3]
    return dict(r, base=b, length=float(v))


def base_at(d, i):
    return d["bases"][i] if "bases" in d else d["base"]


def shaft_at(d, i):
    return (
        d["shaft_mm"][i]
        if "shaft_mm" in d
        else 1020.0 + (d["root"][i] - d["root"][0]) @ d["base"][:, 0]
    )


def rear(r):
    return r["root"] - r["length"] * r["base"][:, 0]


def batch(records, name):
    return dict(
        id=np.array(name),
        base=records[0]["base"],
        bases=np.array([r["base"] for r in records]),
        shaft_mm=np.array([r["length"] for r in records]),
        **{k: np.array([r[k] for r in records]) for k in KEYS},
    )


def shape(r, g=fake):
    b = r["base"]
    x = r["root"]
    n = x + r["nodes"] @ b.T
    f = b @ r["frames"][-1]
    assert 0.0 < r["length"] < 2100.0
    return [dbl(np.vstack([rear(r), n])), dbl(corners(g.probe, n[-1], f)), dbl(f.T)]


def poses(g, d):
    if "bases" not in d:
        return locked_shapes(g, d)
    return [shape(get(d, i), g) for i in range(len(d["z"]))]


def so3(a, b):
    return Rotation.from_matrix(b @ a.T).as_rotvec()


def spin(from_dir, to_dir):
    v = np.cross(from_dir, to_dir)
    m = np.linalg.norm(v)
    dot = from_dir @ to_dir
    if m < 1.0e-13:
        assert dot > 0.0
        return np.eye(3)
    return Rotation.from_rotvec(v * (np.arctan2(m, dot) / m)).as_matrix()


def frame_rule(a, b):
    # u and v are the physical vectors from rear support to arm root.
    # Move both endpoints on chords. Use the minimum swing to the shaft
    # direction, then a uniform twist around that direction.
    p = a["base"]
    q = b["base"]
    u = p[:, 0] * a["length"]
    v = q[:, 0] * b["length"]
    dv = v - u
    k = np.clip(-(u @ dv) / (dv @ dv + 1.0e-26), 0.0, 1.0)
    minlen = np.linalg.norm(u + dv * k)
    assert minlen > 1.0e-5 and max(np.linalg.norm(u), np.linalg.norm(v)) < 2100.0
    swing = spin(p[:, 0], q[:, 0])
    side = (swing @ p)[:, 1]
    angle = np.arctan2(q[:, 0] @ np.cross(side, q[:, 1]), side @ q[:, 1])
    rate = np.hypot(np.linalg.norm(np.cross(u, v)) / minlen**2, angle)

    def at(t):
        delta = u + dv * t
        length = np.linalg.norm(delta)
        axis = delta / length
        return spin(p[:, 0], axis) @ p @ Rotation.from_rotvec(
            [angle * t, 0.0, 0.0]
        ).as_matrix(), length

    assert np.linalg.norm(at(1.0)[0] - q) < 1.0e-6
    return at, np.rad2deg(rate), minlen


def link_time(a, b):
    return max(
        np.linalg.norm(a["root"] - b["root"]) / 30.0,
        np.linalg.norm(rear(a) - rear(b)) / 30.0,
        abs(a["rest"] - b["rest"]).max() / 12.0,
        frame_rule(a, b)[1] / 10.0,
        0.001,
    )


def solve_length(plant, z, x, b, cmd, length, strong=True):
    plant.orient(b)
    fw = FixedWinch(plant)
    inv = cmd.reshape(3, 4) / 1000.0
    z, _, _ = fw.solve(z, inv)
    ten = fw.drive.force(z, inv)
    nodes, F, bend, details = make_record(plant, z)
    res = plant.residual(plant.evaluate(z, ten)[1])
    r = dict(
        z=z,
        root=x,
        base=b,
        length=length,
        rest=cmd,
        tension=ten.ravel(),
        nodes=nodes,
        frames=F[:: plant.sub],
        bend=bend,
        residual=res,
    )
    if strong:
        stiffness = fw.drive.stability(z, inv, ten)
        with limit(np.inf, True):
            _, ss = inject(new_model(), b, z, cmd.reshape(3, 4), stiffness)
        np.testing.assert_allclose(ss.rest.ravel(), cmd, atol=1.0e-7, rtol=0.0)
        np.testing.assert_allclose(
            ss.force.ravel(), r["tension"], atol=2.0e-6, rtol=0.0
        )
        r["K"] = float(stiffness)
        r["self_gap"] = float(ss.self_gap)
    return r


def equilibrium(plant, a, b, t=0.5, strong=True):
    R, length = frame_rule(a, b)[0](t)
    mix = lambda k: (1 - t) * a[k] + t * b[k]
    r = solve_length(plant, mix("z"), mix("root"), R, mix("rest"), length, strong)
    assert np.linalg.norm(rear(r) - (1 - t) * rear(a) - t * rear(b)) <= 1.0e-6
    return r


initial_fresh = audit.fresh


def fresh(d):
    if "bases" not in d:
        return initial_fresh(d)
    rows = [None] * len(d["z"])
    for b in np.unique(d["bases"], axis=0):
        ix = np.flatnonzero((d["bases"] == b).all(axis=(1, 2)))
        sub = dict(base=b, id=d["id"], **{k: d[k][ix] for k in KEYS})
        for i, r in zip(ix, initial_fresh(sub)):
            rows[i] = r
    assert all(rows)
    return rows


def check(r):
    return (
        2.5 <= min(r["tension"]) <= max(r["tension"]) <= 28.0
        and r["bend"][-1] <= 25.0
        and r["bend"][-2] <= 100.0
        and r["residual"] <= 2.0e-7
        and r.get("K", 1.0) > 1.0e-7
        and r.get("self_gap", 1.0) >= 0.0
    )
