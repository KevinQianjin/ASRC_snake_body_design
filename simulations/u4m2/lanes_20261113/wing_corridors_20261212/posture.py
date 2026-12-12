"""Refit the 12 cable loads and the camera attitude with cell-level body constraints.

A near miss can be caused by a small disallowed angle at M6, or a single
probe corner even though most of the body is unconstrained. Keep the CAD,
camera and equilibrium acceptance tests in the parent solver unchanged.
"""

import argparse
from unittest.mock import patch
from restore import J, np, save, scene
from fit_window import fixture, InspectionPlant, HEAD_COM_MM, FAILURES, local
from steer import limiting_faces
from free_pose import vision
from retrieval import constraints, nearest
import free_pose


def focus(w, g, t, F, h):
    optical = vision(w, g, t, F, h)
    n, pts, gaps = limiting_faces(w, g, h, F)
    ref = (((pts - h) @ F) * n).sum(axis=1)

    def objective(Q, x):
        val = optical(Q, x)
        val[:20] += 0.57
        val[-18:] += 0.67
        sep = gaps - 5.72 + (((pts - x) @ Q) * n).sum(axis=1) - ref
        return np.r_[1.45 * val, 2.4 * sep]

    return objective


def load_constraints(w, g, p, dr, m6, dm, cushion):
    # Same five-sample distance bound as for the original tube CAD test.
    a, b = constraints(w, g, p, dr, m6, dm, 5.95)
    u = np.linspace(0.0, 1.0, 5)[None, :, None]
    x = p[:50]
    dx = dr[:50]
    v = np.diff(x, axis=0)
    dd = np.diff(dx, axis=0)
    y = x[:-1, None, :] + u * v[:, None, :]
    jac = dx[:-1, None, :, :] + u[..., None] * dd[:, None, :, :]
    dist, n = nearest(w, y.reshape(-1, 3))
    length = np.linalg.norm(v, axis=1)
    dlen = ((v / length[:, None])[:, None, :] @ dd)[:, 0, :]
    A = (n[:, None, :] @ jac.reshape(-1, 3, dr.shape[-1]))[:, 0] - np.repeat(dlen / 8.0, 5, axis=0)
    gap = dist - 32.0 - np.repeat(length / 8.0, 5)
    active = gap < 17.0
    # Reserve extra bend angle specifically for the first withdrawal steps.
    return np.vstack((0.48 * a[:-1], A[active], -5.4 * dm, a[-1])), np.r_[
        0.48 * b[:-1], 5.82 - gap[active], 5.4 * (m6 - 26.12), b[-1]
    ]


def solve(w, gs, t, plant, d, goal, name):
    g = gs[str(d["port"])]
    b = d["base"]
    plant.orient(b)
    z = d["z"]
    f = d["tension"]
    x = d["root"]
    if z.ndim > 1:
        z, f, x = z[0], f[0], x[0]
    nodes, _, F = local(plant, z, g)
    h = x + b @ nodes[49]
    Q = b @ F
    seed = dict(z=z, root_frame=b, tension=f)
    c = np.array(t[goal]["center_mm"])
    if goal != str(d["id"]):
        h = c - Q @ np.clip((c - h) @ Q, [76.0, -7.0, -10.0], [86.0, 7.0, 10.0])
    try:
        with (
            patch.object(free_pose, "vision", focus),
            patch.object(free_pose, "shaft", fixture),
            patch.object(free_pose, "constraints", load_constraints),
        ):
            free_pose.solve_free(
                w,
                g,
                t[goal],
                plant,
                seed,
                dict(frame=Q, head_mm=h),
                name,
                rate=1.0,
                limit=10,
                align=g.label != "oval",
            )
    except FAILURES as e:
        save(J / "free" / (name + ".json"), dict(id=goal, name=name, port=g.label, result=str(e)))
        print(name, e)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("patterns", nargs="+")
    p.add_argument("--tag", default="focus")
    args = p.parse_args()
    w, gs, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    for pattern in args.patterns:
        if "=" in pattern:
            goal, key = pattern.split("=")
            path = J / "proposals" / (key + ".npz")
        else:
            goal = pattern[:6]
            files = sorted((J / "leads").glob(pattern + ".npz"))
            if not files:
                continue
            path = files[-1]
            goal = path.stem[:6]
        label = goal + "_" + args.tag + "_" + path.stem
        if (J / "free" / (label + ".json")).exists():
            continue
        solve(w, gs, t, plant, dict(np.load(path)), goal, label)
