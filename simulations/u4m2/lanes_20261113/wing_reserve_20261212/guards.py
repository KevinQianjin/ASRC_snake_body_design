"""Linearized geometry and view constraints for the complete closed bay.

The separating axes guide the inverse search. Only the independently compiled
swept library and CAD first-hit checks can accept a final trajectory.
"""

import os, ctypes as ct, subprocess
from pathlib import Path
import numpy as np
from jointfit import frame, aw
from cast import Geometry, dbl, ptr
from bay import scene, read, save
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
PRE = HERE.parent / "wing_limits_20261212" / "results"
OUT = HERE / "results"
H = Path(os.environ["L"])
A = HERE.parent / "wing_oval_20261212"


def build():
    out = H / "margins.so"
    source = HERE / "margins.cpp"
    if not out.exists() or out.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(
            [
                "g++",
                "-O3",
                "-fPIC",
                "-shared",
                "-std=c++17",
                "-I",
                str(A),
                str(source),
                "-o",
                str(out),
            ],
            check=True,
        )
    return ct.CDLL(str(out))


lib = build()
I, D, P = ct.c_int, ct.c_double, ct.c_void_p
lib.box_constraints.argtypes = [P, P, P, D, I, P]
lib.box_constraints.restype = I
lib.spine_constraints.argtypes = [P, P, I, D, P]
lib.spine_constraints.restype = None


def box(G, pose, cutoff=8.0):
    axes = dbl(frame(pose).T)
    centre = dbl(pose[50:].mean(axis=0))
    out = np.empty((1024, 7))
    while True:
        n = lib.box_constraints(
            G.geo, ptr(axes), ptr(centre), cutoff, len(out), ptr(out)
        )
        if n <= len(out):
            return out[:n]
        out = np.empty((n, 7))


def spine(G, points, cutoff=47.0):
    p = dbl(points)
    out = np.empty((len(p) - 1, 5))
    lib.spine_constraints(G.geo, ptr(p), len(p), cutoff, ptr(out))
    return out


def spin_jac(F, df):
    # dF F^T is the cross-product matrix of the world rotation.
    R = np.einsum("ink,jn->ijk", df, F)
    return 0.5 * np.stack([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])


def body(G, p, dp, spare, buf=4.0):
    d = spine(G, p[:50], 37 + spare + buf)
    ix = np.flatnonzero(d[:, 0] < 37 + spare + buf - 1.0e-8)
    u = d[ix, 1, None, None]
    jac = (1 - u) * dp[ix] + u * dp[ix + 1]
    return np.einsum("ji,jik->jk", d[ix, 2:], jac), d[ix, 0] - 37.0 - spare


def probe(G, p, dp, spare, buf=3.0):
    d = box(G, p, 5.5 + spare + buf)
    # Similar local gradients occur on adjacent CAD facets. Keep the most
    # restrictive representative in each group for a small optimization.
    if len(d) > 16:
        q = d[d[:, 0].argsort()]
        key = np.round(q[:, 1:] * [12, 12, 12, 0.09, 0.09, 0.09]).astype(np.int32)
        keep = np.unique(key, axis=0, return_index=True)[1]
        d = q[np.sort(keep)[:45]]
    jac = np.vstack([dp[50:].mean(axis=0), spin_jac(frame(p), frame(dp))])
    return d[:, 1:] @ jac, d[:, 0] - 5.50001 - spare


def optics(w, g, t, p, dp, spare, buf=4.0):
    """Use actual first-intercept normals and the original ray windows."""
    i = t["owner"]
    sl = slice(5 * i, 5 * i + 5)
    xyz = w.centers[sl]
    normals = w.normals[sl]
    F = frame(p)
    df = frame(dp)
    axis = F[:, 0]
    da = df[:, 0]
    tip = p[49]
    dt = dp[49]
    front = aw.GRID * np.r_[0.0, g.probe.span] + aw.FRONT
    pos = front @ F.T + tip
    dpos = np.einsum("ij,kjl->ikl", front, df) + dt[None]
    z, tri = w.first_hit(pos, pos + 70.0 * axis)
    cand = w.tri[np.maximum(tri, 0)]
    n = np.cross(cand[:, 1] - cand[:, 0], cand[:, 2] - cand[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1.0e-12)
    I = (tri < 0) | (z > 60) | (abs(n @ axis) < 0.28)
    n[I] = normals[0]
    z[I] = ((xyz[0] - pos[I]) @ normals[0]) / (normals[0] @ axis)
    dz = -np.einsum("ni,nik->nk", n, dpos + z[:, None, None] * da) / (n @ axis)[:, None]
    r = xyz - tip
    local = r @ F
    dl = np.einsum("ij,jkl->ikl", r, df) - (F.T @ dt)[None]
    dep = local[:, 0] - aw.LENS_PLANE_MM
    off = local[:, 1:]
    cap = g.probe.effective
    v = r - aw.LENS_PLANE_MM * axis
    dv = -dt - aw.LENS_PLANE_MM * da
    unit = v / np.linalg.norm(v, axis=1, keepdims=True)
    incidence = -np.sum(v * normals, axis=1) - aw.COSINE * np.linalg.norm(v, axis=1)
    dinc = -(normals + aw.COSINE * unit) @ dv
    jac = np.vstack(
        [
            dz,
            -dz,
            dl[:, 0],
            -dl[:, 0],
            dl[:, 1:].reshape(-1, dl.shape[-1]),
            -dl[:, 1:].reshape(-1, dl.shape[-1]),
            dinc,
        ]
    )
    gap = np.r_[
        z - 3 - spare,
        28 - z - spare,
        dep - 60 - spare,
        82 - dep - spare,
        (cap + off - spare).ravel(),
        (cap - off - spare).ravel(),
        incidence - 0.25 * spare,
    ]
    # At depth >=60, these effective half-spans also clear the FOV and aperture.
    assert np.all(cap < 60 * aw.TANGENTS[::-1]) and np.all(
        cap < 60 / aw.AXIAL_MM * g.probe.aperture
    )
    keep = gap < buf
    return jac[keep], gap[keep]


def distances(G, pose):
    return np.array(
        [
            spine(G, pose[:50])[:, 0].min() - 37,
            box(G, pose, 16.0)[:, 0].min(initial=16.0) - 5.5,
        ]
    )


class Scene:
    def __init__(self):
        self.w, ps, self.t = scene()
        self.g = ps["oval"]
        self.G = Geometry(self.w)
        self.jobs = read(PRE / "sweeps.json")

    def plan(self, i):
        if i > 100:
            job = read(PRE / ("first" if i > 200 else "grouped") / "sweeps.json")[
                i % 100 - 1
            ]
        else:
            job = self.jobs[i - 1]
        from cast import standard

        d = standard(dict(np.load(PRE / "states" / (job["entry"]["source"] + ".npz"))))
        targets = {e["id"]: np.asarray(e["q"]) for e in job["path"] if "id" in e}
        return job, d, targets


def full_clip(G, s, pad=5.500001):
    # Compare against direct clipping using a box enclosing all offset planes.
    # The existing sweep uses a tighter world AABB for its spherical buffer.
    import itertools
    from cast import lib

    dirs = np.asarray(
        [a for a in itertools.product([-1, 0, 1], repeat=3) if any(a)], float
    )
    axes = dirs / np.linalg.norm(dirs, axis=1)[:, None] @ s[2]
    planes = dbl(np.column_stack((axes, -(s[1] @ axes.T).max(axis=0))))
    area = dbl([s[1].min(axis=0) - 1.14 * pad, s[1].max(axis=0) + 1.14 * pad])
    return lib.hits(G.geo, ptr(planes), len(planes), ptr(area), pad) != 0


if __name__ == "__main__":
    from refit_loads import shapes, qs, bridge
    from cast import optical_test, pos

    env = Scene()
    G, g, t, w = env.G, env.g, env.t, env.w
    passed = failed = conservative = 0
    rng = np.random.default_rng(3400)
    for i in range(1, 16):
        if i == 15:
            f = H / "proposals" / "A1-020_tilt_a.json"
            if not f.exists():
                continue
            d = dict(np.load(f.with_suffix(".npz")))
            js = read(f)
            targets = dict(zip(js["keys"], js["q"]))
        else:
            j, d, targets = env.plan(i)
        orig = shapes(g, d)[0]
        gaps = []
        for key, q in targets.items():
            s = qs(orig, q)
            p = np.vstack([s[0][1:], s[1]])
            m = distances(G, p)
            gaps.append(m)
            grad, eps = optics(w, g, t[key], p, np.zeros((58, 3, 1)), 0.0, 10.0)
            if i < 15:
                assert eps.min(initial=1.0) > -1.0e-6, (i, key, eps)
            for a in [s] + [pos(s, rng.normal(0, 3, 3)) for k in range(2)]:
                margin = distances(G, np.vstack([a[0][1:], a[1]]))
                code = bridge(G, a, a)[0]
                clip = full_clip(G, a)
                if clip and code != -2:
                    print("Additional guard rejection", key, code, margin)
                    conservative += 1
                if (
                    (abs(margin[1]) > 1.0e-4 and clip != (margin[1] < 0))
                    or (code == -2 and not clip)
                    or (code > 0 and margin[0] > 1.0e-4)
                    or (code == 0 and margin[0] < -1.0e-4)
                ):
                    print("disagree", key, code, margin)
                    failed += 1
                else:
                    passed += 1
        print(
            "Run",
            i,
            "targets",
            len(gaps),
            "body / probe spare mm",
            np.min(gaps, axis=0).round(5),
        )
    print(
        "Static comparisons",
        passed + failed,
        "disagreements with full clip or unsafe omissions",
        failed,
        "additional probe rejections",
        conservative,
    )
    assert not failed
