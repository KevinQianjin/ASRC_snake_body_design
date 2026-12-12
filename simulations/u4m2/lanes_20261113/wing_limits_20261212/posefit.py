"""Pose-locked corrections to the winch solution and its support orientation."""

from refit_loads import *
from shots import prior, load_profile, optical_test
from scipy.spatial.transform import Rotation


def place(
    plant,
    w,
    g,
    t,
    G,
    d,
    cap=29.9,
    bend=26.8,
    bend5=104.9,
    reserve=37.48,
    tilt=True,
    refi=0,
    rot6=0,
    cycles=15,
    penalty=120.0,
    weights=None,
    shifts=None,
):
    q = refi
    b0 = d["base"]
    z0 = d["z"][q]
    x0 = d["root"][q]
    f0 = d["tension"][q]
    b = b0
    x = x0
    f = f0
    z = z0
    orig, m0 = rec(plant, z0, b0, x0)
    n = 18 if tilt else 15
    if shifts is None:
        shifts = [np.zeros(4)]
    guard = critical(G, w, shifts, clear=reserve, extra=-0.3)
    H = None
    best = None
    loss = 1.0e9
    for it in range(cycles):
        p, m, dp, dm, H, D = diff(plant, z, f, b, x, H, orient=tilt)
        if it == 0:
            back = np.r_[np.full(14, 0.028), np.full(16, 0.06), np.full(19, 0.17), np.full(9, penalty)]
            if weights is not None:
                back = weights
        R = dp * back[:, None, None]
        r0 = Rotation.from_matrix(b @ b0.T).as_rotvec() * 100.0
        reg = np.r_[np.full(12, 0.20), np.full(n - 15, 0.25), [0.015] * 3]
        W = np.vstack([R.reshape(-1, n), np.diag(reg)])
        e = np.r_[((p - orig) * back[:, None]).ravel(), reg * np.r_[f - f0, r0[: n - 15], x - x0]]
        lo = np.r_[2.6 - f, -26.0 - r0[: n - 15], [-100.0] * 3]
        hi = np.r_[cap - f, 26.0 - r0[: n - 15], [100.0] * 3]
        C = -dm[-2:]
        v = m[-2:] - [bend5, bend]
        U, l = guard(p, dp)
        y = None
        for r in [0.0, -0.25, -0.6, -1.25, -2.0, -4.0, -8.0, -15.0]:
            y = quadratic(W, e, lo, hi, np.vstack([C, U]), np.r_[v, l + r])
            if y is not None:
                break
        if y is None:
            break
        sigma = min(
            1.0,
            3.25 / (np.max(abs(y[:12])) + 0.0001),
            3.5 / (np.max(abs(y[12:15])) + 0.0001) if tilt else 1.0,
        )
        y *= sigma
        bn = change(b, y[12:15]) if tilt else b
        plant.orient(bn)
        zh = correct(plant, z + D @ y[:-3], f + y[:12], H)
        if zh is None:
            H = None
            continue
        x = x + y[-3:]
        f = f + y[:12]
        b = bn
        z = zh
        S = rebuild(plant, z, f, b, x)
        v = stack([S], d, b)
        sh = shapes(g, v)[0]
        e, m = rec(plant, z, b, x)
        dif = np.linalg.norm(e - orig, axis=1)
        rc = bridge(G, sh, sh)[0]
        good = optical_test(w, g, t, sh) is not None
        score = (
            100 * max(0.0, f.max() - 30)
            + max(dif[-9:])
            + (not good) * 20
            + (rc != 0) * 20
            + max(0.0, m[-1] - 27) * 100
            + max(0.0, m[-2] - 105.0) * 100
        )
        if score < loss:
            loss = score
            best = v
        print(
            str(d["id"]),
            it,
            "ang",
            m[-2:].round(3),
            "f",
            round(f.max(), 3),
            "base",
            np.round(Rotation.from_matrix(b @ b0.T).as_rotvec() * 100, 2),
            "head",
            round(max(dif[-9:]), 4),
            "rc",
            rc,
            "opt",
            good,
            round(r, 2),
        )
        if it >= 1 and good and rc == 0 and score < 0.015 and np.max(np.abs(y)) < 0.25:
            break
        if it % 2 == 1 or sigma < 0.9:
            H = None
    return best


def main():
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs="+")
    p.add_argument("--tag", default="lock")
    p.add_argument("--fixed", action="store_true")
    p.add_argument("--cap", type=float, default=29.85)
    p.add_argument("--m6", type=float, default=26.7)
    p.add_argument("--m5", type=float, default=104.75)
    p.add_argument("--penalty", type=float, default=75.0)
    z = p.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(28.0)
    for k in z.ids:
        d = inputs(k)
        y = place(
            plant,
            w,
            g,
            t[k],
            G,
            d,
            cap=z.cap,
            bend=z.m6,
            bend5=z.m5,
            penalty=z.penalty,
            tilt=not z.fixed,
        )
        if y is not None:
            np.savez_compressed(L / "holds" / (k + "_" + z.tag + ".npz"), **y)


if __name__ == "__main__":
    main()
