"""Connect nearby acquisition stations through a thin clearance corridor without withdrawing."""

from window import *
from connect import path, score


def step_path(G, s, a, b, seed=223, tries=60):
    direct = path(G, s, a, b)
    if direct:
        return direct
    d = qmc.Sobol(5, scramble=True, seed=seed).random_base2(11)
    dx = np.array(
        [
            (x, y, 0.0, 0.0)
            for y in (-0.45, -1.0, -2.0, -3.0, -5.0, 0.35, 0.8, -7.0, -10.0, -14.0)
            for x in (0.0, -0.5, 0.5, 1.0, -1.0, -2.0, 2.0)
        ]
    )
    for r in dx:
        m = (a + b) * 0.5 + r
        if not quick(G, qs(s, m)):
            continue
        v = path(G, s, a, m)
        if v:
            u = path(G, s, m, b)
            if u:
                return v + u
    flags = []
    for v in np.linspace(0.1, 0.9, 9):
        t = a * (1 - v) + b * v
        part = qs(s, t)
        flags.append(bridge(G, part, part)[0])
    print("bridge", np.round([a[2], b[2]], 1), flags)
    seed1 = [a]
    seed2 = [b]
    trace1 = [[]]
    trace2 = [[]]
    for u in d[:tries]:
        t = u[0]
        v = (a * (1 - t) + b * t) + (2 * u[1:] - 1.0) * [4.0 + 3.0 * (u[0] < 0.2), 5.0, 9.0, 0.044]
        if u[2] < 0.5:
            v[1] -= u[1] * 6
        if not quick(G, qs(s, v)):
            continue

        def take(z, h):
            for j in sorted(range(len(z)), key=lambda k: score(z[k], v))[:4]:
                p = path(G, s, z[j], v)
                if p:
                    z.append(v)
                    h.append(h[j] + p)
                    return h[-1]

        r = take(seed1, trace1)
        q = take(seed2, trace2)
        if q and r:
            return r + list(reversed(q[:-1])) + [b]
    return None


def widen(w, g, G, t, s, i, spots, keys, wide=12):
    cands = []
    for k in keys:
        if not spots.get(k):
            continue
        shift = np.array(t[i]["center_mm"]) - t[k]["center_mm"]
        if abs(shift[0]) > 11:
            continue
        for p in spots[k][:2]:
            cands.append(Q(p) + np.r_[shift, 0.0])
    return region(
        w, g, G, s, t[i], cands, power=wide, angle=5.0, side=4.5, along=14.0, height=2.0, keep=9
    )


def tunnel(w, g, G, t, name, wide=13):
    tree = read(L / "trees" / (name + ".json"))
    cloud = tree["cloud"]
    s = shapes(g, load_profile(name))[0]
    spots = read(L / "reach" / (name + ".json"))
    target = L / "trees" / (name + "_joined.json")
    if target.exists():
        cloud = read(target)["cloud"]
        tree["cloud"] = cloud
    for i in list(spots):
        if not spots[i]:
            v = widen(
                w,
                g,
                G,
                t,
                s,
                i,
                spots,
                sorted(spots, key=lambda k: abs(int(k[-3:]) - int(i[-3:]))),
                wide + 1,
            )
            print(i, len(v), "extra")
            spots[i] = v
    if "mirror" in name:
        for i in ["A1-036", "A1-038", "A1-034"]:
            opts = widen(w, g, G, t, s, i, spots, sorted(spots), wide)
            if opts:
                spots[i] = opts
    seen = set()
    for step in range(3):
        for key in list(spots):
            if key in cloud:
                continue

            def order():
                return sorted(
                    (score(np.array(a["q"]), Q(v)), i, j)
                    for i, a in cloud.items()
                    for j, v in enumerate(spots[key])
                    if (key, i, j) not in seen
                )

            pairs = order()
            for c, i, j in pairs[:3]:
                seen.add((key, i, j))
                a = np.array(cloud[i]["q"])
                v = spots[key][j]
                b = Q(v)
                move = step_path(G, s, a, b, tries=220 if step == 0 else 600)
                if move:
                    assert G.proof(s, [a] + move)[0] == 0
                    cloud[key] = dict(
                        q=b.tolist(), parent=i, trail=np.array(move).tolist(), coil_mm=v["coil_mm"]
                    )
                    print("linked", name, key, i, len(move))
                    save(target, tree)
                    break
            if key not in cloud and step == 0:
                more = widen(
                    w,
                    g,
                    G,
                    t,
                    s,
                    key,
                    spots,
                    sorted(spots, key=lambda k: abs(int(k[-3:]) - int(key[-3:]))),
                    wide + 1,
                )
                spots[key] += more
        print(name, step, "missing", sorted(set(spots) - set(cloud)))
        if not (set(spots) - set(cloud)):
            break
    save(L / "reach" / (name + "_joined.json"), spots)
    save(target, tree)


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name in sys.argv[1:]:
        tunnel(w, g, G, t, name)
