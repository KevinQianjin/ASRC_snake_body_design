"""Search near a valid offset, with pivot and translation around the thermography head."""

from slide import *
from connect import Q


def region(
    w, g, G, s, mark, qs0, seed=416, power=15, angle=4.0, height=2.0, side=1.3, along=6.0, keep=6
):
    if not qs0:
        return []
    h = s[0][-1]
    f = s[2].T
    a = np.array(qs0)
    x = qmc.Sobol(5, scramble=True, seed=mark["owner"] + seed).random_base2(power)
    anchor = a[np.minimum(len(a) - 1, (x[:, 0] * len(a)).astype(int))]
    d = (2 * x[:, 1:] - 1.0) * [side, height, along, angle]
    d[: len(x) // 4] *= [0.28, 0.32, 0.4, 0.42]
    d[: len(x) // 9, 3] = 0.0
    t = anchor[:, 3] + np.deg2rad(d[:, 3])
    r = refmat(np.rad2deg(t))
    tr = anchor[:, :3] + d[:, :3] + (refmat(np.rad2deg(anchor[:, 3])) - r) @ h
    ix = np.arange(len(t))
    for i in [
        50,
        39,
        41,
        42,
        38,
        40,
        45,
        44,
        36,
        43,
        35,
        34,
        49,
        20,
        22,
        16,
        18,
        21,
        23,
        19,
        33,
        15,
        14,
    ]:
        p = tr[ix] + r[ix] @ s[0][i]
        ix = ix[G.distance(p) >= 37.000005]
        if not len(ix):
            return []
    flags = Counter()
    z, c = optical(w, g.probe, mark["owner"], tr[ix] + r[ix] @ h, r[ix] @ f, flags)
    full = ix[z]
    out = []
    chosen = []
    cost = np.abs(t[full]) * 40 + 0.06 * abs(d[full, 2]) + 0.12 * abs(d[full, 1])
    for j in np.argsort(cost)[:480]:
        i = full[j]
        q = np.r_[tr[i], t[i]]
        if any(abs(q[3] - a[3]) < 0.001 and np.linalg.norm(q[:3] - a[:3]) < 0.4 for a in chosen):
            continue
        v = qs(s, q)
        if not quick(G, v) or not g.keeps_inboard(v[0][-1], v[2].T):
            continue
        chosen.append(q)
        out.append(dict(shift_mm=tr[i].tolist(), rot_deg=np.rad2deg(t[i]), coil_mm=c[j].tolist()))
        if len(out) >= keep:
            break
    return out


def enhance(w, g, t, G, name, ids, power=14):
    s = shapes(g, load_profile(name))[0]
    f = L / "grid" / (name + ".json")
    opts = read(f)
    root = next(iter(opts))
    tree = read(L / "trees" / (name + ("_row" if name == "A2-036_f1" else "_rrt") + ".json"))
    for j in ids:
        key = "A2-%03d" % j
        candidates = [
            Q(e) + np.r_[np.array(t[key]["center_mm"]) - t[root]["center_mm"], 0.0] for e in opts[root]
        ]
        ans = region(
            w, g, G, s, t[key], candidates, power=power, angle=8.0, height=3.6, side=2.2, along=9.0
        )
        print(name, j, len(ans), [round(a["rot_deg"], 3) for a in ans])
        if ans:
            opts[key] = ans
        target = L / "grid" / (name + "_ext.json")
        save(target, opts)
    reach(G, s, tree["entry"], opts, L / "trees" / (name + "_ext.json"))


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for case, keys in [
        ("A2-036_f1", [63, 60, 57, 54, 51, 48]),
        ("A2-027_smooth", [30, 33, 36, 39, 6, 3]),
        ("A2-036_smooth", [63, 60, 57, 54, 51, 48]),
        ("A2-027_smooth_fl", [30, 27, 48, 51, 54, 57, 60, 63]),
        ("A2-036_smooth_fl", [27, 30, 33]),
    ]:
        enhance(w, g, t, G, case, keys, power=15)
