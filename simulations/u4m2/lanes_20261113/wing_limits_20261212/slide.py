"""Translate and yaw each loaded template, then validate candidate rows on their native triangles."""

from shots import *
from cast import standard
import sys


def spread(w, g, t, G, s, k, seed=4921, power=15, nprobe=350, hits=40):
    # Short, tight thermal windows beside a stringer. Test narrow boxes in head-local coordinates.
    h = s[0][-1]
    F = s[2].T
    center = np.array(t[k]["center_mm"])
    d = F.T @ (center - h)

    def collect(v):
        a = refmat(v[:, 0])
        R = a @ F
        z = center - np.einsum("ijk,ik->ij", R, v[:, 1:]) - a @ h
        ang = np.deg2rad(v[:, 0])
        poses = np.c_[z, ang]
        use = np.arange(len(poses))
        for j in [50, 41, 40, 39, 49, 43, 38, 30, 21, 44, 48]:
            p = a[use] @ s[0][j] + z[use]
            use = use[G.distance(p) >= 37.000005]
            if len(use) == 0:
                return []
        flags = Counter()
        ix, c = optical(w, g.probe, t[k]["owner"], z[use] + a[use] @ h, R[use], flags)
        full = use[ix]
        ans = []
        for r in np.argsort(abs(v[full, 0]) + 0.3 * abs(v[full, 1] - d[0]))[:nprobe]:
            j = full[r]
            sh = qs(s, poses[j])
            if quick(G, sh):
                ans.append(poses[j])
                if len(ans) >= hits:
                    break
        return ans

    a = qmc.Sobol(4, scramble=True, seed=seed).random_base2(power)
    x = a * 2 - 1
    x[: len(x) // 2] *= [0.25, 0.64, 0.65, 0.6]
    x[: len(x) // 5, 0] = 0
    v = np.r_[0, d] + x * [18.0, 5.0, 6.0, 6.0]
    v[:, 1:] = np.clip(v[:, 1:], [73.0, -8.4, -11.5], [89.0, 8.4, 11.5])
    return collect(v)


def transfer(w, g, t, G, s, k, poses, keys, anchor=None):
    out = {}
    keys = list(keys)
    u = np.asarray(poses)
    if not len(poses):
        return {}
    for key in keys:
        dv = np.array(t[key]["center_mm"]) - t[k]["center_mm"]
        items = []
        for q in u:
            q = q + np.r_[dv, 0.0]
            v = qs(s, q)
            if not quick(G, v):
                continue
            c = optical_test(w, g, t[key], v)
            if c is None:
                continue
            items.append(dict(rot_deg=np.rad2deg(q[3]), shift_mm=q[:3].tolist(), coil_mm=c.tolist()))
            if len(items) == 4:
                break
        if items:
            out[key] = items
    return out


def main():
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name in sys.argv[1:]:
        f = L / "holds" / (name + ".npz")
        d = standard(dict(np.load(f))) if f.exists() else load_profile(name)
        k = name[:6]
        s = shapes(g, d)[0]
        poses = spread(w, g, t, G, s, k, power=16)
        if (L / "trees" / (name + ".json")).exists():
            poses += [
                np.array(a["q"])
                for i, a in read(L / "trees" / (name + ".json"))["cloud"].items()
                if i == k
            ]
        print(name, len(poses), np.round(poses[0], 4) if poses else None)
        opts = transfer(w, g, t, G, s, k, poses, ["A2-%03d" % j for j in range(3, 64, 3)])
        print("total", len(opts), list(opts))
        save(L / "grid" / (name + ".json"), opts)
        if (L / "trees" / (name + ".json")).exists():
            reach(
                G,
                s,
                read(L / "trees" / (name + ".json"))["entry"],
                opts,
                L / "trees" / (name + "_row.json"),
            )


if __name__ == "__main__":
    main()
