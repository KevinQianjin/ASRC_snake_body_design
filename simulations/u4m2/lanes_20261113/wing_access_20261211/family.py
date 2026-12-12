"""Recheck transfers, sharing only exact same-gravity equilibrium subproblems."""

import numpy as np
import sys
import traceback
from common import J, scene
from active_motion import Rejected
from certify import certify, write_verified
from place_routes import FAILURES
from port_study import NativeClearance, save
from rod_catalog import FixedWinch, HEAD_COM_MM, InspectionPlant
from independent_family import Families
from retrieval import candidate


def support(w, ports, file):
    data = dict(np.load(file))
    g = ports[str(data["port"])]
    b = data["base"]
    axis = b[:, 0]
    x = data["root"][0]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    q = candidate(
        plant, FixedWinch(plant), g, b, x, data["z"][-1], data["tension"][-1], data["depth"][-1]
    )
    n = q["points"][:50]
    h = q["points"][50:58]
    travel = max(
        1.0, (g.x + 30.0 - min((n @ g.normal).min() - 31.5, (h @ g.normal).min())) / (-axis @ g.normal)
    )
    least = max(200, int(np.ceil(travel - data["depth"][-1] + 2.0)))
    samples = np.linspace(data["depth"].min(), data["depth"].max(), 45)
    best = None
    for L in np.unique(np.r_[880.0, np.arange(least, 1040.0, 10.0)]):
        if L + data["depth"].max() > 1084:
            continue
        s = x - L * axis
        if s @ g.normal <= g.x + 5:
            continue
        guard = NativeClearance(g, axis, s)
        try:
            v = 100.0
            for h in samples:
                v = min(v, guard.rear_gap(w, x + h * axis))
                if best is not None and v < best[0]:
                    break
        except FAILURES:
            continue
        if best is None or v > best[0]:
            best = v, L
        if v >= 13:
            break
    if best is None:
        raise Rejected("support_length")
    data["support"] = x - best[1] * axis
    print("selected", file.name, best)
    out = file.with_name(file.stem + "_t.npz")
    np.savez_compressed(out, **data)
    return out


def run(paths):
    w, ports, t = scene()
    models = {}
    cache = Families()
    for file in paths:
        label = file.stem + "_t"
        if list((J / "verified").glob(label[:6] + "*.json")):
            continue
        if (J / "failures" / (label + ".json")).exists():
            continue
        try:
            f = support(w, ports, file)
            item = certify(w, ports, t, f, models=models)
            write_verified(w, ports, item, label, cache)
        except (AssertionError, *FAILURES) as exc:
            traceback.print_exc()
            save(
                J / "failures" / (label + ".json"),
                dict(name=label, reason=type(exc).__name__ + " " + str(exc)),
            )


if __name__ == "__main__":
    paths = []
    for pattern in sys.argv[1:]:
        paths.extend(sorted((J / "proposals").glob(pattern + ".npz")))
    run(paths)
