"""Refit a neighbouring route while preserving its clear local camera window."""

from restore import J, scene, save, np
from fit_window import fixture, InspectionPlant, HEAD_COM_MM, FAILURES, local
from posture import focus, load_constraints
from unittest.mock import patch
from scipy.spatial.transform import Rotation
import argparse, free_pose


def solve(w, g, t, plant, key, src, rot, tag):
    d = dict(np.load(J / "proposals" / (src + ".npz")))
    b = d["base"]
    plant.orient(b)
    z = d["z"][0]
    H, _, F = local(plant, z, g)
    Q = Rotation.from_euler("y", rot, degrees=True).as_matrix()
    ref = Q @ b @ F
    c = np.array(t[key]["center_mm"])
    goal = c + Q @ (d["root"][0] + b @ H[49] - t[str(d["id"])]["center_mm"])
    seed = dict(z=z, tension=d["tension"][0], root_frame=Q @ b)
    name = f"{key}_{tag}_{src}_{rot:g}"

    def anchor(w, g, t, F, h):
        fx = focus(w, g, t, F, h)

        def loss(R, x):
            shift = x - goal
            angles = 100.0 * (R - ref).ravel()
            v = np.r_[shift * 0.60, angles * 0.36]
            return np.r_[fx(R, x), v, -v]

        return loss

    try:
        with (
            patch.object(free_pose, "vision", anchor),
            patch.object(free_pose, "shaft", fixture),
            patch.object(free_pose, "constraints", load_constraints),
        ):
            result = free_pose.solve_free(
                w, g, t[key], plant, seed, dict(frame=ref, head_mm=goal), name, rate=1.0, limit=10
            )
            return result["result"] == "loaded"
    except FAILURES as e:
        save(J / "free" / (name + ".json"), dict(id=key, name=name, port=g.label, result=str(e)))
        print(name, e)
    return False


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("pairs", nargs="+")
    p.add_argument("--tag", default="lock")
    p.add_argument("--rotations", nargs="+", type=float, default=[0, -4, 4])
    args = p.parse_args()
    w, gs, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    for pair in args.pairs:
        goal, src = pair.split("=")
        for rot in args.rotations:
            if solve(w, gs["oval"], t, plant, goal, src, rot, args.tag):
                break
