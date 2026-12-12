"""Screen fixed support locations across carriage motion before fine validation.

The existing tube clearance bound can be close to 5 mm even where the
shaft itself has clearance. Rank setups by the same guard at actual motion
boundaries and their dyadic subintervals. Never replace the original guard.
"""

from setup_study import np, scene, J, save
from retrieval import InspectionPlant, HEAD_COM_MM, NativeClearance, FAILURES, local
from functools import lru_cache
from types import SimpleNamespace
import argparse


def choose(w, ports, name):
    d = dict(np.load(J / "proposals" / (name + ".npz")))
    g = ports[str(d["port"])]
    a = d["base"][:, 0]
    x = d["root"][0]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(d["base"])
    shape = local(plant, d["z"][-1], g)[0] @ d["base"].T + d["root"][-1]
    nearest = min(min(shape[:50] @ g.normal) - 31.5, min(shape[50:58] @ g.normal))
    travel = max(1.0, (g.x + 30.0 - nearest) / (-a @ g.normal))
    least = int(np.ceil(travel - d["depth"][-1] + 1.0))
    print("Minimum", least)
    assert np.max(abs(d["depth"] - (d["root"] - x) @ a)) < 1.0e-6
    # Avoid rescanning the full mesh for the same AABB on every query.
    proxy = SimpleNamespace(
        vertices=np.array([w.vertices.min(axis=0), w.vertices.max(axis=0)]), point_gap=w.point_gap
    )
    selected = []
    for L in range(least, int(1084.0 - max(d["depth"])), 2):
        support = x - L * a
        if support @ g.normal <= g.x + 5.0:
            continue
        guard = NativeClearance(g, a, support)

        @lru_cache(maxsize=None)
        def at(q):
            return guard.rear_gap(proxy, x + q * a)

        def score(lo, hi, depth):
            mid = (lo + hi) * 0.5
            val = min(at(lo), at(hi), at(mid)) - abs(hi - lo) * 0.5
            if (depth >= 2 and val > 5.025) or depth == 8:
                return val
            return min(score(lo, mid, depth + 1), score(mid, hi, depth + 1))

        try:
            margins = [score(lo, hi, 0) for lo, hi in zip(d["depth"], d["depth"][1:])]
            selected.append((float(min(margins)), L))
        except FAILURES:
            continue
        if selected[-1][0] > 5.8:
            break
        if len(selected) > 25 and max(selected)[0] > 5.001:
            break
    best, length = max(selected)
    print("ranked", sorted(selected, reverse=True)[:5])
    d["support"] = x - length * a
    label = name + "_rail"
    np.savez_compressed(J / "proposals" / (label + ".npz"), **d)
    save(
        J / "rails" / (label + ".json"),
        dict(
            id=str(d["id"]),
            minimum_length_mm=least,
            candidates=selected,
            selected_mm=length,
            bound_mm=best,
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="+")
    a = p.parse_args()
    w, ports, t = scene()
    for name in a.names:
        choose(w, ports, name)
