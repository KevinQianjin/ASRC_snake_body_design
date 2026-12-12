"""Solve a shared gravity-loaded travel posture with a short active excursion per view.

Keep root tilt, gravity, and the outer shaft unchanged. Search for a second winch
command with an unobstructed line across the heads of the fasteners. The entry
pose and service stations are checked from scratch in the final validation.
"""

from refine_links import *
from refit_loads import diff, rebuild, correct
from midpoint import probe as halfway
from rod_catalog import FixedWinch
from audit_caps import locked_shapes
from guards import body, probe
from turns import supporting


def state(d, i):
    return {k: v[i] for k, v in d.items() if k not in ("id", "base")}


def lift(
    env,
    plant,
    label,
    tag="l1",
    height=5.0,
    gap=0.65,
    iterations=10,
    reg=0.22,
    debug=1,
    only=None,
):
    s, q, m, d = load_pass(env, label)
    if only:
        q = {k: q[k] for k in only}
    G = env.G
    b = d["base"]
    plant.orient(b)
    r0 = state(d, 0)
    x0 = r0["root"]
    q0 = np.array(list(q.values()))
    # Constraints at intermediate translations help clear changes of CAD height.
    c = sorted(q, key=lambda i: env.t[i]["center_mm"][2])
    trial = np.vstack(
        [q0] + [q[i] + (q[j] - q[i]) * u for i, j in pairwise(c) for u in [0.5]]
    )
    p0 = np.vstack([s[0][1:], s[1]])
    goal = p0.copy()
    goal[39:, 1] += np.linspace(0.0, height, 19).clip(max=height * 0.8) * 1.25
    goal[49:, 1] = p0[49:, 1] + height
    mask = np.r_[[0.022] * 12, [0.027] * 14, [0.04] * 13, [0.055] * 10, [0.17] * 9]
    W0 = np.diag([reg] * 12 + [0.13] * 3)
    r = r0
    best = 1.0e9
    label2 = label + "_" + tag
    for it in range(iterations):
        z = r["z"]
        f = r["tension"]
        x = r["root"]
        p, ang, dp, da, Hess, D = diff(plant, z, f, b, x)
        C, h = supporting(plant, z, D, ang, [99.74, 24.76], 15)
        jac = [C]
        rhs = [h]
        pen = [np.full(len(h), 6.0)]
        margins = []
        for u in trial:
            R = off(u)
            poses = p @ R.T + u[:3]
            deriv = R @ dp
            j, v = body(G, poses, deriv, gap, buf=1.6)
            j1, v1 = probe(G, poses, deriv, gap, buf=1.6)
            jac.extend([j, j1])
            rhs.extend([v, v1])
            pen.extend([np.ones(len(j)), np.ones(len(j1))])
            margins.append([v.min(initial=1.6) + gap, v1.min(initial=1.6) + gap])
        margins = np.array(margins)
        minclear = margins.min(axis=0)
        offset = np.r_[f - r0["tension"], x - x0]
        W = np.vstack([(dp * mask[:, None, None]).reshape(-1, 15), W0])
        e = np.r_[((p - goal) * mask[:, None]).ravel(), W0 @ offset]
        value = np.linalg.norm(e) + 250 * np.linalg.norm(
            np.minimum(0.0, np.concatenate(rhs))
        )
        if debug:
            print(
                label2,
                it,
                "gap",
                minclear.round(3),
                "cost",
                round(value, 3),
                "head",
                (p[49] - p0[49]).round(2),
                "max_n",
                round(max(f), 2),
                "bends",
                ang[-2:].round(2),
                flush=True,
            )
        if it and value < best and within(r) and not minclear.min() < 0.001:
            cand = stacked_row([r0, r], d)
            t = shapes(env.g, cand)[1]
            bad = [k for k, v in q.items() if bridge(G, qs(s, v), qs(t, v))[0]]
            if not bad:
                best = value
                np.savez_compressed(H / "stages" / (label2 + ".npz"), **cand)
                print("LIFT", label2, "within", minclear.round(3), flush=True)
                if np.all(minclear > gap - 0.01) and it >= 2:
                    break
            elif debug:
                print("bridge obstruction", bad)
        jac = np.vstack(jac)
        rhs = np.concatenate(rhs)
        lo = np.r_[np.maximum(-3.8, 2.63 - f), [-9.0] * 3]
        hi = np.r_[np.minimum(3.8, 27.78 - f), [9.0] * 3]
        y = bounded_fit(W, e, lo, hi, jac, -rhs, loss=60 * np.concatenate(pen))
        alpha = min(1.0, 10.0 / max(1.0e-8, np.linalg.norm(dp @ y, axis=1).max()))
        for ft in [1.0, 0.7, 0.36, 0.12]:
            yy = alpha * ft * y
            ff = f + yy[:12]
            zt = correct(plant, z + D @ yy[:12], ff, Hess)
            if zt is None:
                continue
            try:
                nextrow = rebuild(plant, zt, ff, b, x + yy[12:])
            except AssertionError:
                continue
            if within(nextrow):
                r = nextrow
                break
        else:
            break
    if best == 1.0e9:
        return
    a = dict(np.load(H / "stages" / (label2 + ".npz")))
    src = label2
    # Use a dedicated profile for the inserted traversal only.
    t = shapes(env.g, a)[1]
    assert within(state(a, 1))
    mid, K, nonlocal_gap = halfway(a, 0, plant, FixedWinch(plant))
    u = shapes(env.g, stacked_row([r0, mid], d))[1]
    ok = [
        k
        for k, v in q.items()
        if not (bridge(G, qs(s, v), qs(u, v))[0] or bridge(G, qs(u, v), qs(t, v))[0])
    ]
    print(
        "MID",
        src,
        len(ok),
        len(q),
        within(mid),
        K,
        nonlocal_gap,
        "motion",
        max(abs(a["rest"][1] - a["rest"][0])),
        flush=True,
    )
    if len(ok) != len(q) or not (within(mid) and K > 1.0e-7 and nonlocal_gap >= 0.0):
        return
    # This stub is only a geometry seed. Restore the loaded profile at export.
    route_layer(env, label, tag, a, q, m)


def route_layer(env, label, tag, a, q, m):
    src = label + "_" + tag
    sub = stacked_row([state(a, 1)], a)
    np.savez_compressed(H / "profiles" / (src + ".npz"), **sub)
    trial = deepcopy(m)
    trial["other"] = {k: v.tolist() for k, v in q.items()}
    trial["travel_only"] = True
    if trial["anchor"] not in q:
        trial["anchor"] = next(iter(q))
    save(H / "optimized" / (src + ".json"), trial)
    job = route(env, src, verbose=1)
    if job is not None:
        job["travel"] = src
        save(H / "reach" / (src + ".json"), job)


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    parser = argparse.ArgumentParser()
    parser.add_argument("labels", nargs="+")
    parser.add_argument("--height", type=float, default=5.0)
    parser.add_argument("--gap", type=float, default=0.65)
    parser.add_argument("--tag", default="l1")
    a = parser.parse_args()
    for label in a.labels:
        try:
            lift(env, p, label, tag=a.tag, height=a.height, gap=a.gap)
        except Exception:
            traceback.print_exc()
