"""Solve small fixture changes and per-command axial corrections jointly.

Retain the gravity row and all winch equilibria of the mirrored reference.
No fit earns route credit. The original verifier still checks all intervals.
"""

from restore import J, R, np, scene, save
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation
from retrieval import nearest, local, InspectionPlant, HEAD_COM_MM, rankfeed, corners, FAILURES
from native_clearance import centerline_segments, for_rims, NativeClearance
from free_pose import vision
from steer import limiting_faces
from common import ev
from active_motion import Rejected
import sys


def solve(w, g, t, d):
    goal = t["A1-056"]
    b = d["base"]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    init = np.array(t[str(d["id"])]["center_mm"])
    ctr = np.array(goal["center_mm"])
    raw = [local(plant, z, g) for z in d["z"]]
    F = b @ np.array([v[2] for v in raw])
    points = np.array([v[0][:50] for v in raw]) @ b.T + d["root"][:, None] - init
    total = len(points)
    size = total + 3
    scales = np.r_[0.09, 0.12, 0.12, 0.12, np.full(total - 1, 0.055)]
    eps = 0.0001

    def move(x):
        Q = Rotation.from_euler("y", x[0], degrees=True).as_matrix()
        B = Q @ b
        vs = ctr + x[1:4] + np.r_[0.0, x[4:]][:, None] * B[:, 0]
        return points @ Q.T + vs[:, None, :], Q @ F, B

    def loss_at(x):
        ns, frames, B = move(x)
        unit = np.eye(size) * eps
        jumps = [move(x + e) for e in unit]
        dn = (np.stack([v[0] for v in jumps], axis=-1) - ns[..., None]) / eps

        def derivative(func):
            y = func(ns, frames, B)
            return y, np.stack([(func(*v) - y) / eps for v in jumps], axis=-1)

        aim = vision(w, g, goal, frames[0], ns[0, -1])

        def optics(y, f, b):
            val = aim(f[0], y[0, -1])
            val[:20] += 0.67
            val[-18:] += 0.79
            return val

        aa, ab = derivative(optics)
        # Lower bounds from all four subdivisions of each physical segment.
        fraction = np.arange(5) / 4.0
        test = ns[:, :-1, None] + fraction[None, None, :, None] * np.diff(ns, axis=1)[:, :, None]
        dist, dir = nearest(w, test.reshape(-1, 3))
        pad = 32.0 + np.linalg.norm(np.diff(ns, axis=1), axis=-1) / 8
        margin = dist - np.repeat(pad.ravel(), 5)
        k = margin < 10.0
        dv = dn[:, :-1, None] + fraction[None, None, :, None, None] * np.diff(dn, axis=1)[:, :, None]
        A = (dir[k, None] @ dv.reshape(-1, 3, size)[k])[:, 0]

        def portal(y, f, b):
            u = b[:, 0]
            rear = y[0, 0] - 1020 * u
            travel = (g.x + 115.0 - (y[-1] @ g.normal).min()) / (-u @ g.normal)
            v = [for_rims(g, centerline_segments(row), 31.5) for row in y]
            v += [for_rims(g, np.array([[rear, row[0]]]), 20.0) for row in y]
            v.append(for_rims(g, centerline_segments(y[-1], -travel * u), 31.5))
            return np.array(v)

        pa, pb = derivative(portal)
        y_list = [aa * 2.5, (margin[k] - 5.42), 2.0 * (pa - 5.44)]
        a_list = [ab * 2.5, A, 2.0 * pb]
        for j in range(total):
            h = ns[j, -1]
            n, pt, gaps = limiting_faces(w, g, h, frames[j])
            if not len(gaps):
                continue

            def face(y, f, b):
                return (((pt - y[j, -1]) @ f[j]) * n).sum(axis=1)

            _, jac = derivative(face)
            y_list.append(1.8 * (gaps - (5.51 if j == 0 else 5.64)))
            a_list.append(1.8 * jac)
        return np.concatenate(y_list), np.vstack(a_list)

    limits = np.r_[6.0, 4.0, 4.0, 4.0, np.full(total - 1, 6.0)]
    x = np.zeros(size)
    history = []
    for it in range(14):
        ns, frames, B = move(x)
        np.testing.assert_allclose(B[1], b[1], atol=1e-12, rtol=0.0)
        v, A = loss_at(x)
        row = dict(iteration=it, setting=x.tolist(), worst_fit_mm=float(v.min()))
        history.append(row)
        u = B[:, 0]
        rear = ns[0, 0] - 1020 * u
        guard = NativeClearance(g, u, rear)
        try:
            ev(w, g, goal, ns[0], frames[0])
            gaps = np.array([guard.static(w, q, f) for q, f in zip(ns, frames)])
            p = dict(
                points=np.vstack((ns[-1], corners(g.probe, ns[-1, -1], frames[-1]))), frame=frames[-1]
            )
            ok, pair, reason = rankfeed(w, guard, p)
            row.update(static_mm=gaps.tolist(), projection_mm=pair)
            if not ok:
                raise Rejected(reason)
            if gaps.min() < 5.22:
                raise Rejected("reserve")
            label = "A1-056_refit_" + str(it)
            data = dict(
                d,
                root=ns[:, 0],
                base=B,
                support=rear,
                id=goal["id"],
                depth=d["depth"] + np.r_[0.0, x[4:]],
            )
            np.savez_compressed(J / "proposals" / (label + ".npz"), **data)
            row.update(candidate=label)
            print("FOUND", label, gaps.min())
        except FAILURES as ex:
            row["rejection"] = str(ex)
        print(it, round(v.min(), 3), x[:4].round(3), row.get("rejection", "pass"))

        def cost(y):
            q = np.minimum(0.0, v + A @ y)
            return 0.5 * (q @ q + np.sum(((x + y) * scales) ** 2)), A.T @ q + scales**2 * (x + y)

        result = minimize(
            cost,
            np.zeros(size),
            method="L-BFGS-B",
            jac=True,
            bounds=list(zip(np.maximum(-2.0, -limits - x), np.minimum(2.0, limits - x))),
            options=dict(maxiter=230, ftol=1e-12),
        )
        x += result.x * (0.9 if it <= 4 else 0.5)
    save(R / "mirror_fit.json", dict(id=goal["id"], source=str(d["id"]), history=history))


if __name__ == "__main__":
    w, gs, t = scene()
    solve(w, gs["oval"], t, dict(np.load(J / "proposals" / (sys.argv[1] + ".npz"))))
