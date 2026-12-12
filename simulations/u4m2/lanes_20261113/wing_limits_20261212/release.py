"""From a constrained corner hold, unfold toward the earlier exterior axis while re-solving every state."""

from refit_loads import *
from shots import load_profile, reach
from lower import translate


def launch(w, g, G, plant, t, name, label, j=0):
    k = "A2-063"
    u = raw(k)
    d = load_profile(name)
    opts = read(L / "grid" / (name + ".json"))
    par = Q(opts[k][j])
    R = yaw(np.rad2deg(par[3]))
    x = R @ d["root"][0] + par[:3]
    b = R @ d["base"]
    z = d["z"][0]
    f = d["tension"][0]
    plant.orient(b)
    first = rebuild(plant, z, f, b, x)
    q = [first]
    s = shapes(g, stack(q, d, b))[0]
    assert quick(G, s) and optical_test(w, g, t[k], s) is not None
    dst = k + "_" + label
    H = None
    h0 = rec(plant, z, b, x)[0]
    old0 = rec(plant, u["z"][0], u["base"], u["root"][0])[0]
    a = 0
    fail = 0
    for it in range(34):
        if it % 4 == 0:
            H = None
        p, m, dp, dm, H, D = diff(plant, z, f, b, x, H)
        a = min(a + 2, len(u["z"]) - 1)
        obj = rec(plant, u["z"][a], u["base"], u["root"][a])[0] + (h0 - old0) * max(0.0, 1.0 - a / 12.0)
        if it >= 13:
            obj += -b[:, 0] * min((it - 12) * 2.0, 28.0)
        shifts = [np.zeros(4)]
        if a == len(u["z"]) - 1:
            shifts += [
                np.r_[-r * b[:, 0], 0.0]
                for r in (
                    8.0,
                    22.0,
                    38.0,
                    56.0,
                    84.0,
                    108.0,
                    132.0,
                    165.0,
                    210.0,
                    250.0,
                    295.0,
                    335.0,
                    390.0,
                    440.0,
                    508.0,
                    580.0,
                )
                if r < (it - 7) * 38
            ]
        gn = critical(G, w, shifts, clear=37.65, extra=0.78)
        y = step(p, m, dp, dm, obj, f, f, x, x, 30.0, 27.0, 105.0, 0.55, None, extra=gn)
        if y is None:
            print("infeasible")
            break
        ok = False
        for ratio in [1.0, 0.68, 0.4, 0.21, 0.1, 0.045, 0.02]:
            delta = y * ratio
            ff = f + delta[:12]
            xx = x + delta[-3:]
            zh = correct(plant, z + D @ delta[:12], ff, H)
            if zh is None:
                continue
            rr = rebuild(plant, zh, ff, b, xx)
            if rr["bend"][-1] > 27.0 or rr["tension"].max() > 30.0:
                continue
            vv = shapes(g, stack([rr], d, b))[0]
            rc = bridge(G, s, vv)[0]
            if rc:
                for dx in [
                    [0.25, 0.0, 0.0],
                    [-0.25, 0.0, 0.0],
                    [0.0, -0.33, 0.0],
                    [0.0, 0.35, 0.0],
                    [0.5, -0.5, 0.5],
                    [-0.5, -0.5, 0.5],
                    [0.0, -0.8, 1.2],
                    [0.5, 0.1, -0.2],
                ]:
                    nv = translate(vv, dx)
                    if bridge(G, s, nv)[0] == 0:
                        vv = nv
                        rc = 0
                        xx = xx + dx
                        rr["root"] = xx
                        break
            if rc:
                continue
            ok = True
            break
        if not ok:
            fail += 1
            H = None
            print(dst, "blocked", it)
            if fail > 3:
                break
            continue
        fail = 0
        q.append(rr)
        s = vv
        z = zh
        f = ff
        x = xx
        e = feed(s)
        err = bridge(G, s, e)[0] if e else -3
        print(
            dst,
            it,
            "axial",
            err,
            "f",
            round(f.max(), 2),
            "bend",
            rr["bend"][-2:].round(2),
            "step",
            ratio,
            "end",
            s[0][-1].round(2),
        )
        v = stack(q, d, b)
        np.savez_compressed(L / "cache" / (dst + ".npz"), **v)
        if err == 0:
            np.savez_compressed(L / "profiles" / (dst + ".npz"), **v)
            ent = dict(mode="steer", source=dst, rot_deg=0.0, shift_mm=[0.0, 0.0, 0.0])
            cloud = {}
            for i, zs in opts.items():
                valid = []
                for zc in zs:
                    tr = Q(zc)
                    dt = tr[:3] - yaw(np.rad2deg(tr[3] - par[3])) @ par[:3]
                    valid.append(
                        dict(
                            shift_mm=dt.tolist(),
                            rot_deg=np.rad2deg(tr[3] - par[3]),
                            coil_mm=zc["coil_mm"],
                        )
                    )
                cloud[i] = valid
            reach(G, shapes(g, v)[0], ent, cloud, L / "trees" / (dst + ".json"))
            return True
    return False


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    for src, label in [("A2-063_close1", "bend"), ("A2-063_close2", "bend2")]:
        if launch(w, g, G, plant, t, src, label):
            break
