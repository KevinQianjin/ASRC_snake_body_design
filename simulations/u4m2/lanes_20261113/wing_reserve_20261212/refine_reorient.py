"""Search complementary poses with the same loaded shaft orientation as a neighboring station."""

from packs import *
from pathcheck import *
from train_stations import rec, change
from refit_loads import flip
from guards import distances


def reorient(plant, d, q, goal, root=None):
    # Choose yaw about gravity so the remaining orientation change is minimal.
    B = d["base"]
    rel = goal @ B.T
    dy = np.arctan2(rel[0, 2] - rel[2, 0], rel[0, 0] + rel[2, 2])
    a = yaw(np.rad2deg(dy))
    old = d["root"][0]
    x = a @ old if root is None else root
    z = d["z"][0]
    f = d["tension"][0]
    v = Rotation.from_matrix(goal @ (a @ B).T).as_rotvec()
    steps = max(1, int(np.ceil(np.linalg.norm(v) / 0.055)))
    for i in range(steps):
        b = Rotation.from_rotvec(i * v / steps).as_matrix() @ a @ B
        p, bends, dp, da, Hess, D = diff(plant, z, f, b, old, None, True)
        bb = Rotation.from_rotvec((i + 1) * v / steps).as_matrix() @ a @ B
        plant.orient(bb)
        z = correct(plant, z + D[:, 12:] @ (v * 100 / steps), f, Hess)
        if z is None:
            raise RuntimeError("Lost the seed branch")
    p = rec(plant, z, goal, x)[0]
    t0 = rec(plant, d["z"][0], B, old)[0]
    qq = {}
    for k, u in q.items():
        qnew = u.copy()
        qnew[3] = (u[3] - dy + np.pi) % (np.pi * 2) - np.pi
        qnew[:3] = u[:3] + off(u) @ t0[49] - off(qnew) @ p[49]
        qq[k] = qnew
    return dict(d, z=z[None], base=goal, root=x[None]), qq


def make(
    env,
    p,
    template,
    src,
    j,
    tag,
    ids,
    mirror=False,
    res=0.16,
    reg=0.075,
    tilt=False,
    steps=19,
):
    s, q, m, d = load_pass(env, template)
    if j >= 12:
        old, qq = roof_seed(env, src, ids, mirror)
    else:
        old, qq = row_seed(env, src, ids, mirror)
    x, q = reorient(p, old, qq, d["base"], d["root"][0])
    return solve_views(
        env,
        p,
        j,
        x,
        q,
        "p%02d_" % j + tag,
        steps,
        [27.93, 99.925, 24.91],
        2.56,
        res,
        res,
        res,
        reg=reg,
        fixture=0.012,
        tweight=0.16,
        tilt=tilt,
    )


def candidates():
    return [
        ("p04_middle_e1", "p04_trio", 4, "extra", [36, 38, 40]),
        ("p04_middle_e1", "p04_trio", 4, "last", [36, 38], False, 0.05),
        ("p04_middle_e1", "p04_trio", 4, "one", [40], False, 0.05),
        ("p03_far_e1", "p04_trio", 3, "side", [40, 38, 36], True, 0.075),
        ("p03_far_e1", "p03_far", 3, "one", [40], False, 0.05),
        ("p12_pack_e1", "p12_pack5", 12, "head", [33, 36, 39], False, 0.1),
        ("p12_pack_e1", "p12_pack5", 12, "end", [33], False, 0.05),
        ("p12_pack_e1", "p12_pack5", 12, "head2", [36, 39], False, 0.05),
        ("p12_dual_e1", "p12_pack3", 12, "next", [24, 27, 30], False, 0.05),
        ("p12_dual_e1", "p12_pack3", 12, "next2", [24, 27], False, 0.05),
    ]


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for i in map(int, sys.argv[1:]):
        try:
            make(env, p, *candidates()[i])
        except Exception:
            traceback.print_exc()
