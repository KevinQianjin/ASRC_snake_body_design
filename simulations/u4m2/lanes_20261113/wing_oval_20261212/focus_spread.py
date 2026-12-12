"""Extra yaw/translation windows on individual fasteners selected after the broad screen."""

from oval_spread import scene, Geometry, deltas, masters, save, read, np, J, make_shapes, standard
import argparse


def run():
    a = argparse.ArgumentParser()
    a.add_argument("--n", type=int, default=32768)
    a.add_argument("--seed", type=int, default=3579)
    a.add_argument("--angle", type=float, default=21.0)
    a.add_argument("--ids", nargs="+", required=True)
    a.add_argument("--base", nargs="+")
    z = a.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for k in z.ids:
        if k[:2] == "A1":
            options = [(name, src, s[0]) for name, src, s in masters(w, g, t, G)]
        else:
            options = []
            for key in z.base:
                p = next((J / "holds").glob(key + "*.npz"))
                d = standard(dict(np.load(p)))
                options.append((p.stem, np.array(t[p.stem[:6]]["center_mm"]), make_shapes(g, d)[0]))
        for name, origin, shape in options:
            file = J / "spread" / (name + ".json")
            r = read(file) if file.exists() else {}
            if r.get(k):
                continue
            print("new search", name, k)
            spots = list(
                deltas(w, g, t[k], G, shape, origin, 0, n=z.n, seed=z.seed, width=z.angle, nkeep=7)
            )
            if spots:
                r[k] = spots
                save(file, r)
                print(k, name, len(spots), spots[0])
                break


if __name__ == "__main__":
    run()
