"""Connect viable transfers by a below-oval entry and exit at the same locked shape."""

from slide import *
from refit_loads import standard


def find_port(G, g, d, name, opts, budget=640):
    s = shapes(g, d)[0]
    ranks = [
        (np.linalg.norm(Q(e)[:3]) + 0.4 * np.abs(Q(e)[2]), i, Q(e)) for i, q in opts.items() for e in q
    ]
    if not ranks:
        return
    ordered = sorted(ranks, key=lambda z: z[0])
    tried = set()
    for j, (_, i, q) in enumerate([(0, "native", np.zeros(4))] + ordered):
        if i in tried:
            continue
        tried.add(i)
        v = qs(s, q)
        if not quick(G, v):
            continue
        p, m, stat = G.find(v, budget, 487 + j)
        print(name, i, "entry", None if p is None else len(p), stat)
        if p is None:
            continue
        ent = dict(
            source=name,
            mode="fixture",
            shift_mm=q[:3].tolist(),
            rot_deg=float(np.rad2deg(q[3])),
            q=p.tolist(),
        )
        dest = L / "trees" / (name + "_rrt.json")
        reach(G, s, ent, opts, dest)
        if len(read(dest)["cloud"]) > 1:
            return


def deploy(w, g, t, G, name, mirr=False, budget=640, power=16):
    k = name[:6]
    f = L / "holds" / (name + ".npz")
    d = standard(dict(np.load(f))) if f.exists() else load_profile(name)
    assert d["bend"][:, -1].max() <= 27.0 and d["tension"].max() <= 30.0
    if mirr:
        d = flip(d)
        name += "_fl"
    np.savez_compressed(L / "profiles" / (name + ".npz"), **d)
    s = shapes(g, d)[0]
    cache = L / "grid" / (name + ".json")
    if cache.exists():
        opts = read(cache)
    else:
        if mirr:
            old = read(L / "grid" / (name[:-3] + ".json"))
            poses = []
            for i, q in old.items():
                for e in q:
                    r = Q(e) * [1.0, 1.0, -1.0, -1.0]
                    r[:3] += np.array(t[k]["center_mm"]) - np.array(t[i]["center_mm"]) * [1.0, 1.0, -1.0]
                    poses.append(r)
        else:
            poses = spread(w, g, t, G, s, k, power=power)
        opts = transfer(w, g, t, G, s, k, poses, ["A2-%03d" % j for j in range(3, 64, 3)])
        save(cache, opts)
    print(name, "total", len(opts), list(opts))
    if opts:
        find_port(G, g, d, name, opts, budget)


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name in sys.argv[1:]:
        for m in [False, True]:
            deploy(w, g, t, G, name, m)
