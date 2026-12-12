"""Transfer solved lower-skin shapes without transferring any accepted credit."""

from train_stations import *
from refit_loads import flip


def transfer(env, d0, src, dst, transform, rotation, mirror):
    # Express the loaded pose at each seed in its destination tank coordinates,
    # then use local offsets from the nearest matching fastener.
    d = flip(d0) if mirror else d0
    ctr = lambda k: np.array(env.t[k]["center_mm"])
    pose = {}
    F = np.diag([1.0, 1.0, -1.0]) if mirror else np.eye(3)
    A = yaw(rotation)
    for k, ref in dst.items():
        target = ctr(k)

        def cost(u):
            dist = target - (transform + A @ F @ ctr(u))
            return np.linalg.norm(dist * [5.0, 1.0, 1.0])

        u = min(src, key=cost)
        q = src[u]
        y = np.deg2rad(rotation) + (-q[3] if mirror else q[3])
        y = (y - ref[3] + np.pi) % (2 * np.pi) - np.pi + ref[3]
        pose[k] = np.r_[target + A @ F @ (q[:3] - ctr(u)), y]
    return d, pose


def lower(env, j, source):
    d, q = start_from(env, 11, source)
    _, _, targets = env.plan(j)
    if j == 4:
        return transfer(env, d, q, targets, np.r_[-8.0, 0.0, -18.0], 180, False)
    if j == 3:
        return transfer(env, d, q, targets, np.r_[-11.0, 0.0, -5.0], 180, True)
    if j == 10:
        return transfer(env, d, q, targets, np.r_[4.0, 0.0, -18.0], 0, True)
    if j == 11:
        return d, q
    raise KeyError(j)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", type=int)
    ap.add_argument("--src", default="p11_slim")
    ap.add_argument("--tag", default="cross")
    ap.add_argument("--steps", type=int, default=18)
    ap.add_argument("--gaps", nargs=3, type=float, default=[0.09, 0.09, 0.09])
    ap.add_argument("--caps", nargs=3, type=float, default=[27.92, 99.92, 24.92])
    ap.add_argument("--pick", nargs="+", type=int)
    ap.add_argument("--lock", action="store_true")
    a = ap.parse_args()
    env = Scene()
    plant = InspectionPlant(HEAD_COM_MM)
    for j in a.runs:
        try:
            d, q = lower(env, j, a.src)
            if a.pick:
                q = {k: v for k, v in q.items() if int(k[-3:]) in a.pick}
            solve_views(
                env,
                plant,
                j,
                d,
                q,
                f"p{j:02}_{a.tag}",
                a.steps,
                a.caps,
                2.55,
                *a.gaps,
                reg=0.12,
                fixture=0.02,
                tweight=0.20,
                remodel=not a.lock,
            )
        except Exception:
            traceback.print_exc()


if __name__ == "__main__":
    main()
