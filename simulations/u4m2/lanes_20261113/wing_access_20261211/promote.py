"""Reconstruct fully loaded candidates previously found only by the fast placement screen."""

import json
import numpy as np
import sys
from common import J, ev, inject, new_model, scene
from active_motion import Rejected
from collections import Counter
from place_routes import FAILURES
from port_study import NativeClearance, save
from rod_catalog import FixedWinch, HEAD_COM_MM, InspectionPlant, equilibrium


def run():
    w, ports, t = scene()
    bank = dict(np.load(J / "search_bank.npz"))
    plant = InspectionPlant(HEAD_COM_MM)
    for target in sys.argv[1:]:
        accepted = []
        flags = Counter()
        for row in json.loads((J / "dense" / (target + ".json")).read_text()):
            g = ports[row["port"]]
            for ix, d in enumerate(row["static_candidates"]):
                b = np.array(d["base"])
                x = np.array(d["root"])
                j = d["index"]
                plant.orient(b)
                z = bank["z"][j]
                f = bank["tension"][j]
                cmd = FixedWinch(plant).drive.inverse(z, f.reshape(3, 4))
                exact, why = equilibrium(plant, z, cmd)
                if exact is None:
                    flags[why] += 1
                    continue
                try:
                    guard = NativeClearance(g, b[:, 0], x - 1020 * b[:, 0])
                    key, s = inject(new_model(guard), b, exact["z"], exact["rest"], exact["stiffness"])
                    ns = x + s.nodes @ b.T
                    F = b @ s.frames[-1]
                    margins = guard.static(w, ns, F)
                    coil = ev(w, g, t[target], ns, F)
                    if min(margins) < 5.32:
                        raise Rejected("reserve")
                except FAILURES as err:
                    flags[str(err)] += 1
                    continue
                name = target + "_audit" + str(ix)
                np.savez_compressed(
                    J / "holds" / (name + ".npz"), **exact, base=b, root=x, port=g.label, id=target
                )
                accepted.append(
                    dict(
                        id=target,
                        name=name,
                        port=g.label,
                        source=d["source"],
                        gaps_mm=list(margins),
                        coil_mm=coil.tolist(),
                        m6_deg=float(s.bend[-1]),
                        result="loaded",
                    )
                )
        print(target, len(accepted), dict(flags))
        for d in accepted:
            save(J / "refit" / (d["name"] + ".json"), d)


if __name__ == "__main__":
    run()
