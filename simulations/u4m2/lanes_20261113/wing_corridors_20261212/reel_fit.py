"""Sequential quadratic fitting of winch commands across a mirrored trajectory.

Allow a gravity-preserving fixture yaw and translation, axial motion at each
knot, and small independent length changes. Couple the last pure feed pair.
Keep the native verifier unmodified. Partial fits cannot establish access.
"""

from restore import J, R, np, scene, save
from reflect_fit import local, InspectionPlant, HEAD_COM_MM, nearest, limiting_faces, vision
from retrieval import rankfeed, corners, FAILURES, FixedWinch
from native_clearance import NativeClearance, centerline_segments, for_rims
from active_motion import Rejected
from common import ev
from scipy.linalg import cho_solve
from scipy.spatial.transform import Rotation
from scipy import sparse
import clarabel, argparse


def qp(A, margin, cost, x, lo, hi, step):
    # C dx + slack >= -margin. Penalize slack in the same scaled units.
    n = len(x)
    k = len(margin)
    U = sparse.eye(n)
    V = sparse.eye(k)
    K = sparse.bmat([[U, None], [-U, None], [-sparse.csc_matrix(A), -V]], format="csc")
    reg = sparse.diags(np.r_[cost**2 + 0.12, np.full(k, 90.0)], format="csc")
    rhs = np.r_[np.minimum(hi - x, step), -np.maximum(lo - x, -step), margin]
    cfg = clarabel.DefaultSettings()
    cfg.verbose = False
    model = clarabel.DefaultSolver(
        reg, np.r_[cost**2 * x, np.zeros(k)], K, rhs, [clarabel.NonnegativeConeT(len(rhs))], cfg
    )
    r = model.solve()
    if str(r.status) not in ("Solved", "AlmostSolved") or not np.all(np.isfinite(r.x)):
        raise ValueError(r.status)
    return np.clip(r.x[:n], np.maximum(lo - x, -step), np.minimum(hi - x, step))


class Fit:
    def __init__(self, w, g, t, src, key, tag):
        self.w, self.g, self.target = w, g, t[key]
        self.goal = np.array(self.target["center_mm"])
        self.src, self.key, self.tag = src, key, tag
        self.d = d = dict(np.load(J / "proposals" / (src + ".npz")))
        self.plant = InspectionPlant(HEAD_COM_MM)
        self.plant.orient(d["base"])
        self.c0 = np.asarray(t[str(d["id"])]["center_mm"])
        self.n = len(d["z"])
        assert np.array_equal(d["z"][1], d["z"][0])
        self.ix = np.r_[0, np.arange(self.n - 1)]
        self.models = []
        self.balanced = tag == "corner"
        for j in range(1, self.n):
            m = FixedWinch(self.plant)
            rest = d["rest"][j].reshape(3, 4) * 0.001
            z = d["z"][j]
            m.tangent(z, rest)
            eps = 1e-7
            grad = m.drive.energy(z, rest)[1]
            G = np.column_stack(
                [(m.drive.energy(z, rest + e.reshape(3, 4))[1] - grad) / eps for e in np.eye(12) * eps]
            )
            # Variables measured in hundredths of one millimetre.
            dz = -cho_solve(m.factor, G) * 1.0e-5
            self.models.append((m, dz, rest, z))
        self.p = 4 + 13 * (self.n - 1)
        self.steps = np.r_[0.9, np.full(3, 1.3), np.tile(np.r_[2.0, np.full(12, 6.0)], self.n - 1)]
        self.lim = np.r_[5.0, np.full(3, 4.0), np.tile(np.r_[7.0, np.full(12, 24.0)], self.n - 1)]
        self.price = np.r_[0.31, np.full(3, 0.3), np.tile(np.r_[0.19, np.full(12, 0.24)], self.n - 1)]

    def assess(self, x):
        w, g, d = self.w, self.g, self.d
        B = Rotation.from_euler("y", x[0], degrees=True).as_matrix() @ d["base"]
        axis = B[:, 0]
        Q = B @ d["base"].T
        np.testing.assert_allclose(B[1], d["base"][1], atol=1e-12, rtol=0.0)
        y = self.goal + x[1:4]
        states = []
        e = 0.0003
        fy = Rotation.from_euler("y", e, degrees=True).as_matrix()
        for k, (model, dz, r, z0) in enumerate(self.models):
            u = x[5 + 13 * k : 17 + 13 * k]
            cmd = r + u.reshape(3, 4) * 1.0e-5
            z, res, _ = model.solve(z0 + dz @ u, cmd)
            if res > 2e-7:
                raise Rejected("fixed winch correction")

            def value(z, r):
                n, angle, F = local(self.plant, z, g)
                return np.r_[n[:50].ravel(), F.ravel(), angle, model.drive.force(z, r).ravel()]

            s = value(z, cmd)
            S = np.column_stack(
                [
                    (value(z + dz[:, j] * e, cmd + np.eye(12)[j].reshape(3, 4) * 1.0e-5 * e) - s) / e
                    for j in range(12)
                ]
            )
            states.append((s, S, z, cmd))
        rows = []
        margins = []
        frames = []
        nodes = []
        limits = []
        for j, k in enumerate(self.ix):
            s, S, z, cmd = states[k]
            cols = np.r_[np.arange(4), 4 + 13 * k + np.arange(13)]
            v = s[:150].reshape(50, 3) @ B.T
            h = (d["root"][j] - self.c0) @ Q.T + v + (axis * x[cols[4]] if j else 0.0)
            ns = h + y
            F = B @ s[150:159].reshape(3, 3)
            dn = np.zeros((50, 3, 17))
            df = np.zeros((3, 3, 17))
            dn[:, :, 0] = (h @ fy.T - h) / e
            dn[:, :, 1:4] = np.eye(3)
            if j:
                dn[:, :, 4] = axis
            dn[:, :, 5:] = B @ S[:150].reshape(50, 3, 12)
            df[:, :, 0] = (fy @ F - F) / e
            df[:, :, 5:] = np.einsum("ij,jkf->ikf", B, S[150:159].reshape(3, 3, 12))

            def add(m, A, weight=1.0):
                m = np.ravel(m)
                M = np.zeros((len(m), self.p))
                M[:, cols] = np.reshape(A, (len(m), 17))
                rows.append(weight * M)
                margins.append(weight * m)

            if j:
                add(26.82 - s[159], np.r_[np.zeros(5), -S[159]], 2.5)
                A = np.column_stack([np.zeros((12, 5)), S[160:]])
                add(s[160:] - 2.557, A, 3.0)
                add(29.875 - s[160:], -A, 3.0)
            n, pt, gaps = limiting_faces(w, g, ns[49], F)
            if len(n):
                jac = np.einsum("nl,kla,nk->na", n, df, pt - ns[49]) - (n @ F.T) @ dn[49]
                add(gaps - (5.62 if self.balanced else 5.55), jac, 3.5 if self.balanced else 1.2)

            def diff(fun):
                val = np.atleast_1d(fun(ns, F, axis))
                D = np.column_stack(
                    [
                        (
                            fun(ns + e * dn[:, :, i], F + e * df[:, :, i], fy @ axis if not i else axis)
                            - val
                        )
                        / e
                        for i in range(17)
                    ]
                )
                return val, D

            if j == 0:
                f = vision(w, g, self.target, F, ns[49])
                val, a = diff(lambda y, fm, ax: f(fm, y[49]))
                val[:20] += 0.68 if self.balanced else 0.53
                val[-18:] += 0.87 if self.balanced else 0.6
                add(val, a, 2.35 if self.balanced else 1.75)
            dv = np.diff(ns, axis=0)
            frac = np.linspace(0, 1, 5)[None, :, None]
            cloud = ns[:-1, None] + frac * dv[:, None]
            deriv = dn[:-1, None] + frac[..., None] * np.diff(dn, axis=0)[:, None]
            vals, nrm = nearest(w, cloud.reshape(-1, 3))
            margin = vals - 32.0 - np.repeat(np.linalg.norm(dv, axis=1) / 8, 5) - 5.55
            mask = margin < 4.5
            if mask.any():
                add(margin[mask], (nrm[mask, None] @ deriv.reshape(-1, 3, 17)[mask])[:, 0])

            def rim(y, fm, ax):
                gaps = [
                    for_rims(g, centerline_segments(y), 31.5),
                    for_rims(g, np.array([[y[0] - 1020 * ax, y[0]]]), 20.0),
                ]
                if j == self.n - 1:
                    travel = (g.x + 115.0 - min(y @ g.normal)) / (-ax @ g.normal)
                    gaps.append(for_rims(g, centerline_segments(y, -travel * ax), 31.5))
                return np.array(gaps)

            border, ab = diff(rim)
            add(border - (5.4 if self.balanced else 5.54), ab, 1.5)
            nodes.append(ns)
            frames.append(F)
            limits.append([s[159], s[160:].min(), s[160:].max()])
        v = np.concatenate(margins)
        out = dict(
            loss=float(np.linalg.norm(np.minimum(0.0, v))),
            worst_weighted_margin=float(min(v)),
            settings=x.tolist(),
        )
        loc = np.array(nodes)
        support = loc[0, 0] - 1020 * axis
        guard = NativeClearance(g, axis, support)
        try:
            ev(w, g, self.target, loc[0], frames[0])
            gaps = np.array([guard.static(w, q, f) for q, f in zip(nodes, frames)])
            out["minima_mm"] = gaps.min(axis=0).tolist()
            out["weakest"] = np.unravel_index(gaps.argmin(), gaps.shape)
            out["weakest"] = list(map(int, out["weakest"]))
            if gaps.min() < 5.23:
                raise Rejected("proposal reserve")
            if any(m > 26.94 or lo < 2.525 or hi > 29.95 for m, lo, hi in limits):
                raise Rejected("force or angle")
            probe = dict(
                points=np.vstack([loc[-1], corners(g.probe, loc[-1, -1], frames[-1])]), frame=frames[-1]
            )
            ok, pair, why = rankfeed(w, guard, probe)
            if not ok:
                raise Rejected(why)
            out["projected_mm"] = pair
            result = dict(
                base=B,
                id=self.key,
                port=g.label,
                support=support,
                root=loc[:, 0],
                depth=(loc[:, 0] - loc[0, 0]) @ axis,
                rest=np.array([states[i][3].ravel() * 1000.0 for i in self.ix]),
                z=np.array([states[i][2] for i in self.ix]),
                tension=np.array([states[i][0][160:] for i in self.ix]),
            )
        except FAILURES as err:
            out["rejection"] = str(err)
            result = None
        return out, np.vstack(rows), v, result

    def run(self):
        x = np.zeros(self.p)
        hist = []
        option = []
        for j in range(12):
            try:
                row, A, g, result = self.assess(x)
            except FAILURES as e:
                print(j, e)
                break
            row["iteration"] = j
            hist.append(row)
            print(
                self.key,
                j,
                round(row["loss"], 4),
                x[:4].round(3),
                row.get("rejection", "pass"),
                row.get("minima_mm", []),
            )
            if result is not None:
                label = f"{self.key}_{self.tag}_{j}"
                row["candidate"] = label
                np.savez_compressed(J / "proposals" / (label + ".npz"), **result)
                option.append(label)
            step = qp(A, g, self.price, x, -self.lim, self.lim, self.steps)
            x += step * (0.95 if j < 5 else 0.6)
            if len(option) >= 3:
                break
        save(
            R / (self.key + "_" + self.tag + ".json"),
            dict(id=self.key, source=self.src, history=hist, candidates=option),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("pairs", nargs="+")
    p.add_argument("--tag", default="reel")
    args = p.parse_args()
    w, gs, t = scene()
    for pair in args.pairs:
        key, src = pair.split("=")
        Fit(w, gs["oval"], t, src, key, args.tag).run()
