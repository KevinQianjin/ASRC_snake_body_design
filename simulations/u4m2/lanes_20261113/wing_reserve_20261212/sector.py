"""Grow complementary end groups and train against the same load envelope."""

from refine_train import *
from train_stations import *
from refine_reorient import row_seed


def trial(
    env,
    p,
    src,
    ids,
    name,
    j=3,
    mir=False,
    res=0.065,
    weight=(1.0, 1.0, 0.5),
    tw=0.1,
    goal=3.0,
    steps=21,
    skip=(),
    preferred=(),
):
    if j == 12:
        d, q = roof_seed(env, src, ids, mir)
    else:
        d, q = row_seed(env, src, ids, mir, preferred=preferred, skip=skip)
    lab = "p%02d_" % j + name
    meta = solve_views(
        env,
        p,
        j,
        d,
        q,
        lab,
        steps,
        [27.991, 99.995, 24.995],
        2.53,
        res,
        res,
        res,
        reg=0.045,
        fixture=0.004,
        tweight=tw,
        pressure=weight,
        goal=goal,
        center_weight=0.018,
        verbose=0,
    )
    if meta:
        v = quality(dict(np.load(H / "holds" / (lab + ".npz"))))
        print(
            "PEAK",
            lab,
            len(q) - len(meta["failed"]),
            len(q),
            np.round(v, 4),
            "failed",
            list(meta["failed"])[:4],
            flush=True,
        )


def jobs():
    yield ("p03_one", [40], "new40"), {}
    yield ("p03_far_bal_inner", [40, 42, 44, 46, 48], "five"), {}
    yield ("p03_one", [40, 42, 44, 46, 48], "sector"), {}
    yield ("p10_rot", range(5, 42, 2), "safe", 10), dict(goal=1.6, steps=21)
    yield ("p11_slim_bal", range(5, 42, 2), "mirror", 10, True), dict(goal=2.0)
    yield ("p10_rot", range(5, 35, 2), "main", 10), dict(goal=2.6)
    yield ("p10_rot", range(35, 42, 2), "end", 10), dict(goal=2.6)
    yield ("p10_rot", range(5, 42, 2), "stable", 10), dict(goal=1.15, res=0.22, tw=0.27)
    yield ("p03_far_bal_inner", [40, 42], "duo"), {}
    yield ("p03_one", [40, 42], "start"), {}
    yield ("p04_trio_double", [36, 38, 40], "three", 4), {}
    yield ("p04_trio_double", [30, 32, 34, 36, 38], "central", 4), {}
    yield ("p03_far_bal_outer", range(46, 77, 2), "cross2"), {}
    yield (
        ("p04_middle_bal", [3] + list(range(4, 35, 2)), "refine", 4),
        dict(goal=2.35, res=0.065),
    )
    yield ("p12_pack_bal", range(3, 22, 3), "mirror", 12, True), dict(goal=3.0)
    yield (
        ("p12_dual_bal", range(3, 22, 3), "near", 12),
        dict(goal=2.2, res=0.10, steps=25),
    )
    yield ("p12_pack_bal", range(3, 25, 3), "m8", 12, True), dict(goal=2.35)
    yield ("p12_pack_bal", range(3, 28, 3), "m9", 12, True), dict(goal=2.35)
    yield ("p12_pack_bal", range(3, 31, 3), "m10", 12, True), dict(goal=1.6)
    yield ("p12_pack7", range(33, 64, 3), "m11", 12), dict(goal=1.6)


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    cases = list(jobs())
    for idx in map(int, sys.argv[1:]):
        try:
            trial(env, p, *cases[idx][0], **cases[idx][1])
        except Exception:
            traceback.print_exc()
