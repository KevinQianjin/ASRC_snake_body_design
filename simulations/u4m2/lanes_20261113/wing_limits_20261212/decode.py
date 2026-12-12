from shots import *
from collections import Counter


def summary(G, w, g, t, name, s, offset):
    h = Counter()
    second = {}
    for i, q in offset.items():
        v = qs(s, q)
        r = bridge(G, v, v)[0]
        opt = optical_test(w, g, t[i], v)
        h[(r, opt is not None)] += 1
        if (r, opt is not None) not in second:
            second[(r, opt is not None)] = i
            n = v[0]
            dist = G.distance(n)
            print(
                i,
                "rc",
                r,
                "view",
                opt is not None,
                "closest",
                dist.argmin(),
                round(dist.min(), 2),
                "P",
                n[dist.argmin()].round(2),
                "rear",
                n[0].round(1),
            )
    print(name, h)


def main():
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name in ["A2-036_f1", "A2-036_smooth", "A2-027_smooth", "A2-036_smooth_fl", "A2-027_smooth_fl"]:
        f = L / "grid" / (name + ".json")
        if not f.exists():
            continue
        opts = read(f)
        i = next(iter(opts))
        offset = {
            k: Q(opts[i][0]) + np.r_[np.array(t[k]["center_mm"]) - t[i]["center_mm"], 0]
            for k in t
            if k.startswith("A2") and int(k[-3:]) % 3 == 0
        }
        s = shapes(g, load_profile(name))[0]
        summary(G, w, g, t, name, s, offset)
    for name in ["A1-020_lock", "A1-020_keep", "A1-020_compact"]:
        d = dict(np.load(L / "holds" / (name + ".npz")))
        for mir in [False, True]:
            s = shapes(g, flip(d) if mir else d)[0]
            tree = next(i for i in prior("A1-020", mir) if i["entry"]["side"] == -1)
            offset = {k: a["q"] for k, a in tree["cloud"].items() if k != "root"}
            summary(G, w, g, t, name + str(mir), s, offset)


if __name__ == "__main__":
    main()
