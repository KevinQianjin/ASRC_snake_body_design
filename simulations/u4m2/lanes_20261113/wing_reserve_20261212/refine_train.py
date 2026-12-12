"""Continue the equilibrium search from verified solutions, with explicit peak and travel objectives."""

from packs import *
from kinematics import get, batch
from sequence import view, profile
from connect import Q
from guards import OUT


def seeds(env, src):
    if isinstance(src, int):
        j, d, q = env.plan(src)
        return src, batch([get(d, 0)], j["name"]), q
    meta = read(H / "holds" / (src + ".json"))
    j = meta["run"]
    d, q = start_from(env, j, src)
    return j, d, {k: v for k, v in q.items() if k not in meta["failed"]}


def improve(
    env,
    p,
    src,
    tag="bal",
    pressure=(1.0, 1.0, 0.5),
    low=2.535,
    res=0.055,
    steps=16,
    fixture=0.006,
    goal=4.0,
    center=0.025,
    reg=0.06,
    tw=0.095,
    ids=None,
    caps=(27.997, 99.998, 24.998),
    verbose=0,
    tilt=True,
    marks=(),
):
    j, d, q = seeds(env, src)
    if ids is not None:
        q = {k: u for k, u in q.items() if int(k[3:]) in ids}
    for k, u in marks:
        q[k] = np.array(u)
    label = ("p%02d" % src if isinstance(src, int) else src) + "_" + tag
    ref = np.array(quality(d))
    print("FIT", label, len(q), "initial", ref.round(3), flush=True)
    meta = solve_views(
        env,
        p,
        j,
        d,
        q,
        label,
        steps,
        caps,
        low,
        res,
        res,
        res,
        reg=reg,
        fixture=fixture,
        tilt=tilt,
        tweight=tw,
        verbose=verbose,
        pressure=pressure,
        center_weight=center,
        goal=goal,
    )
    if meta is None:
        return
    v = np.array(quality(dict(np.load(H / "holds" / (label + ".npz")))))
    print(
        "PEAK",
        label,
        len(q) - len(meta["failed"]),
        len(q),
        v.round(4),
        "saved",
        (ref - v).round(4),
        flush=True,
    )
    return meta


def main():
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    ap = argparse.ArgumentParser()
    ap.add_argument("labels", nargs="+")
    ap.add_argument("--pressure", type=float, nargs=3, default=[1.0, 1.0, 0.5])
    ap.add_argument("--low", type=float, default=2.535)
    ap.add_argument("--tag", default="bal")
    ap.add_argument("--steps", type=int, default=15)
    ap.add_argument("--goal", type=float, default=4.0)
    ap.add_argument("--res", type=float, default=0.054)
    ap.add_argument("--fixture", type=float, default=0.008)
    ap.add_argument("--center", type=float, default=0.025)
    ap.add_argument("--reg", type=float, default=0.06)
    ap.add_argument("--tw", type=float, default=0.095)
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    for label in a.labels:
        try:
            improve(
                env,
                p,
                int(label) if label.isdigit() else label,
                **{k: v for k, v in vars(a).items() if k != "labels"},
            )
        except Exception:
            traceback.print_exc()


if __name__ == "__main__":
    main()
