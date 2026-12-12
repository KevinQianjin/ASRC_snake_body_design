"""Connect high corner targets using loaded actuation through the entry instead of a fixed hook."""

from connect import scene, Geometry, make_shapes, read, save, J, np, reach
from curl import check
from oval_spread import deltas


def main():
    w, ps, ts = scene()
    g = ps["oval"]
    G = Geometry(w)
    for path in sorted((J / "profiles").glob("A2-*.npz")):
        p = dict(np.load(path))
        s = make_shapes(g, p)
        k = path.stem[:6]
        test = check(G, s)
        print("upward", path.name, test)
        if test != "ok":
            continue
        ent = dict(mode="steer", rot_deg=0.0, shift_mm=[0.0, 0.0, 0.0], source=path.stem)
        src = np.array(ts[k]["center_mm"])
        spots = {}
        for i, t in sorted(ts.items(), key=lambda r: np.linalg.norm(np.array(r[1]["center_mm"]) - src)):
            if i[:2] != "A2" or abs(t["center_mm"][0] - src[0]) > 25:
                continue
            if np.linalg.norm(src - t["center_mm"]) > 150:
                continue
            sample = 16384 if i == "A2-006" else 512
            spots[i] = list(deltas(w, g, t, G, s[0], src, 0.0, n=sample, seed=886, width=14.0, nkeep=4))
            print(i, len(spots[i]))
        reach(G, s[0], ent, spots, J / "trees" / (k + "_steer.json"))


if __name__ == "__main__":
    main()
