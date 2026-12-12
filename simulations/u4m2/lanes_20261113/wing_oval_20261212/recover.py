"""Reconstruct selected archived leads with a fresh full-gravity fixed winch solve."""

from cast import (
    scene,
    J,
    np,
    Geometry,
    standard,
    make_shapes,
    quick,
    optical_test,
    feed,
    bridge,
    save_cast,
)
from limits import limit
from rod_catalog import InspectionPlant, HEAD_COM_MM, FixedWinch, equilibrium
from active_motion import head_nonlocal_gap
from place_routes import FAILURES
import sys


def recover(ids):
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    with limit(np.inf, True):
        for k in ids:
            if any((J / "holds").glob(k + "*.npz")):
                continue
            choices = sorted(
                (J / "leads").glob(k + "*.npz"), key=lambda v: (-int(v.stem.split("_")[-1]), v.stem)
            )
            for file in choices:
                a = dict(np.load(file))
                if a["base"][1, 0] <= 0.01:
                    continue
                plant.orient(a["base"])
                try:
                    cmd = FixedWinch(plant).drive.inverse(a["z"], a["tension"].reshape(3, 4))
                    res, why = equilibrium(plant, a["z"], cmd)
                except FAILURES:
                    continue
                if (
                    res is None
                    or res["residual"] > 2e-7
                    or head_nonlocal_gap(res["nodes"], res["frames"][-1]) < 0.0
                ):
                    continue
                q = dict(**res, id=k, port="oval", base=a["base"], root=a["root"])
                s = make_shapes(g, standard(q))[0]
                coil = optical_test(w, g, t[k], s)
                if coil is None or not quick(G, s):
                    continue
                name = file.stem + "_fresh"
                np.savez_compressed(J / "holds" / (name + ".npz"), **q)
                dst = feed(s)
                if dst and not bridge(G, s, dst)[0]:
                    save_cast(J / "casts", k, name, 0, np.zeros(3), coil, "axial", None)
                    print(name, "straight")
                else:
                    print(name, "accepted hold")
                break
            else:
                print(k, "no native fit")


if __name__ == "__main__":
    recover(sys.argv[1:])
