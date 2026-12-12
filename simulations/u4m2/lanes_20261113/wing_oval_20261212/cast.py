"""Transfer full-gravity captures in x,y,z and yaw. Check the entire tank at each placement."""

from fixture import Geometry, lib, ptr, dbl, I, P, D, corners, optical, Rotation
from bay import scene, J, save, read, np
from collections import Counter
from pathlib import Path
from scipy.spatial.distance import cdist
import argparse, time

lib.between.restype = I
lib.between.argtypes = [P] * 7 + [D, P]


def bridge(G, s, v, margin=5.0):
    a = np.zeros(3)
    return lib.between(G.geo, *map(ptr, s), *map(ptr, v), margin, ptr(a)), a


def yaw(d):
    a = np.deg2rad(d)
    v = np.cos(a)
    s = np.sin(a)
    return np.array([[v, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, v]])


def standard(d):
    if d["nodes"].ndim == 2:
        d = {k: np.asarray(v)[None] if k not in ["base", "id", "port"] else v for k, v in d.items()}
    return d


def make_shapes(g, d, R=np.eye(3), delta=np.zeros(3)):
    b = R @ d["base"]
    p = d["root"] @ R.T + delta
    n = p[:, None, :] + d["nodes"] @ b.T
    f = b @ d["frames"][:, -1]
    s = p[0] - 1020.0 * b[:, 0]
    return [[dbl(np.vstack((s, v))), dbl(corners(g.probe, v[-1], h)), dbl(h.T)] for v, h in zip(n, f)]


def pos(s, d):
    return [s[0] + d, s[1] + d, s[2]]


def spin(s, R, delta):
    return [dbl(s[0] @ R.T + delta), dbl(s[1] @ R.T + delta), dbl(s[2] @ R.T)]


def optical_test(w, g, t, s):
    if not g.keeps_inboard(s[0][-1], s[2].T):
        return
    idx, sp = optical(w, g.probe, t["owner"], s[0][-1:], s[2].T[None], Counter())
    if len(idx) > 0:
        return sp[0]


def feed(s):
    top = max(s[1][:, 1].max(), s[0][1:, 1].max() + 31.5)
    b = s[0][1] - s[0][0]
    assert b[1] > 0
    delta = -b * ((top + 31.01) / b[1])
    if (top + 31.01) > b[1] - 0.01:
        return
    end = pos(s, delta)
    end[0][0] = s[0][0]
    return end


def quick(G, s):
    return G.proof(s, np.zeros((2, 4)))[0] == 0


def test_angles(w, g, t, G, template, isfall=False):
    for a in (0, 180, 3, -3, 177, -177, 6, -6, 174, -174, 9, -9, 171, -171):
        R = yaw(a)
        src = template["target"]
        offset = np.asarray(t["center_mm"]) - R @ src
        s = spin(template["s"], R, offset)
        if not quick(G, s):
            continue
        coil = optical_test(w, g, t, s)
        if coil is None:
            continue
        yield a, offset, s, coil


def save_cast(dest, i, name, angle, delta, coil, mode, q):
    save(
        dest / (i + ".json"),
        dict(
            id=i,
            source=name,
            rot_deg=angle,
            shift_mm=delta.tolist(),
            coil_mm=coil.tolist(),
            mode=mode,
            q=q.tolist() if q is not None else None,
        ),
    )


def cast(do_rrt):
    w, ps, ts = scene()
    g = ps["oval"]
    G = Geometry(w)
    dest = J / "casts"
    dest.mkdir(exist_ok=True)
    templates = []
    for file in sorted((J / "holds").glob("A2*.npz")):
        d = standard(dict(np.load(file)))
        s = make_shapes(g, d)[0]
        i = file.stem[:6]
        if quick(G, s):
            templates.append(dict(s=s, target=np.array(ts[i]["center_mm"]), source=file.stem, key=i))
    print("bases", len(templates))
    for i, t in ts.items():
        if t["area"] != 2 or (dest / (i + ".json")).exists():
            continue
        if do_rrt and (J / "assisted" / (i + ".json")).exists():
            continue
        options = []
        found = False
        order = sorted(templates, key=lambda q: np.linalg.norm(q["target"] - t["center_mm"]))
        for tmp in order:
            for a, delta, s, coil in test_angles(w, g, t, G, tmp):
                dst = feed(s)
                if dst and not bridge(G, s, dst)[0]:
                    save_cast(dest, i, tmp["source"], a, delta, coil, "axial", None)
                    print(i, "axial", tmp["key"], a)
                    found = True
                    break
                if G.proof(s, dbl([[0.0, 0.0, 0.0, 0.0], [0.0, -345.0, 0.0, 0.0]]))[0] == 0:
                    options.append((tmp["source"], a, delta, s, coil, True))
                else:
                    options.append((tmp["source"], a, delta, s, coil, False))
            if found:
                break
        if found:
            continue
        options.sort(key=lambda q: (not q[-1], np.linalg.norm(q[2])))
        for j, (name, a, delta, s, coil, vertical) in enumerate(options):
            if (not do_rrt and not vertical) or j > 10:
                break
            if vertical:
                q = np.array([[0.0, 0.0, 0.0, 0.0], [0.0, -345.0, 0.0, 0.0]])
            else:
                q, _, _ = G.find(s, 100, t["owner"] * 211 + j)
            if q is None:
                continue
            save_cast(dest, i, name, a, delta, coil, "fixture", q)
            print(i, "fixture", name[:6], a)
            found = True
            break
        if not found:
            print(i, "pending", len(options))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--rrt", action="store_true")
    cast(a.parse_args().rrt)
