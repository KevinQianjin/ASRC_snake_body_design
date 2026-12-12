"""Build collision-checked trees of inserted camera stations reachable from a shared entry."""

from cast import np, J, read, save, Geometry, scene, dbl, make_shapes, spin, yaw, standard, quick
from pathlib import Path
from scipy.spatial.transform import Rotation
import sys, argparse, json


def Q(row):
    return np.r_[row["shift_mm"], np.deg2rad(row["rot_deg"])]


def qs(s, p):
    return spin(s, yaw(np.rad2deg(p[3])), p[:3])


def score(a, b):
    d = a - b
    return np.linalg.norm(d[:3]) + abs(d[3]) * 160.0


def path(G, s, a, b, depth=0):
    if abs(a[3] - b[3]) < 0.32 and G.proof(s, [a, b])[0] == 0:
        return [b]
    if depth >= 7 or score(a, b) < 1.0:
        return
    m = (a + b) / 2
    if not quick(G, qs(s, m)):
        return
    r = path(G, s, a, m, depth + 1)
    if r is None:
        return
    v = path(G, s, m, b, depth + 1)
    if v is not None:
        return r + v


def join(G, s, a, b, extra=False):
    v = path(G, s, a, b)
    if v is not None:
        return v
    if not extra:
        return
    # Pivot yaw about the camera instead of the origin.
    R0, R1 = yaw(np.rad2deg(a[3])), yaw(np.rad2deg(b[3]))
    m = (a + b) / 2
    m[:3] += ((R0 + R1) / 2 - yaw(np.rad2deg(m[3]))) @ s[0][-1]
    for v in (
        [0.0, 0.0, 0.0, 0.0],
        [0.0, 0.5, 0.0, 0.0],
        [0.0, -0.5, 0.0, 0.0],
        [2.0, 0.0, 0.0, 0.0],
        [-2.0, 0.0, 0.0, 0.0],
        [0.0, -4.0, 0.0, 0.0],
        [0.0, 4.0, 0.0, 0.0],
    ):
        w = m + v
        if not quick(G, qs(s, w)):
            continue
        p = path(G, s, a, w)
        if p is None:
            continue
        r = path(G, s, w, b)
        if r is not None:
            return p + r


def data(name):
    p = J / "profiles" / (name + ".npz")
    if not p.exists():
        p = J / "holds" / (name + ".npz")
    return standard(dict(np.load(p)))


def reach(G, s, entry, spots, dest, limit=4):
    root = Q(entry)
    cloud = {"root": dict(q=root.tolist(), parent=None)}
    if dest.exists():
        old = read(dest)
        if entry == old["entry"]:
            cloud = old["cloud"]
    options = {k: v for k, v in spots.items() if v and k not in cloud}
    used = set()

    def store():
        save(dest, dict(entry=entry, cloud=cloud))

    for round_id in range(4):
        ct = 0
        for i in sorted(list(options), key=lambda k: min(score(Q(e), root) for e in options[k])):
            if i in cloud:
                continue
            starts = sorted(
                cloud, key=lambda p: min(score(Q(e), np.array(cloud[p]["q"])) for e in options[i])
            )[:limit]
            pairs = sorted(
                (
                    (score(Q(e), np.array(cloud[p]["q"])), p, idx)
                    for idx, e in enumerate(options[i])
                    for p in starts
                )
            )
            for cost, k, idx in pairs:
                if (i, k, idx) in used:
                    continue
                new = options[i][idx]
                a = np.asarray(cloud[k]["q"])
                b = Q(new)
                if abs(a[3] - b[3]) > 1:
                    continue
                used.add((i, k, idx))
                v = join(G, s, a, b)
                if v is not None:
                    cloud[i] = dict(
                        q=b.tolist(), parent=k, trail=np.array(v).tolist(), coil_mm=new["coil_mm"]
                    )
                    ct += 1
                    break
            if i not in cloud and pairs and round_id == 0:
                for cost, k, idx in pairs[:2]:
                    new = options[i][idx]
                    a = np.asarray(cloud[k]["q"])
                    b = Q(new)
                    if abs(a[3] - b[3]) > 1:
                        continue
                    v = join(G, s, a, b, True)
                    if v is not None:
                        cloud[i] = dict(
                            q=b.tolist(), parent=k, trail=np.array(v).tolist(), coil_mm=new["coil_mm"]
                        )
                        ct += 1
                        break
            if ct and ct % 10 == 0:
                store()
        store()
        if ct == 0:
            break
    print(
        "reachable",
        dest.stem,
        len(cloud) - 1,
        "of",
        sum(bool(v) for v in spots.values()),
        "open",
        sorted(k for k, v in options.items() if k not in cloud),
    )


def spin_root(row):
    if "rot_deg" not in row:
        row = dict(
            **row, rot_deg=float(np.rad2deg(np.arctan2(row["R"][0][2], row["R"][0][0]))), mode="fixture"
        )
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs="*")
    z = p.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    dest = J / "trees"
    dest.mkdir(exist_ok=True)
    roots = sorted((J / "roots").glob("*.json"))
    if z.ids:
        roots = []
        for k in z.ids:
            if k.startswith("A1") and len(k) > 6:
                roots.append(J / "roots" / (k + ".json"))
                continue
            if k.startswith("!"):
                roots.append(J / "assisted" / (k[1:] + ".json"))
                continue
            src = J / "casts" / (k + ".json")
            roots.append(src if src.exists() else J / "assisted" / (k + ".json"))
    for f in roots:
        row = spin_root(read(f))
        name = row["source"]
        file = J / "spread" / (name + ".json")
        if not file.exists():
            continue
        sp = read(file)
        if "side" in row:
            row["mode"] = "steer"
            sp = {k: v for k, v in sp.items() if t[k]["center_mm"][0] * row["side"] > 0}
        else:
            sp[row["id"]] = [row]
        s = make_shapes(g, data(name))[0]
        reach(G, s, row, sp, dest / (f.stem + "_" + row["mode"] + ".json"))


if __name__ == "__main__":
    main()
