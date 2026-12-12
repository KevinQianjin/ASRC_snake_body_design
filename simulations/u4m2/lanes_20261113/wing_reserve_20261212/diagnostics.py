"""Investigate the constraints that prevent a group of targets sharing a hold."""

from train_stations import *
from guards import aw, distances
import sys


def inspect(env, j, d, views):
    w, g, t = env.w, env.g, env.t
    b = d["base"]
    n = d["nodes"][0]
    F = b @ d["frames"][0, -1]
    x = d["root"][0]
    u = x + b @ n[-1]
    print(
        j,
        "base",
        np.round(b[:, 0], 4),
        "head",
        np.round(u, 3),
        "F",
        F.round(4).T.tolist(),
        "forces",
        d["tension"][0].round(3),
    )
    sh = shapes(g, d)[0]
    for k, q in views.items():
        R = off(q)
        v = qs(sh, q)
        tip = v[0][-1]
        f = v[2].T
        axis = f[:, 0]
        i = t[k]["owner"]
        sl = slice(i * 5, i * 5 + 5)
        lens = tip + 12 * axis
        xyz = w.centers[sl]
        rel = xyz - lens
        local = rel @ f
        dep = local[:, 0]
        incidence = np.einsum(
            "ij,ij->i", w.normals[sl], -rel / np.linalg.norm(rel, axis=1)[:, None]
        )
        grid = aw.GRID * np.r_[0.0, g.probe.span] + aw.FRONT
        base = grid @ f.T + tip
        st, _ = w.first_hit(base, base + 70 * axis)
        out = {
            "focus": min(dep) - 60,
            "standoff": 82 - max(dep),
            "inc": (min(incidence) - aw.COSINE) * 60,
            "lensY": g.probe.effective[0] - max(abs(local[:, 1])),
            "lensZ": g.probe.effective[1] - max(abs(local[:, 2])),
            "high": 28 - max(st),
            "low": min(st) - 3,
        }
        print(
            k,
            "spare",
            distances(env.G, np.vstack([v[0][1:], v[1]])).round(3),
            "min",
            min(out, key=out.get),
            "grid",
            st.round(3)
            if k == list(views)[0]
            else [round(min(st), 3), round(max(st), 3)],
            "bottlenecks",
            [(a, round(float(x), 3)) for a, x in out.items() if x < 0.9],
        )


if __name__ == "__main__":
    env = Scene()
    for name in sys.argv[1:]:
        j = int(name[1:3]) if not name.isdigit() else int(name)
        d, poses = start_from(env, j, name if name[0] == "p" else None)
        inspect(env, j, d, poses)
