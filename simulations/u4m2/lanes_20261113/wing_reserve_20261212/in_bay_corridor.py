"""Plan active transitions between scan strips while keeping the probe inside.

A translation search using the measured inner rim and the interior band below
the upper webs seeds the full CAD checks. It cannot certify any segment.
"""

from network import *
from guards import box, spine
from train_stations import bounded_fit
from exterior import interpolate, recover, state_key
from cross import repair
from functools import lru_cache
from scipy.spatial.transform import Rotation


def centres(env, r, margin=3.0, drop=0.0, step=3.0, scale=1.0):
    """Propose translations for a given shape. Test several vertical slices."""
    arm = cloud(r)
    # Body and probe, excluding the mounting carriage, pass through the rim.
    p = arm[:50]
    tip = arm[50:]
    rmax = 37.0 + margin
    ymin = max(16.0 - tip[:, 1].min(), 40.0 - p[-1, 1])
    ymax = min(215.0 - margin - p[:, 1].max() - 37.0, 207.0 - margin - tip[:, 1].max())
    if ymax < ymin:
        ymax = min(
            267.0 - margin - p[:, 1].max() - 37.0, 265.0 - margin - tip[:, 1].max()
        )
    if ymax < ymin:
        ymax = ymin
    h = np.unique(
        np.r_[np.arange(ymin, ymax, step), np.clip(-drop, ymin, ymax), ymin, ymax]
    )
    y = h[:, None] + p[:, 1]
    if not hasattr(env, "cut_dirs"):
        theta = np.arange(40) * np.pi / 20
        env.cut_dirs = np.c_[np.cos(theta), np.sin(theta)]
        a = env.w.evidence["aperture"]["inner_rims"][0]
        env.cut_rim = (np.asarray(a["outline_mm"])[:, ::2] @ env.cut_dirs.T).max(axis=0)
    normals = env.cut_dirs
    cut = env.cut_rim
    # Soft guide for the lower rib region and the viewing face.
    dy = np.maximum.reduce([y - 11, 5 - y, np.zeros_like(y)])
    radial = np.where(
        dy < rmax, np.sqrt(np.maximum(0.0, rmax * rmax - dy * dy)), -1.0e5
    )
    U = cut - (radial[:, :, None] + (p[:, ::2] @ normals.T)[None]).max(axis=1)
    mx = np.array([244.0, 258.0]) - margin
    mn = np.array([-240.0, -274.0]) + margin
    floor_y = y < 55.0 + rmax
    inside = y > -rmax
    limits = np.where(floor_y[:, :, None], np.array([138.0, 270.0]), mx)
    upper = np.minimum(
        mx - tip[:, ::2].max(axis=0) - 7,
        np.min(
            np.where(inside[:, :, None], limits - p[None, :, ::2] - rmax, 1.0e5), axis=1
        ),
    )
    lower = np.maximum(
        mn - tip[:, ::2].min(axis=0) + 7,
        np.max(
            np.where(
                inside[:, :, None],
                np.maximum(mn, -limits) - p[None, :, ::2] + rmax,
                -1.0e5,
            ),
            axis=1,
        ),
    )
    V = np.vstack([normals, np.eye(2), -np.eye(2)])
    rhs = np.c_[U, upper, -lower]
    # Projection on the most violated half-space is fast for small problems.
    Z = np.zeros((len(h), 2))
    idx = np.arange(len(h))
    for _ in range(35):
        loss = Z @ V.T - rhs
        j = loss.argmax(axis=1)
        ds = loss[idx, j]
        Z -= V[j] * np.maximum(0.0, ds[:, None])
    loss = np.maximum(Z @ V.T - rhs, 0)
    d = np.c_[Z[:, 0], h, Z[:, 1]]
    score = (
        scale * np.sum(Z * Z, axis=1)
        + (h + drop) ** 2
        + 150.0 * np.sum(loss * loss, axis=1)
    )
    for i in np.argsort(score):
        yield d[i], loss[i].max()


def inside(r):
    s = shape(r)
    return min(s[0][-1, 1] - 25.0, s[1][:, 1].min() - 10.5)


def translate(env, r, margin=0.85, steps=12, target=None):
    # Refine with the exact triangle features, holding shape and forces fixed.
    base = r["root"]
    x = base.copy()
    tar = x.copy() if target is None else target
    best = None
    for k in range(steps):
        m = dict(r, root=x)
        P = cloud(m)
        D = spine(env.G, P[:50], 37.0 + margin + 2.0)
        D = D[D[:, 0] < 37.0 + margin + 1.7]
        B = box(env.G, P, 5.5 + margin + 1.8)
        if len(B) > 48:
            B = B[B[:, 0].argsort()[:48]]
        gap = np.r_[D[:, 0] - 37.0, B[:, 0] - 5.50002, inside(m)]
        J = np.vstack([D[:, 2:], B[:, 1:4], [0.0, 1.0, 0.0]])
        if gap.min() > 0.028 and bridge(env.G, shape(m), shape(m))[0] == 0:
            if best is None or gap.min() > best[0]:
                best = gap.min(), m
            if gap.min() > margin - 0.04:
                break
        if k + 1 >= steps:
            break
        dd = bounded_fit(
            np.eye(3),
            x - tar,
            -np.full(3, 15.0),
            np.full(3, 15.0),
            J,
            margin - gap,
            loss=55.0,
        )
        if np.linalg.norm(dd) < 1.0e-5:
            break
        x = x + dd
    if best:
        return best[1]


def locate(env, p, m, limits, margin=3.0, drop=0.0, debug=0):
    if not cap(m, limits):
        fixed = recover(p, m, limits)
        if not fixed:
            raise ValueError(("balance failed", metrics(m)))
        m = fixed
    G = env.G
    orig = m["root"]

    def valid(r):
        return (
            inside(r) >= 0
            and min(distances(G, cloud(r))) >= margin - 0.02
            and not bridge(G, shape(r), shape(r))[0]
        )

    if drop == 0.0 and valid(m):
        return m
    options = []
    for i, (d, tol) in enumerate(centres(env, m, margin=margin, drop=drop)):
        if i and any(np.linalg.norm(d - v[0]) < 13.0 for v in options):
            continue
        options.append((d, tol))
        if len(options) >= 4:
            break
    for d, tol in options:
        a = dict(m, root=orig + d)
        if valid(a):
            return a
        if debug > 1:
            print("seed", d.round(2), round(tol, 3), distances(G, cloud(a)).round(2))
        b = translate(env, a, margin=margin, steps=6)
        if b is not None and min(distances(G, cloud(b))) > min(0.4, 0.25 * margin):
            return b
    for d, tol in options[:2]:
        a = dict(m, root=orig + d)
        b = repair(
            env, p, a, res=min(0.9, margin), caps=limits, steps=9, debug=debug > 1
        )
        if b is not None and inside(b) >= 0:
            return b
    raise ValueError(("Could not project body inside", metrics(m).round(1), options[0]))


def solve_mid(env, p, a, b, limits, depth, debug=0, margin=3.0, method="translate"):
    """Try the physical midpoint first. Move the carriage when it fails."""
    G = env.G
    rc = bridge(G, shape(a), shape(b))[0]
    try:
        m = equilibrium(p, a, b, 0.5, False)
    except Exception:
        m = None
    if m and not rc and cap(m, limits) and inside(m) >= 0:
        if (
            not bridge(G, shape(a), shape(m))[0]
            and not bridge(G, shape(m), shape(b))[0]
        ):
            return
    if depth >= 8:
        raise ValueError(("subdivision exceeded", rc))
    if m is None:
        m = interpolate(p, a, b, 0.5)
    if debug:
        print(
            "  " * depth,
            "split",
            depth,
            rc,
            "at",
            cloud(m)[49].round(1),
            "gap",
            distances(G, cloud(m)).round(2),
            "loads",
            metrics(m)[:4].round(2),
            flush=True,
        )
    spare = max(0.12, margin * 0.68**depth)
    orig = m
    if (
        cap(m, limits)
        and inside(m) >= 0.0
        and min(distances(G, cloud(m))) >= spare
        and not bridge(G, shape(m), shape(m))[0]
    ):
        return m
    if not cap(m, limits):
        u = recover(p, m, limits)
        if u is not None:
            m = u
    if cap(m, limits) and min(distances(G, cloud(m))) > -8.0 and inside(m) > -5:
        n = translate(env, m, spare, steps=7)
        if n and min(distances(G, cloud(n))) > min(spare * 0.15, 0.15):
            return n
    return locate(env, p, m, limits, spare, debug=debug)


def recur(env, p, a, b, limits, depth=0, debug=0, margin=3.0):
    m = solve_mid(env, p, a, b, limits, depth, debug, margin)
    if m is None:
        return [b]
    if debug:
        print(
            "  " * depth,
            "new",
            cloud(m)[49].round(1),
            "gap",
            distances(env.G, cloud(m)).round(2),
            flush=True,
        )
    return recur(env, p, a, m, limits, depth + 1, debug, margin) + recur(
        env, p, m, b, limits, depth + 1, debug, margin
    )


def travel(rows):
    return (
        sum(link_time(a, b) for a, b in pairwise(rows)),
        sum(np.linalg.norm(rear(a) - rear(b)) for a, b in pairwise(rows)),
    )


def fname(tag):
    path = H / "network"
    path.mkdir(exist_ok=True)
    return path / (tag + ".npz")


def keep(rows, tag, limits=CAP):
    assert all(cap(r, limits) for r in rows)
    assert min(inside(r) for r in rows) >= -1.0e-6
    np.savez_compressed(fname(tag), **batch(rows, tag))
    print(
        "ROUTE",
        tag,
        len(rows),
        np.round(travel(rows), 3),
        round(min(inside(r) for r in rows), 3),
        flush=True,
    )
    return rows


def load(tag):
    d = dict(np.load(fname(tag)))
    return [get(d, i) for i in range(len(d["z"]))]


def points(S, q):
    z = tuple(map(int, q.split(",")))
    i, j = z[:2]
    if len(z) == 2:
        _, k, l, *_ = coarse(i, j, S)[0]
    else:
        k, l = z[2:]
    return (i, j, k, l), S[i][k], S[j][l]


def suite(args, margin=3.0, debug=0, prefix="arc", limits=CAP, solver=None):
    jobs = catalogue()
    S = [scan(j) for j in jobs]
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for code in args:
        key, u, v = points(S, code)
        tag = prefix + "_" + "_".join(map(str, key))
        a, b = u["r"], v["r"]
        print(
            "TRY",
            tag,
            label(u),
            label(v),
            "direct",
            round(link_time(a, b), 3),
            flush=True,
        )
        if fname(tag).exists():
            continue
        try:
            if solver is None:
                rows = [a] + recur(env, p, a, b, limits, debug=debug, margin=margin)
            else:
                rows = solver(env, p, a, b, limits, debug, margin)
            keep(rows, tag, limits)
        except Exception:
            print("BLOCKED", tag, flush=True)
            traceback.print_exc(limit=2)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("pairs", nargs="+")
    ap.add_argument("--margin", type=float, default=3.0)
    ap.add_argument("--debug", type=int, default=0)
    ap.add_argument("--prefix", default="arc")
    v = ap.parse_args()
    suite(v.pairs, v.margin, v.debug, v.prefix)
