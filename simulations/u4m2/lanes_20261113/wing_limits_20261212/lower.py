"""Join flexible, re-tensioned entries to multiple lower-skin thermal stations."""

from window import *
from cast import pos
from scipy.spatial.distance import cdist


def translate(r, dr):
    a = np.asarray(dr)
    return [np.ascontiguousarray(r[0] + a), np.ascontiguousarray(r[1] + a), r[2]]


def choices(G, s, gap=0.0, n=128):
    offsets = np.r_[np.zeros((1, 3)), np.vstack([np.eye(3), -np.eye(3)]) * 0.5]
    grid = np.vstack([np.eye(3), -np.eye(3)])
    offsets = np.vstack([offsets] + [grid * f for f in [1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 9.0, 12.0, 18.0]])
    noise = qmc.Sobol(3, scramble=True, seed=442).random_base2(10)[:n] * 2.0 - 1.0
    noise *= np.linspace(1.0, 18.0, len(noise))[:, None]
    offsets = np.vstack([offsets, noise])
    return offsets[np.argsort(np.linalg.norm(offsets, axis=1))]


def adjust(G, s):
    offset = np.zeros((len(s), 3))
    hot = set()
    for j in range(1, len(s)):
        if bridge(G, s[j], s[j])[0]:
            for dz in choices(G, s[j], n=512):
                p = translate(s[j], dz)
                if bridge(G, p, p)[0] == 0:
                    s[j] = p
                    offset[j] += dz
                    hot.add(j)
                    break
            else:
                return None
    for j in range(len(s) - 1):
        if bridge(G, s[j], s[j + 1])[0] == 0:
            continue
        found = False
        for dz in choices(G, s[j], n=512):
            for ix in (j + 1, j):
                if ix == 0:
                    continue
                u = translate(s[ix], dz)
                if bridge(G, s[ix - 1], u)[0]:
                    continue
                if ix < len(s) - 1 and bridge(G, u, s[ix + 1])[0]:
                    continue
                s[ix] = u
                offset[ix] += dz
                found = True
                break
            if found:
                break
        if not found:
            return None
    return offset if check(G, s) == "ok" else None


def merge(w, g, t, G, name, mirror):
    v = dict(np.load(L / "proposals" / (name + ".npz")))
    info = read(L / "proposals" / (name + ".json"))
    d = load_profile("A1-020_f1" + ("_mirror" if mirror else ""))
    assert np.max(np.abs(d["base"] - v["base"])) < 1.0e-6
    for k in v:
        if k not in ["id", "base"]:
            d[k][0] = v[k][0]
    a = shapes(g, d)
    r = a[0]
    old = next(e for e in prior("A1-020", mirror) if e["entry"]["side"] == -1)
    orig = Q(old["entry"])
    # Retain a single base rotation along each solution.
    baseposes = np.array(info["q"])
    trial = [orig, np.zeros(4)]
    for k in (0, 1, 2, -1, -2, 3, -3, 4, -4, 5, 6):
        for z in [0, 15, 25, 35, 45, -10, -20]:
            for x in [0, -1, 1, 2, -2, 3, -3]:
                trial.append(np.r_[x, 0.0, z, np.deg2rad(k)])
    for iq, q in enumerate(trial):
        tail = [qs(s, q) for s in a[1:]]
        e = feed(tail[-1])
        if e is None or bridge(G, tail[-1], e)[0]:
            continue
        cands = sorted(baseposes, key=lambda u: np.linalg.norm(u[:3] - q[:3]) + 200 * abs(q[3] - u[3]))
        for c in cands[:3]:
            h = r[0][-1]
            ref = c[:3] + (yaw(np.rad2deg(c[3])) - yaw(np.rad2deg(q[3]))) @ h
            for dx in (0.0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0, 4.0, -4.0):
                qq = np.r_[ref + [dx, 0.0, 0.0], q[3]]
                first = qs(r, qq)
                if not quick(G, first) or bridge(G, first, tail[0])[0]:
                    continue
                updates = adjust(G, [first] + tail)
                if updates is None:
                    continue
                updates[0] = qq[:3] - q[:3]
                d["root"] += updates @ yaw(np.rad2deg(q[3]))
                assert check(G, [qs(s, q) for s in shapes(g, d)]) == "ok"
                print("entry", name, iq, q.round(3), np.max(abs(updates), axis=0))
                return (
                    d,
                    dict(
                        mode="steer",
                        source=name,
                        rot_deg=float(np.rad2deg(q[3])),
                        shift_mm=q[:3].tolist(),
                    ),
                    updates[0] @ yaw(np.rad2deg(q[3])),
                )
    print("entry unavailable", name)
    return None


def fill(w, g, t, G, name, d, ent, bias, mir):
    info = read(L / "proposals" / (name + ".json"))
    spots = {}
    s = shapes(g, d)[0]
    o = L / "reach" / (name + ".json")
    old = next(e for e in prior("A1-020", mir) if e["entry"]["side"] == -1)
    priorposes = dict(zip(info["keys"], np.array(info["q"])))
    for i in sorted(set(old["cloud"]) - {"root"}):
        candidates = []
        for k, v in priorposes.items():
            delta = np.array(t[i]["center_mm"]) - t[k]["center_mm"]
            if abs(delta[0]) > 10:
                continue
            wq = v + np.r_[delta, 0.0]
            wq[:3] -= yaw(np.rad2deg(wq[3])) @ bias
            candidates.append(wq)
        origin = np.array(old["cloud"][i]["q"])
        near = min(
            priorposes,
            key=lambda k: (
                abs(t[i]["center_mm"][2] - t[k]["center_mm"][2])
                + 3 * abs(t[i]["center_mm"][0] - t[k]["center_mm"][0])
            ),
        )
        v = priorposes[near]
        dv = v - np.array(old["cloud"][near]["q"])
        q = origin + dv
        q[:3] -= yaw(np.rad2deg(q[3])) @ bias
        candidates.insert(0, q)
        ans = []
        for r in candidates:
            z = qs(s, r)
            if not quick(G, z):
                continue
            co = optical_test(w, g, t[i], z)
            if co is not None:
                ans.append(
                    dict(rot_deg=float(np.rad2deg(r[3])), shift_mm=r[:3].tolist(), coil_mm=co.tolist())
                )
        if not ans:
            ans = region(
                w, g, G, s, t[i], candidates, power=12, angle=4.0, height=2.0, side=2.0, along=5.0
            )
        spots[i] = ans
        print(name, i, len(ans))
        save(o, spots)
    reach(G, s, ent, spots, L / "trees" / (name + ".json"))


def main():
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for name in sys.argv[1:]:
        mir = "mirror" in name
        fun = merge(w, g, t, G, name, mir)
        if fun is not None:
            d, ent, bias = fun
            np.savez_compressed(L / "profiles" / (name + ".npz"), **d)
            save(L / "cache" / (name + ".json"), dict(ent=ent, bias=bias.tolist()))
            fill(w, g, t, G, name, d, ent, bias, mir)


if __name__ == "__main__":
    main()
