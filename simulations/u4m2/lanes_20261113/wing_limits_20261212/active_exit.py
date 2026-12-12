"""Search shorter actively steered approaches to the right roof row at the same station footprints."""

from fast_port import trees
from refit_loads import *
from shots import load_profile
from lower import translate
from cast import pos
from scipy.stats import qmc


def try_exit(G, s, maxtrial=100):
    h = -max(np.max(s[0][1:, 1]) + 31.5, np.max(s[1][:, 1])) - 31.02
    b = s[0][1] - s[0][0]
    end = b * h / b[1]
    u = s[0][-1].copy()
    u[1] = 0.0
    mid = s[0][33].copy()
    mid[1] = 0.0
    delta = -u + np.r_[0.0, h, 0.0]
    ext = qmc.Sobol(2, scramble=True, seed=620).random_base2(8)[:maxtrial]
    shifts = (ext - 0.5) * [240.0, 530.0]
    cand = np.c_[shifts[:, 0], np.zeros(len(ext)), shifts[:, 1]] + delta
    vals = np.vstack(
        [end, delta, np.r_[0.0, h, 0.0], *[(1 - v) * end + v * delta for v in (0.28, 0.6, 0.84)], cand]
    )
    j = np.argmin(abs(s[0][1:, 1] - 80)) + 1
    p = np.vstack([s[0][1:], s[1]])
    selector = p[:, 1] > -10.0
    # Broad phase at section crossings with the lower panel, followed by full edge proof.
    xz = p[selector, ::2][None] + vals[:, None, ::2] * (-p[selector, 1] / h)[None, :, None]
    good = np.all((np.abs(xz[:, :, 0]) < 129.0) & (np.abs(xz[:, :, 1]) < 230.0), axis=1)
    for trial in vals[good][np.argsort(np.linalg.norm(vals[good], axis=1))]:
        if bridge(G, s, pos(s, trial))[0] == 0:
            return trial


def run(w, g, G, plant, key, tag="short", bias=0.0):
    tree = trees(key)
    e = tree["entry"]
    name = e["source"]
    d = load_profile(name)
    dst = name + "_" + tag
    k = name[:6]
    ref = raw(k)
    if "_fl" in name:
        ref = flip(ref)
    R = yaw(e["rot_deg"])
    b = R @ d["base"]
    x = R @ d["root"][0] + e["shift_mm"]
    z = d["z"][0]
    f = d["tension"][0]
    plant.orient(b)
    first = rebuild(plant, z, f, b, x)
    q = [first]
    v = stack(q, d, b)
    s = shapes(g, v)[0]
    assert quick(G, s)
    h0 = rec(plant, z, b, x)[0]
    K = len(ref["z"]) - 1
    old = [rec(plant, r, ref["base"], a)[0] for r, a in zip(ref["z"], ref["root"])]
    sh0 = None
    H = None
    fail = 0
    for it in range(33):
        if it % 3 == 0:
            H = None
        p, m, dp, dm, H, D = diff(plant, z, f, b, x, H)
        a = min((it + 1) * max(1, int(K / 10)), K)
        obj = old[a] + (h0 - old[0]) * max(0.0, 1.0 - a / K)
        if it >= 11:
            obj -= b[:, 0] * ((it - 10) * 4.0)
        u = np.sign(b[2, 0])
        obj[-16:, 2] += bias * u * min(1.0, it / 5.0)
        gn = critical(G, w, [np.zeros(4)], clear=37.6, extra=0.87)
        y = step(p, m, dp, dm, obj, f, f, x, x, 30.0, 27.0, 105.0, 0.43, None, extra=gn)
        if y is None:
            break
        ok = False
        for ratio in [1.0, 0.68, 0.42, 0.21, 0.1, 0.046, 0.021]:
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
                    [1.0, 0.0, 0.0],
                    [1.0, 0.2, -1.0],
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
            if fail >= 3:
                break
            continue
        q.append(rr)
        s = vv
        z = zh
        f = ff
        x = xx
        fail = 0
        v = stack(q, d, b)
        np.savez_compressed(L / "cache" / (dst + ".npz"), **v)
        out = try_exit(G, s, 80) if it >= 4 and it % 2 == 0 else None
        print(dst, it, round(f.max(), 2), rr["bend"][-2:].round(1), ratio, s[0][-1].round(1))
        if out is None:
            continue
        np.savez_compressed(L / "profiles" / (dst + ".npz"), **v)
        p = np.array([np.zeros(4), np.r_[out, 0.0]])
        root = Q(e)

        def convert(r):
            theta = r[3] - root[3]
            return np.r_[r[:3] - yaw(np.rad2deg(theta)) @ root[:3], theta].tolist()

        for row in tree["cloud"].values():
            row["q"] = convert(np.array(row["q"]))
            if "trail" in row:
                row["trail"] = [convert(np.array(i)) for i in row["trail"]]
        tree["entry"] = dict(
            mode="steer", source=dst, rot_deg=0.0, shift_mm=[0.0, 0.0, 0.0], port_q=p.tolist()
        )
        save(L / "trees" / (dst + ".json"), tree)
        print("EXIT", dst, it, np.linalg.norm(out))
        return True
    return False


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    for key in sys.argv[1:]:
        try:
            run(w, g, G, plant, key)
        except Exception:
            import traceback

            traceback.print_exc()
