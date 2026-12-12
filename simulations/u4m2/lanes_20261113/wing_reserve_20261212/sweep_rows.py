"""Seed additional right-roof views by moving or reflecting loaded shapes."""

from train_stations import *
from refit_loads import flip


def roof_seed(env, label, ids, mirror=False):
    j = int(label[:2]) if label.isdigit() else int(label[1:3])
    d, q = start_from(env, j, label if not label.isdigit() else None)
    if mirror:
        d = flip(d)
    t = env.t
    center = lambda k: np.array(t[k]["center_mm"])
    R = np.diag([1.0, 1.0, -1.0]) if mirror else np.eye(3)
    views = {}
    for u in ids:
        k = "A2-%03d" % u
        t0 = center(k)
        p = min(q, key=lambda v: np.linalg.norm(R @ center(v) - t0))
        views[k] = np.r_[t0 + R @ (q[p][:3] - center(p)), q[p][3] * R[2, 2]]
    return d, views


def map_views(env, label):
    for mirror in [False, True]:
        d, q = roof_seed(env, label, list(range(3, 64, 3)), mirror)
        a = shapes(env.g, d)[0]
        result, checks = verify(env, d, q)
        print(
            label,
            "mirrored",
            mirror,
            "passed",
            [int(k[3:]) for k in q if k not in result],
        )
        from guards import distances

        print(
            "probe",
            [
                round(float(distances(env.G, np.vstack([p[0][1:], p[1]]))[1]), 1)
                for p in [qs(a, r) for r in q.values()]
            ],
        )
        print(
            "arm",
            [
                round(float(distances(env.G, np.vstack([p[0][1:], p[1]]))[0]), 1)
                for p in [qs(a, r) for r in q.values()]
            ],
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--map", action="store_true")
    ap.add_argument("--mirror", action="store_true")
    ap.add_argument("--tag", default="area")
    ap.add_argument("--view", nargs="+", type=int)
    ap.add_argument("--steps", type=int, default=15)
    ap.add_argument("--caps", nargs=3, type=float, default=[27.90, 99.80, 24.90])
    ap.add_argument("--gaps", nargs=3, type=float, default=[0.12, 0.12, 0.12])
    ap.add_argument("--lock", action="store_true")
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--tw", type=float, default=0.4)
    ap.add_argument("--shift", type=float, default=0.03)
    a = ap.parse_args()
    env = Scene()
    if a.map:
        return map_views(env, a.name)
    plant = InspectionPlant(HEAD_COM_MM)
    d, q = roof_seed(env, a.name, a.view, a.mirror)
    solve_views(
        env,
        plant,
        12,
        d,
        q,
        "p12_" + a.tag,
        a.steps,
        a.caps,
        2.58,
        *a.gaps,
        reg=0.2,
        fixture=a.shift,
        tweight=a.tw,
        tilt=not a.fix,
        remodel=not a.lock,
    )


if __name__ == "__main__":
    main()
