"""Check same-handed and laterally reflected paths along the lower strip."""

import numpy as np
import sys
from common import J, scene
from borrow import check_windows
from mirror import reflect

if __name__ == "__main__":
    w, ports, t = scene()
    name = sys.argv[1]
    path = dict(np.load(J / "proposals" / (name + ".npz")))
    src = t[str(path["id"])]
    q = reflect(path)
    dy = [0.0, 0.0, 2.0 * src["center_mm"][2]]
    q["root"] += dy
    q["support"] += dy
    np.savez_compressed(J / "proposals" / (name + "_mirror.npz"), **q)
    for i in sorted(
        [i for i, r in t.items() if r["area"] == 1 and r["center_mm"][1] < -310.0],
        key=lambda i: (abs(t[i]["center_mm"][1] - src["center_mm"][1]) > 10.0, i),
    ):
        for key in [name, name + "_mirror"]:
            if i == src["id"] and key == name:
                continue
            check_windows(w, ports["oval"], t[i], key, 9, -1, 2)
