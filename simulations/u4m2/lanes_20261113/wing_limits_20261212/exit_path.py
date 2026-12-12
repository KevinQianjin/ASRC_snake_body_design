"""Find an external carriage sweep from a released corner shape, then reverse both motions for entry."""

from shots import *
from refit_loads import sys
from cast import pos


def below(s):
    return -max(np.max(s[0][1:, 1]) + 31.5, np.max(s[1][:, 1])) - 31.02


def straight(G, s):
    h = below(s)
    b = s[0][1] - s[0][0]
    dx = b * (h / b[1])
    u = s[0][-1]
    for delta in [dx, [-u[0], h, -u[2]], [0.0, h, 0.0], [-u[0], h, 0.0]] + [
        [x, h, z] for x in range(-150, -261, -12) for z in range(220, 580, 20)
    ]:
        if bridge(G, s, pos(s, np.array(delta)))[0] == 0:
            return np.array([np.zeros(4), np.r_[delta, 0.0]])


def test(w, g, G, t, name):
    d = dict(np.load(L / "cache" / (name + ".npz")))
    full = shapes(g, d)
    n = len(full)
    for j in [n - 1, 12, 9, 7, 16, 22, 4]:
        if j >= n:
            continue
        shape = full[j]
        q = straight(G, shape)
        if q is None:
            q, m, stat = G.find(shape, 330, 423 + 2 * j)
            print(name, j, stat, "rrt", None if q is None else len(q))
        if q is None:
            continue
        print("done", j, "sweep", q[-1], G.proof(shape, q)[0])
        v = {k: y[: j + 1] if k not in ("base", "id") else y for k, y in d.items()}
        np.savez_compressed(L / "profiles" / (name + ".npz"), **v)
        e = dict(mode="steer", source=name, port_q=q.tolist(), rot_deg=0.0, shift_mm=[0.0, 0.0, 0.0])
        namesrc = "A2-063_close" + ("2" if name.endswith("2") else "1")
        opts = read(L / "grid" / (namesrc + ".json"))
        par = Q(opts["A2-063"][0])
        cloud = {}
        for i, zs in opts.items():
            valid = []
            for zc in zs:
                tr = Q(zc)
                dt = tr[:3] - yaw(np.rad2deg(tr[3] - par[3])) @ par[:3]
                valid.append(
                    dict(shift_mm=dt.tolist(), rot_deg=np.rad2deg(tr[3] - par[3]), coil_mm=zc["coil_mm"])
                )
            cloud[i] = valid
        reach(G, full[0], e, cloud, L / "trees" / (name + ".json"))
        return True
    return False


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name in sys.argv[1:]:
        test(w, g, G, t, name)
