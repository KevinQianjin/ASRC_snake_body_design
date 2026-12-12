"""Look for sequences of adjacent views at a fixed loaded arm shape."""

from cast import (
    Geometry,
    np,
    scene,
    J,
    make_shapes,
    spin,
    yaw,
    quick,
    dbl,
    standard,
    save,
    read,
    bridge,
    feed,
)
from curl import masters
from aim_windows import optical
from scipy.stats import qmc
from scipy.spatial.transform import Rotation
from collections import Counter
import argparse, time


def deltas(w, g, t, G, shape, origin, turn, *, n=2048, seed=0, width=20.0, nkeep=6):
    # Translate the tip centre to the next fastener, then look for yaw and
    # offset corrections in the window. Do not assume the optical test transfers.
    a = np.asarray(t["center_mm"])
    samples = qmc.Sobol(4, scramble=True, seed=seed + t["owner"]).random(n) - 0.5
    offsets = samples[:, 1:] * np.array([42.0, 7.0, 38.0])
    if t["area"] == 3:
        offsets = samples[:, 1:] * np.array([40.0, 40.0, 6.0])
    samples[: n // 3, 0] *= 0.42
    offsets[: n // 3] *= 0.42
    angles = turn + samples[:, 0] * 2 * width
    values = [[0, 0, 0, 0]]
    if t["area"] == 1:
        sign = -np.sign(a[0])
        for x in [14, 15, 16, 11, 8, 3, 0, -2, -6]:
            for deg in [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]:
                values.extend([[x * sign, y, 0, deg] for y in [0.0, 0.5, -0.5]])
    count = min(len(values), n // 2)
    offsets[:count] = np.array(values)[:count, :3]
    angles[:count] = turn + np.array(values)[:count, 3]
    R = Rotation.from_euler("y", angles[:, None], degrees=True).as_matrix()
    delta = a + offsets - R @ origin
    tip = shape[0][-1]
    heads = delta + R @ tip
    F = R @ shape[2].T
    # Reject impossible feed axes or body centres before ray casting.
    ok = delta[:, 1] + shape[0][0, 1] < -25.5
    for k in (41, 24, 32, 16, 49, 39, 44):
        if shape[0][k, 1] < -50:
            continue
        idx = np.flatnonzero(ok)
        if not len(idx):
            return
        c = delta[idx] + R[idx] @ shape[0][k]
        ok[idx[G.distance(c) < 37.0]] = False
    ix = np.flatnonzero(ok)
    if not len(ix):
        return
    slots, coils = optical(w, g.probe, t["owner"], heads[ix], F[ix], Counter())
    take = ix[slots]
    metric = (
        np.linalg.norm(offsets[take], axis=1) * 0.42
        + np.abs(angles[take] - turn) * 1.6
        + 0.04 * np.linalg.norm(delta[take], axis=1)
    )
    keeps = []
    for m in np.argsort(metric):
        k = take[m]
        if any(abs(angles[k] - ang) < 0.9 and np.linalg.norm(delta[k] - d) < 1.5 for ang, d in keeps):
            continue
        u = spin(shape, R[k], delta[k])
        if not g.keeps_inboard(u[0][-1], u[2].T) or not quick(G, u):
            continue
        yield dict(rot_deg=float(angles[k]), shift_mm=delta[k].tolist(), coil_mm=coils[m].tolist())
        keeps.append((angles[k], delta[k]))
        if len(keeps) >= nkeep:
            break


def search(w, g, ts, G, items, z):
    dest = J / z.dest
    dest.mkdir(exist_ok=True)
    for name, origin, shape, subset in items:
        o = dest / (name + ".json")
        results = read(o) if o.exists() else {}
        for k in subset:
            t = ts[k]
            if results.get(k, []) or k in results and not z.retry:
                continue
            v = np.array(t["center_mm"])
            turn = 180 if t["area"] == 1 and v[0] * origin[0] < 0 else 0
            if z.skip and any((J / f / (k + ".json")).exists() for f in ["casts", "assisted", "curl"]):
                continue
            spots = list(
                deltas(w, g, t, G, shape, origin, turn, n=z.n, seed=z.seed, width=z.angle, nkeep=z.keep)
            )
            results[k] = spots
            if spots:
                print(
                    name,
                    k,
                    len(spots),
                    round(spots[0]["rot_deg"], 1),
                    np.array(spots[0]["shift_mm"]).round(1),
                )
            save(o, results)
        print("summary", name, len(results), sum(bool(i) for i in results.values()))


def static(w, g, t, files):
    for name in files:
        path = next((J / "holds").glob(name + "*.npz"))
        i = path.stem[:6]
        d = standard(dict(np.load(path)))
        src = np.array(t[i]["center_mm"])
        shape = make_shapes(g, d)[0]
        members = [
            k
            for k, v in t.items()
            if i[:2] == k[:2] and (i[1] == "3" or abs(v["center_mm"][0] - src[0]) < 58)
        ]
        yield path.stem, src, shape, members


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--n", type=int, default=2048)
    a.add_argument("--dest", default="spread")
    a.add_argument("--seed", type=int, default=330)
    a.add_argument("--angle", type=float, default=20.0)
    a.add_argument("--keep", type=int, default=4)
    a.add_argument("--retry", action="store_true")
    a.add_argument("--skip", action="store_true")
    a.add_argument("ids", nargs="*")
    z = a.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    if z.ids:
        items = static(w, g, t, z.ids)
    else:
        subset = [k for k in t if "A1-003" <= k <= "A1-078"]
        items = [(name, src, s[0], subset) for name, src, s in masters(w, g, t, G)]
    search(w, g, t, G, items, z)
