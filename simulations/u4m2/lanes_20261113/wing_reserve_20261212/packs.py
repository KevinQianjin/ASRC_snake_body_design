"""Grow grouped floor and ceiling families from previously solved poses."""

from train_stations import *
from sweep_rows import roof_seed
from refit_loads import flip


def row_seed(
    env,
    label,
    ids,
    mirror=False,
    skip=(),
    fliprow=False,
    preferred=(),
    weights=(4.0, 1.0, 1.0),
):
    d, q = start_from(env, 3, label)
    if mirror:
        d = flip(d)
    R = np.diag([1.0, 1.0, -1.0]) if mirror else np.eye(3)
    t = lambda k: np.array(env.t[k]["center_mm"])
    q = {k: u for k, u in q.items() if int(k[3:]) not in skip}
    bad = read(H / "holds" / (label + ".json"))["failed"]
    good = [k for k in q if k not in bad]
    out = {}
    for i in ids:
        k = "A1-%03d" % i
        dest = t(k)

        def score(u):
            dist = dest - R @ t(u)
            return np.linalg.norm(dist * weights)

        pred = min(good, key=score)
        if int(k[3:]) in preferred:
            pred = "A1-%03d" % preferred[int(k[3:])]
        out[k] = np.r_[dest + R @ (q[pred][:3] - t(pred)), R[2, 2] * q[pred][3]]
    return d, out


def fit_row(
    env,
    plant,
    j,
    src,
    name,
    ids,
    mirror=False,
    steps=18,
    cap=27.955,
    turn=99.95,
    end=24.95,
    floor=2.54,
    res=0.065,
    reg=0.08,
    fixture=0.01,
    tw=0.20,
    lock=False,
    tilt=True,
    **kwargs,
):
    if j >= 12:
        d, q = roof_seed(env, src, ids, mirror)
    else:
        d, q = row_seed(env, src, ids, mirror, **kwargs)
    return solve_views(
        env,
        plant,
        j,
        d,
        q,
        "p%02d_" % j + name,
        steps,
        [cap, turn, end],
        floor,
        res,
        res,
        res,
        reg=reg,
        fixture=fixture,
        tweight=tw,
        tilt=tilt,
        remodel=not lock,
    )


def batch(env, p):
    p3 = list(range(40, 77, 2))
    p4 = [3] + list(range(4, 39, 2))
    yield (
        (3, "p03_mid", "far", p3[1:]),
        dict(res=0.10, reg=0.08, fixture=0.006, tw=0.15),
    )
    yield (
        (3, "p03_mid", "cover", p3),
        dict(
            res=0.035,
            reg=0.052,
            fixture=0.01,
            tw=0.13,
            cap=27.98,
            turn=99.98,
            end=24.98,
        ),
    )
    yield (
        (4, "p04_middle", "join", p4),
        dict(
            res=0.045,
            reg=0.045,
            fixture=0.015,
            tw=0.13,
            cap=27.97,
            turn=99.97,
            end=24.97,
        ),
    )
    yield (4, "p04_trio", "group", list(range(34, 49, 2))), dict(res=0.07, reg=0.08)
    yield (3, "p04_middle", "alt", p3, True), dict(res=0.07, reg=0.065)
    yield (
        (3, "p03_mid", "row", p3[1:]),
        dict(res=0.095, reg=0.06, fixture=0.02, tw=0.2, skip=[42, 44, 46, 48]),
    )
    yield (4, "p03_mid", "row", p4, True), dict(res=0.09, reg=0.06)
    yield (3, "p03_mid", "far2", p3[2:]), dict(res=0.14, reg=0.07)
    yield (
        (12, "p12_rear", "pack", list(range(42, 64, 3))),
        dict(res=0.065, reg=0.075, steps=26),
    )
    yield (
        (12, "p12_tail", "pack2", list(range(42, 64, 3))),
        dict(res=0.065, reg=0.075, steps=26),
    )
    yield (
        (12, "p12_dual", "pack3", list(range(3, 31, 3))),
        dict(res=0.05, reg=0.06, steps=26, tw=0.11),
    )
    yield (
        (12, "p12_mid", "pack4", list(range(24, 46, 3))),
        dict(res=0.06, reg=0.06, steps=26, tw=0.13),
    )
    yield (
        (12, "p12_mid2", "pack5", list(range(33, 58, 3))),
        dict(res=0.04, reg=0.045, steps=26, tw=0.11, cap=27.985, end=24.98),
    )
    yield (
        (12, "p12_lo", "pack6", list(range(3, 34, 3))),
        dict(res=0.05, reg=0.06, steps=26, tw=0.11),
    )
    yield (
        (12, "p12_rear", "pack7", list(range(33, 64, 3))),
        dict(res=0.04, reg=0.05, steps=32, tw=0.14),
    )
    yield (
        (12, "p12_long", "pack8", list(range(3, 31, 3))),
        dict(res=0.035, reg=0.045, steps=30, cap=27.98, end=24.98, tw=0.14),
    )
    yield (
        (12, "p12_mid", "pack9", list(range(21, 43, 3))),
        dict(res=0.09, reg=0.08, steps=20),
    )
    yield (
        (12, "p12_tail", "pack10", list(range(48, 64, 3))),
        dict(res=0.10, reg=0.08, steps=20),
    )


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    cases = list(batch(env, p))
    for idx in map(int, sys.argv[1:]):
        args, kw = cases[idx]
        try:
            fit_row(env, p, *args, **kw)
        except Exception:
            traceback.print_exc()
