"""Choose a stationary exterior support before validation, within the 1084 mm limit."""

import numpy as np
import sys
from common import J, scene
from place_routes import FAILURES
from port_study import NativeClearance
from rod_catalog import FixedWinch, HEAD_COM_MM, InspectionPlant
from retrieval import candidate, rankfeed


def balance(w, ports, name):
    data = dict(np.load(J / "proposals" / (name + ".npz")))
    g = ports[str(data["port"])]
    b = data["base"]
    axis = b[:, 0]
    x = data["root"][0]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    q = candidate(
        plant, FixedWinch(plant), g, b, x, data["z"][-1], data["tension"][-1], data["depth"][-1]
    )
    best = None
    for L in range(1020, 200, -20):
        s = x - L * axis
        if s @ g.normal <= g.x + 5:
            continue
        guard = NativeClearance(g, axis, s)
        try:
            ok, pair, why = rankfeed(w, guard, q)
            if not ok:
                continue
            clearance = min(
                guard.rear_gap(w, x + h * axis)
                for h in np.linspace(data["depth"].min(), data["depth"].max(), 65)
            )
        except FAILURES:
            continue
        print(name, L, clearance)
        if best is None or clearance > best[0]:
            best = clearance, L
        if clearance > 20.0:
            break
    if not best:
        raise ValueError("No support")
    print(name, "chosen", best)
    data["support"] = x - best[1] * axis
    np.savez_compressed(J / "proposals" / (name + "_s.npz"), **data)


if __name__ == "__main__":
    w, ports, ts = scene()
    for name in sys.argv[1:]:
        balance(w, ports, name)
