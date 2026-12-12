"""A shared force state and multiple rigid carriage poses, corrected together in a constrained least-squares step."""

from refit_loads import *
import aim_windows as aw
from shots import load_profile, prior
from itertools import product


def frame(p):
    y = p[50:]
    return np.stack(
        [
            np.mean(y[4:] - y[:4], axis=0) / 66,
            np.mean(y[[2, 3, 6, 7]] - y[[0, 1, 4, 5]], axis=0) / 24,
            np.mean(y[1::2] - y[::2], axis=0) / 32,
        ],
        axis=1,
    )


def guard_view(w, g, t, p, dp, slack):
    i = t["owner"]
    P = w.centers[i * 5 : i * 5 + 5]
    F = frame(p)
    D = frame(dp)
    tip = p[49]
    dt = dp[49]
    T = P - tip
    local = T @ F
    der = np.einsum("ij,jks->iks", T, D) - (F.T @ dt)[None]
    # Effective window and first-intercept distance linearized on the nine face samples.
    V = -(np.abs(local[:, 1:]) - g.probe.effective).ravel()
    C = (-np.sign(local[:, 1:, None]) * der[:, 1:]).reshape(-1, dt.shape[1])
    grid = aw.GRID * np.r_[0.0, g.probe.span] + aw.FRONT
    m = grid @ F.T + tip
    dm = np.einsum("ik,jks->ijs", grid, D) + dt[None]
    axis = F[:, 0]
    a = axis[1]
    da = D[1, 0]
    z, _ = w.first_hit(m, m + 70.0 * axis)
    z = np.where((z < 70.0) & (z >= 0.0), z, (P[0, 1] - m[:, 1]) / a)
    dz = (-dm[:, 1] - z[:, None] * da) / a
    return np.vstack([C, -dz, dz]), np.r_[-V + slack, z - 28 + slack, 3.0 + slack - z]


def root_match(
    k,
    keys,
    t,
    w,
    g,
    G,
    plant,
    label="group",
    warm="",
    tilt=False,
    cap=29.8,
    m6=26.72,
    m5=104.65,
    niter=11,
    safe=0.22,
    pull=0.45,
):
    d0 = inputs(k)
    mirror = label.startswith("mirror")
    d = load_profile(warm) if warm else d0
    if mirror:
        d = flip(d)
        d0 = flip(d0)
    n = len(keys)
    m = 15 if tilt else 12
    start = prior(k, mirror)
    if k[:2] == "A1":
        start = [e for e in start if e["entry"]["side"] == -1]
    orig = np.array(
        [
            next(
                (r["cloud"][i]["q"] for r in start if i in r["cloud"]),
                np.r_[np.array(t[i]["center_mm"]) - t[k]["center_mm"], 0.0],
            )
            for i in keys
        ]
    )
    shift = orig.copy()
    shift[:, :3] += d["root"][0]
    if warm == "A2-036_east":
        q0 = Q(read(L / "grid" / "A2-036_east.json")["A2-060"][0])
        shift = np.array(
            [
                q0 + np.r_[d["root"][0] + np.array(t[i]["center_mm"]) - t["A2-060"]["center_mm"], 0.0]
                for i in keys
            ]
        )
    b = d["base"]
    b0 = b
    x = d["root"][0]
    z = d["z"][0]
    f = d["tension"][0]
    f0 = f
    a0, _ = rec(plant, d0["z"][0], d0["base"], d0["root"][0])
    if label.startswith("wide"):
        src = read(L / "grid" / (warm + "_ext.json"))

        def match(i):
            key = min(src, key=lambda k: abs(int(i[3:]) - int(k[3:])))
            return Q(src[key][0]) + np.r_[np.array(t[i]["center_mm"]) - t[key]["center_mm"], 0.0]

        orig = np.array([match(i) for i in keys])
        shift = orig.copy()
        shift[:, :3] += d["root"][0]
        a0 = rec(plant, z, b, x)[0]
    initial = np.array([a0 @ yaw(np.rad2deg(r[3])).T + r[:3] for r in orig])
    N = m + n * 4
    H = None
    best = 999.0
    dest = L / "proposals" / (k + "_" + label)
    guard = critical(G, w, [np.zeros(4)], clear=37.0 + safe, extra=safe + 0.02)
    yprev = np.zeros(N)
    for it in range(niter):
        p, rot, dp, dm, H, D = diff(plant, z, f, b, x, H, orient=tilt)
        r0 = Rotation.from_matrix(b @ b0.T).as_rotvec() * 100
        C = []
        v = []
        W = []
        e = []
        hit = 0
        fr = 0
        opt = []
        qarr = []
        for j, i in enumerate(keys):
            ix = m + 4 * j
            R = yaw(np.rad2deg(shift[j, 3]))
            delta = shift[j, :3] - x
            P = p @ R.T + delta
            dP = np.zeros((len(P), 3, N))
            dP[:, :, :m] = R @ dp[:, :, :m]
            dP[:, :, ix : ix + 3] = np.eye(3)
            dP[:, :, ix + 3] = (P - delta)[:, [2, 1, 0]] * [0.01, 0.0, -0.01]
            U, u = guard(P, dP)
            Y, h = guard_view(w, g, t[i], P, dP, 0.13)
            C.extend([U, Y])
            v.extend([u, h])
            weights = np.r_[[0.012] * 20, [0.06] * 14, [0.085] * 15, [pull] * 9]
            W.append((dP * weights[:, None, None]).reshape(-1, N))
            e.append(((P - initial[j]) * weights[:, None]).ravel())
            F = frame(P)
            S = x - b[:, 0] * 1020.0
            sh = [dbl(np.vstack((R @ S + delta, P[:50]))), dbl(P[50:]), dbl(F.T)]
            rc = bridge(G, sh, sh)[0]
            co = optical_test(w, g, t[i], sh)
            hit += int(rc != 0)
            fr += int(co is None)
            opt.append((rc, co is not None))
            qarr.append(np.r_[delta, shift[j, 3]])
        err = max(0.0, f.max() - 30, rot[-1] - 27, rot[-2] - max(100.0, m5 + 0.2), 2.5 - f.min())
        C = np.vstack(C)
        v = np.concatenate(v)
        cost = 1.0e3 * err + 10.0 * hit + 10.0 * fr + np.linalg.norm(np.maximum(v, 0.0))
        if cost < best:
            best = cost
            hold = stack([rebuild(plant, z, f, b, x)], d, b)
            np.savez_compressed(str(dest) + ".npz", **hold)
            save(
                dest.with_suffix(".json"),
                dict(keys=keys, q=np.array(qarr).tolist(), score=cost, checks=opt),
            )
        print(
            k,
            label,
            it,
            round(cost, 3),
            round(f.max(), 2),
            rot[-2:].round(2),
            "tilt",
            r0.round(2),
            "flags",
            opt,
            flush=True,
        )
        if cost < 0.08 and it >= 1:
            break
        reg = np.r_[np.full(12, 0.19), np.full(m - 12, 0.48), np.tile([0.012, 0.012, 0.012, 0.05], n)]
        W = np.vstack([*W, np.diag(reg)])
        e = np.concatenate(
            [
                *e,
                reg
                * np.r_[
                    f - f0,
                    r0[: m - 12],
                    ((shift - orig - np.r_[x, 0.0]) * [1.0, 1.0, 1.0, 100.0]).ravel(),
                ],
            ]
        )
        ub = np.r_[cap - f, 17.0 - r0[: m - 12], np.tile([120.0, 120.0, 120.0, 15.0], n)]
        lb = np.r_[2.56 - f, -17.0 - r0[: m - 12], np.tile([-120.0, -120.0, -120.0, -15.0], n)]
        B = np.zeros((2, N))
        B[:, :m] = -dm[-2:, :m]
        bound = rot[-2:] - [m5, m6]
        # Seek the smallest relaxation in the local geometry model. Recheck all hard tests separately.
        y = None
        for amount in (0.0, 0.07, 0.14, 0.22, 0.3, 0.5, 0.85, 1.3, 2.0, 3.0, 5.0, 9.0, 16.0, 30.0):
            y = quadratic(W, e, lb, ub, np.vstack([B, C]), np.r_[bound, v - amount])
            if y is not None:
                break
        if y is None:
            break
        scale = min(
            1.0,
            3.5 / (np.max(np.abs(y[:12])) + 0.0001),
            1.9 / (np.max(abs(y[12:15])) + 0.0001) if tilt else 1.0,
        )
        if np.linalg.norm(y[:m]) > 2.0 and y[:m] @ yprev[:m] < -2.0 and it >= 3:
            scale *= 0.5
        if label.startswith("wideS") and it >= 3:
            scale = min(scale, 0.6 if it < 6 else (0.27 if it < 11 else 0.135))
        for _ in range(5):
            trial = y * scale
            bn = change(b, trial[12:15]) if tilt else b
            plant.orient(bn)
            ft = f + trial[:12]
            zh = correct(plant, z + D @ trial[:m], ft, H)
            if zh is not None:
                break
            scale *= 0.5
        if zh is None:
            break
        shift += trial[m:].reshape(n, 4) * [1.0, 1.0, 1.0, 0.01]
        b = bn
        z = zh
        f = ft
        yprev = trial
        if it % 2 == 1 or scale < 0.98:
            H = None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("template")
    p.add_argument("targets", nargs="+", type=int)
    p.add_argument("--label", default="group")
    p.add_argument("--tilt", action="store_true")
    p.add_argument("--start", default="")
    p.add_argument("--steps", type=int, default=11)
    p.add_argument("--safe", type=float, default=0.22)
    p.add_argument("--pull", type=float, default=0.45)
    p.add_argument("--m6", type=float, default=26.7)
    p.add_argument("--m5", type=float, default=104.7)
    p.add_argument("--cap", type=float, default=29.85)
    a = p.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    k = a.template
    root_match(
        k,
        [k[:3] + "%03d" % j for j in a.targets],
        t,
        w,
        g,
        G,
        plant,
        a.label,
        a.start,
        a.tilt,
        a.cap,
        a.m6,
        a.m5,
        a.steps,
        a.safe,
        a.pull,
    )


if __name__ == "__main__":
    main()
