"""Sample equilibria between real winch commands. Each path begins at acquisition."""

from bay import scene, np, J, read, save
from common import new_model, inject
from limits import limit
from active_motion import Rejected
from place_routes import FAILURES
from scipy.spatial.transform import Rotation
import argparse

DIR = J / "profiles"


def reflected(p):
    M = np.diag([1.0, 1.0, -1.0])
    q = {**p}
    q["base"] = M @ p["base"] @ M
    q["root"] = p["root"] @ M
    q["z"] = (p["z"].reshape(-1, 4) * [-1.0, 1.0, -1.0, 1.0]).reshape(p["z"].shape)
    for k in ["rest", "tension"]:
        q[k] = p[k].reshape(-1, 3, 4)[:, :, [0, 3, 2, 1]].reshape(p[k].shape)
    return q


def prepare(p, name, step, mirror=False):
    dest = DIR / (name + ("_mirror" if mirror else "") + ".npz")
    if dest.exists():
        return
    if mirror:
        p = reflected(p)
    m = new_model()
    b = p["base"]
    m.plant.orient(b)
    ks = []
    out = []
    rest = p["rest"].reshape(-1, 3, 4)
    for j, z in enumerate(p["z"]):
        f = m.winch.drive.force(z, rest[j] / 1000.0)
        np.testing.assert_allclose(f.ravel(), p["tension"][j].ravel(), atol=1.0e-6, rtol=0)
        stiffness = m.winch.drive.stability(z, rest[j] / 1000.0, f)
        ix, s = inject(m, b, z, rest[j], stiffness)
        ks.append(ix)

    def pose(j, u):
        key, s = m.get(ks[j], ks[min(j + 1, len(ks) - 1)], u)
        x = (1 - u) * p["root"][j] + u * p["root"][min(j + 1, len(ks) - 1)]
        return dict(
            root=x,
            z=s.z,
            rest=s.rest,
            tension=s.force,
            nodes=s.nodes,
            frames=s.frames,
            bend=s.bend,
            stiffness=m.check_tangent(key, s),
            residual=s.residual,
            self_gap=s.self_gap,
            geometry_margin=s.geometry_margin,
            ix=j + u,
        )

    def segment(j, a, c, u, v, depth):
        dr = b.T @ (a["root"] - c["root"])
        angle = Rotation.from_matrix(a["frames"][-1].T @ c["frames"][-1]).magnitude()
        motion = np.linalg.norm(a["nodes"] - c["nodes"] + dr, axis=1)
        length = max(motion.max(), motion[-1] + 70.0 * angle)
        if length <= step and depth >= 1:
            out.append(c)
            return
        if depth >= 9:
            raise Rejected("jump_in_rod_solution")
        h = (u + v) / 2
        mid = pose(j, h)
        segment(j, a, mid, u, h, depth + 1)
        segment(j, mid, c, h, v, depth + 1)

    out.append(pose(0, 0.0))
    for j in range(len(ks) - 1):
        segment(j, out[-1], pose(j, 1.0), 0, 1, 0)
        print(name, j, len(out), flush=True)
    np.savez_compressed(dest, base=b, id=p["id"], **{k: np.asarray([e[k] for e in out]) for k in out[0]})
    print("Profile", dest.name, len(out), float(min(e["stiffness"] for e in out)))


def main():
    DIR.mkdir(exist_ok=True)
    a = argparse.ArgumentParser()
    a.add_argument("--step", type=float, default=6.0)
    a.add_argument("--both", action="store_true")
    a.add_argument("keys", nargs="+")
    opts = a.parse_args()
    with limit(np.inf, True):
        for k in opts.keys:
            for f in sorted((J / "proposals").glob(k + "*.npz")):
                for mirror in range(1 + int(opts.both)):
                    try:
                        prepare(dict(np.load(f)), f.stem, opts.step, mirror)
                    except (AssertionError, *FAILURES) as e:
                        print(f.stem, mirror, repr(e))
                        save(J / "logs" / (f.stem + f"_profile_m{mirror}.json"), dict(error=repr(e)))


if __name__ == "__main__":
    main()
