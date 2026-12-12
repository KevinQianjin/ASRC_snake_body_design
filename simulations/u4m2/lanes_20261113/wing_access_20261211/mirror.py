"""Reflect a proposal about world Z and relabel the lateral tendon pair on each bundle."""

import numpy as np
import sys
from common import J, scene


def reflect(path):
    q = dict(path)
    S = np.diag([1.0, 1.0, -1.0])
    q["base"] = S @ path["base"] @ S
    q["root"] = path["root"] @ S
    q["support"] = path["support"] @ S
    q["z"] = (path["z"].reshape(-1, 4) * [-1.0, 1.0, -1.0, 1.0]).reshape(path["z"].shape)
    for k in ["rest", "tension"]:
        q[k] = path[k].reshape(-1, 4)[:, [0, 3, 2, 1]].reshape(path[k].shape)
    return q


if __name__ == "__main__":
    w, ports, t = scene()
    for name in sys.argv[1:]:
        path = dict(np.load(J / "proposals" / (name + ".npz")))
        q = reflect(path)
        dy = [0.0, 0.0, 2.0 * t[str(path["id"])]["center_mm"][2]]
        q["root"] += dy
        q["support"] += dy
        np.savez_compressed(J / "proposals" / (name + "_mirror.npz"), **q)
