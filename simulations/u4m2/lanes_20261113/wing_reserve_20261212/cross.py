"""Bridge neighboring stroke families without withdrawing the arm.

Track full loads and correct each candidate node in the 12 force, 3 orientation
and 3 translation variables. The bridge proof uses the original CAD plus a
separately re-equilibrated midpoint for each actuator-changing segment.
"""

from joins import *
from turns import supporting
from refit_loads import diff, rebuild, correct, change
from guards import body, probe
from scipy.spatial.transform import Rotation


def cloud(r):
    s = shape(r)
    return np.vstack([s[0][1:], s[1]])


def repair(
    env,
    plant,
    r,
    res=0.75,
    goal=None,
    tilt=True,
    force_reg=0.12,
    rear_reg=0.044,
    debug=0,
    steps=10,
    keep=0.11,
    caps=(28.0, 100.0, 25.0),
):
    n = 18 if tilt else 15
    r0 = r
    if goal is None:
        goal = cloud(r)
    obj = 1.0e14
    sol = None
    loss = 85.0
    aim = np.array(caps) - [0.14, 0.17, 0.14]
    base0 = r["base"]
    b = r["base"].copy()
    x = r["root"].copy()
    f = r["tension"].copy()
    z = r["z"].copy()
    for k in range(steps):
        p, ang, dp, da, Hess, D = diff(plant, z, f, b, x, None, tilt)
        C, g = supporting(plant, z, D, ang, aim[1:], n)
        j, v = body(env.G, p, dp, res, 2.8)
        j1, v1 = probe(env.G, p, dp, res, 2.8)
        gapv = np.array([v.min(initial=2.0), v1.min(initial=2.0)]) + res
        duty = np.r_[g, v, v1]
        t = -r["length"] * b[:, 0]
        J = dp[0].copy()
        if tilt:
            J[:, 12:15] += np.cross(np.eye(3), t).T * 0.01
        orient = so3(base0, b) * 100 if tilt else []
        delta = np.r_[f - r0["tension"], orient, x - r0["root"]]
        pen = np.r_[np.full(12, force_reg), np.full(n - 15, 0.19), [0.043] * 3]
        weights = np.r_[[0.017] * 12, [0.027] * 20, [0.031] * 17, [keep] * 9]
        W = np.vstack(
            [(dp * weights[:, None, None]).reshape(-1, n), J * rear_reg, np.diag(pen)]
        )
        e = np.r_[
            ((p - goal) * weights[:, None]).ravel(),
            (x + t - rear(r0)) * rear_reg,
            pen * delta,
        ]
        cost = np.linalg.norm(e) + loss * np.linalg.norm(np.minimum(0.0, duty))
        if debug:
            print(
                "qp",
                k,
                round(cost, 2),
                gapv.round(3),
                ang[-2:].round(2),
                round(max(f), 3),
            )
        if (
            cost < obj
            and 2.5 <= min(f) <= max(f) <= caps[0]
            and ang[-2] <= caps[1]
            and ang[-1] <= caps[2]
            and gapv.min() > 0.008
        ):
            try:
                tmp = dict(
                    rebuild(plant, z, f, b, x), base=b.copy(), length=r["length"]
                )
                if bridge(env.G, shape(tmp), shape(tmp))[0] == 0:
                    sol = tmp
                    obj = cost
                    if min(duty, default=1.0) > -0.009 and k >= 1:
                        break
            except AssertionError:
                pass
        if k == steps - 1:
            break
        lo = np.r_[np.maximum(-5.0, 2.60 - f), np.full(n - 15, -2.0), [-14.0] * 3]
        hi = np.r_[np.minimum(5.0, aim[0] - f), np.full(n - 15, 2.0), [14.0] * 3]
        if np.any(lo > hi):
            break
        y = bounded_fit(
            W,
            e,
            lo,
            hi,
            np.vstack([C, j, j1]),
            -duty,
            loss * np.r_[np.full(len(g), 7.0), np.ones(len(j) + len(j1))],
        )
        if np.linalg.norm(y) < 1.0e-4:
            break
        a = min(1.0, 14.0 / max(1.0e-8, np.linalg.norm(dp @ y, axis=1).max()))
        for scale in [a, 0.65 * a, 0.28 * a, 0.1 * a]:
            dy = y * scale
            bn = change(b, dy[12:15]) if tilt else b
            plant.orient(bn)
            zt = correct(plant, z + D @ dy[:-3], f + dy[:12], Hess)
            if zt is not None:
                break
        else:
            break
        z = zt
        f = f + dy[:12]
        b = bn
        x = x + dy[-3:]
    return sol


def stitch(
    env, plant, a, b, gap=0.72, level=0, debug=0, cap=6, caps=(28.0, 100.0, 25.0)
):
    G = env.G
    sx, sy = shape(a), shape(b)
    rc = bridge(G, sx, sy)[0]
    try:
        m = equilibrium(plant, a, b, strong=False)
    except (AssertionError, RuntimeError, ValueError):
        return
    sm = shape(m)
    valid = (
        check(m)
        and max(m["tension"]) <= caps[0]
        and m["bend"][-2] <= caps[1]
        and m["bend"][-1] <= caps[2]
    )
    if not rc and valid and not bridge(G, sx, sm)[0] and not bridge(G, sm, sy)[0]:
        if debug:
            print(" " * level, "linked", level, round(link_time(a, b), 3))
        return [b]
    if level >= cap:
        return
    g = min(gap, max(0.11, gap * 0.8**level))
    if debug:
        print(
            " " * level,
            "split",
            level,
            "code",
            rc,
            "valid",
            valid,
            "gap",
            distances(G, cloud(m)).round(3),
            flush=True,
        )
    if valid and min(distances(G, cloud(m))) > g and not bridge(G, sm, sm)[0]:
        sol = m
    else:
        sol = repair(env, plant, m, g, debug=debug > 1, caps=caps)
    if sol is None:
        if debug:
            print("fail at", level)
        return
    first = stitch(env, plant, a, sol, gap, level + 1, debug, cap, caps)
    if first is not None:
        second = stitch(env, plant, sol, b, gap, level + 1, debug, cap, caps)
        if second is not None:
            return first + second


def adapt(
    env,
    p,
    name,
    tag="",
    gap=0.84,
    debug=1,
    cap=6,
    custom=None,
    caps=(28.0, 100.0, 25.0),
):
    a, b = pair(name) if custom is None else custom
    print("ADAPT", name, tag, "cost floor", round(link_time(a, b), 3))
    route = stitch(env, p, a, b, gap, debug=debug, cap=cap, caps=caps)
    if not route:
        print("blocked", name, tag, flush=True)
        return
    out = [a] + route
    np.savez_compressed(H / "extra" / (name + tag + ".npz"), **batch(out, name + tag))
    print(
        "SAVED",
        name,
        tag,
        len(out),
        round(sum(link_time(u, v) for u, v in pairwise(out)), 4),
        flush=True,
    )
    return out


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    ap = argparse.ArgumentParser()
    ap.add_argument("labels", nargs="+")
    ap.add_argument("--gap", type=float, default=0.84)
    ap.add_argument("--tag", default="")
    ap.add_argument("--debug", type=int, default=1)
    opt = ap.parse_args()
    for k in opt.labels:
        try:
            adapt(env, p, k, opt.tag, opt.gap, opt.debug)
        except Exception:
            traceback.print_exc()
