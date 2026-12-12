"""Keep a verified common entry, then search rigid motions around the matched camera footprint."""

from refit_loads import (
    L,
    J,
    OUT,
    OLD,
    np,
    read,
    save,
    scene,
    inputs,
    shapes,
    flip,
    Geometry,
    quick,
    spin,
    qs,
    bridge,
    feed,
    Rotation,
    yaw,
)
from connect import join, Q, reach
from curl import check
from aim_windows import optical
from scipy.stats import qmc
from collections import Counter
from cast import optical_test
import argparse


def prior(key, mirror=False):
    tag = key + ("_infN_s0m1_pull_mirror" if mirror else "_infN_s0m1_pull") if key == "A1-020" else key
    return [
        read(q)
        for q in (J / "trees").glob(tag + "*.json")
        if key != "A1-020" or ("mirror" in q.stem) == mirror
    ]


def load_profile(name):
    f = L / "profiles" / (name + ".npz")
    if f.exists():
        return dict(np.load(f))
    from connect import data

    return data(name)


def entry(G, orig, base, seed, limit=230):
    # The support may change lateral position but always stays collinear with the base axis.
    h = base[0][-1]
    rng = np.random.default_rng(seed)
    tries = [
        np.zeros(4),
        np.r_[-1.0208201525, 0.0, 35.475237513, 0.01745329252],
        np.r_[-1.9103502, 0.0, 24.763746, 0.01745329252],
    ]
    for z in (-75, -48, -35, -24, 0, 24, 36, 48, 75):
        for a in (0, 1, -1, 3, -3):
            for x, y in [(0.0, 0.0), (1.0, 0.0), (-1.0, 0.0), (0.0, -0.7), (0.0, 0.8)]:
                tries.append(np.r_[np.array([x, y, z]) + h - yaw(a) @ h, np.deg2rad(a)])
    for z in [0, -5, 5, -10, 10, -20, 20, 35, -35]:
        for x, y in [
            (0, 0.3),
            (0, -0.4),
            (1, 0),
            (-1, 0),
            (0, 0),
            (0, -1.0),
            (2, 0),
            (-2, 0),
            (0, 1.0),
            (-3, 0),
            (3, 0),
        ]:
            tries.append(np.array([x, y, z, 0.0]))
    errors = Counter()
    for i in range(limit):
        if i < len(tries):
            q = tries[i]
        else:
            a = rng.uniform(-4, 4)
            q = np.r_[rng.uniform([-6.0, -3, -32], [6.0, 3, 32]) + h - yaw(a) @ h, np.deg2rad(a)]
        r = q
        e = qs(orig[-1], r)
        ext = feed(e)
        if ext is None or bridge(G, e, ext)[0]:
            errors["withdraw"] += 1
            continue
        if not quick(G, qs(orig[0], r)):
            errors["capture"] += 1
            continue
        v = check(G, [qs(o, r) for o in orig])
        errors[v] += 1
        if v == "ok":
            print("entry", i, r.round(2))
            return r
    print("entry_failed", errors.most_common(6))


def refmat(a):
    return Rotation.from_euler("y", np.asarray(a)[:, None], degrees=True).as_matrix()


def options(w, g, t, G, s, ref, source, old, turn, n, seed, maxret=4, wide=22):
    v = np.zeros((0, 4))
    center = np.asarray(t["center_mm"])
    tip = s[0][-1]
    rng = qmc.Sobol(4, scramble=True, seed=seed + t["owner"])
    for p in old + [None]:
        if p is None:
            z = np.r_[center - yaw(turn) @ source, np.deg2rad(turn)]
        else:
            z = np.array(p)
        local = ref[2] @ (yaw(-np.rad2deg(z[3])) @ (center - z[:3]) - ref[0][-1])
        orig = tip + s[2].T @ local
        cnt = 256 if p is not None else n
        samples = 2 * rng.random(cnt) - 1
        samples[: cnt // 2] *= 0.35
        if p is not None:
            delta = samples[:, 1:] * np.array([2.6, 1.2, 2.6])
            ang = samples[:, 0] * 2.6
        else:
            delta = samples[:, 1:] * np.array([21.0, 4.0, 19.0])
            ang = samples[:, 0] * wide
            if t["area"] == 1:
                ax = np.array(
                    [
                        [x * -np.sign(center[0]), y, zz]
                        for x in (0, 14, 15, 16, 13, 12, 2, -2)
                        for y in (0.0, -0.6, 0.6)
                        for zz in (0.0, 2.0, -2.0)
                    ]
                )
                ax = np.tile(ax, (5, 1))
                delta[: len(ax)] = ax
                ang[: len(ax)] = np.repeat([0, -2, 2, -5, 5], len(ax) // 5)
        ind = np.arange(1, 60)
        ang[:60] = 0.0
        delta[0] = 0.0
        if t["area"] == 2:
            delta[:60] = np.array(
                [
                    [x, y, z]
                    for x in [0.0, -1.0, 1.0, 2.0, -2.0]
                    for y in [0.0, -1.0, 1.0, -2.0]
                    for z in [0.0, 1.0, -1.0]
                ]
            )
        a = np.rad2deg(z[3]) + ang
        r = refmat(a)
        d = center + delta - r @ orig
        v = np.vstack([v, z, np.column_stack([d, np.deg2rad(a)])])
    v = np.unique(np.round(v, 9), axis=0)
    angles = np.rad2deg(v[:, 3])
    trans = v[:, :3]
    R = refmat(angles)
    ix = np.arange(len(v))
    for k in (41, 39, 25, 42, 48, 16):
        if s[0][k, 1] < -58:
            continue
        pp = trans[ix] + R[ix] @ s[0][k]
        ix = ix[G.distance(pp) >= 37.0]
        if not len(ix):
            return []
    a, coils = optical(w, g.probe, t["owner"], trans[ix] + R[ix] @ tip, R[ix] @ s[2].T, Counter())
    slots = ix[a]
    if not len(slots):
        return []
    cost = (
        np.abs(angles[slots] - turn) * 8
        + np.abs(trans[slots, 0]) * 0.22
        + np.abs(trans[slots, 1]) * 0.5
        + np.abs(trans[slots, 2]) * 0.017
    )
    cost += np.maximum(0.0, coils[:, 1] - 26.5) * 0.27 + np.maximum(0.0, 4.0 - coils[:, 0]) * 0.2
    res = []
    kept = []
    for j in np.argsort(cost):
        i = slots[j]
        b = v[i]
        if any(abs(u[3] - b[3]) < 0.01 and np.linalg.norm(u[:3] - b[:3]) < 1.3 for u in kept):
            continue
        sh = qs(s, b)
        if not g.keeps_inboard(sh[0][-1], sh[2].T) or not quick(G, sh):
            continue
        res.append(dict(rot_deg=float(angles[i]), shift_mm=trans[i].tolist(), coil_mm=coils[j].tolist()))
        kept.append(b)
        if len(res) >= maxret:
            break
    return res


def extend(w, g, t, G, name, mirror, side, z):
    k = name[:6]
    stored = name + ("_mirror" if mirror else "")
    out = stored + ("_right" if side > 0 else "_left" if side < 0 else "")
    p = load_profile(name)
    d = flip(p) if mirror else p
    if mirror:
        np.savez_compressed(L / "profiles" / (stored + ".npz"), **d)
    ss = shapes(g, d)
    src = inputs(k)
    if mirror:
        src = flip(src)
    s = ss[0]
    r = shapes(g, src)[0]
    target = np.array(t[k]["center_mm"]) * [1.0, 1.0, -1 if mirror else 1]
    turn = 180.0 if side > 0 else 0.0
    prefix = np.r_[5.8 if side > 0 else 0.0, 0.0, 0.0, np.deg2rad(turn)]
    if side and mirror:
        prefix[2] = 0.0
    old = prior(k, mirror)
    print("start", out)
    dest = L / "trees" / (out + ".json")
    if dest.exists():
        ent = read(dest)["entry"]
    elif k == "A1-080":
        route = read(J / "trees" / "A1-080_fixture.json")["entry"]
        path = route["q"]
        if G.proof(s, path)[0]:
            tr, mg, stat = G.find(s, 800, 1117)
            if tr is None:
                print("failed fixture")
                return
            path = tr.tolist()
        ent = dict(mode="fixture", source=stored, shift_mm=[0.0, 0.0, 0.0], rot_deg=0.0, q=path)
    else:
        stack = [qs(u, prefix) for u in ss]
        opt = entry(G, stack, stack[0], 790 + t[k]["owner"], z.budget)
        if opt is None:
            return
        ent = dict(
            mode="steer",
            source=stored,
            shift_mm=(opt[:3] + yaw(np.rad2deg(opt[3])) @ prefix[:3]).tolist(),
            rot_deg=float(turn + np.rad2deg(opt[3])),
        )
    cache = L / "reach" / (out + ".json")
    spots = read(cache) if cache.exists() else {}
    for i, mark in t.items():
        if z.only and i not in z.only:
            continue
        if side and not (i >= "A1-003" and i <= "A1-078" and side * mark["center_mm"][0] > 0):
            continue
        if (
            not side
            and k.startswith("A2")
            and (not i.startswith("A2-") or abs(mark["center_mm"][0] - target[0]) > 40)
        ):
            continue
        if k == "A1-080" and i != k:
            continue
        if i in spots and (spots[i] or not z.retry):
            continue
        rr = [e["cloud"][i]["q"] for e in old if i in e["cloud"]]
        if not rr and not z.full:
            continue
        if k == "A1-080":
            rr = [[0.0, 0.0, 0.0, 0.0]]
        spots[i] = options(w, g, mark, G, s, r, target, rr, turn, z.n, z.seed, maxret=z.keep)
        print(i, len(spots[i]))
        save(cache, spots)
    reach(G, s, ent, spots, dest)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="+")
    p.add_argument("--n", type=int, default=1024)
    p.add_argument("--seed", type=int, default=731)
    p.add_argument("--retry", action="store_true")
    p.add_argument("--full", action="store_true")
    p.add_argument("--keep", type=int, default=4)
    p.add_argument("--budget", type=int, default=270)
    p.add_argument("--only", nargs="+")
    z = p.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name in z.names:
        for side, mirror in (
            [(-1, False), (1, False), (-1, True), (1, True)]
            if name.startswith("A1-020")
            else [(0, False)]
        ):
            extend(w, g, t, G, name, mirror, side, z)


if __name__ == "__main__":
    main()
