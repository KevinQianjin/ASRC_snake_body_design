"""Attempt differential retrieval, entry and an independent replay for screening leads."""

import json
import numpy as np
import sys
from common import J, scene
from place_routes import FAILURES
from port_study import save
from retrieval import walk
from certify import certify, write_verified
from balance_support import balance
import traceback


def process(w, ports, t, i, g, label, base, root, init, step, retreat, refresh, rebalance=False):
    try:
        out = walk(w, g, t[i], base, root, init, label, base_step=step, retreat=retreat, refresh=refresh)
        if out["status"] != "proposal":
            return False
        if rebalance:
            balance(w, ports, label)
            label += "_s"
        item = certify(w, ports, t, J / "proposals" / (label + ".npz"))
        write_verified(w, ports, item, label)
        return True
    except (AssertionError, *FAILURES) as e:
        traceback.print_exc()
        save(
            J / "failures" / (label + ".json"), dict(name=label, reason=type(e).__name__ + " " + str(e))
        )
        return False


if __name__ == "__main__":
    w, ports, t = scene()
    bank = dict(np.load(J / "search_bank.npz"))
    for i in sys.argv[1:] or ["A2-008", "A2-005", "A2-006"]:
        for row in json.loads((J / "screens" / (i + ".json")).read_text()):
            leads = row["static_candidates"]
            for j in sorted(range(len(leads)), key=lambda k: ("reflect" in leads[k]["source"], k)):
                e = leads[j]
                ix = e["index"]
                state = {k: bank[k][ix] for k in ("z", "tension")}
                if process(
                    w,
                    ports,
                    t,
                    i,
                    ports[row["port"]],
                    i + "_window" + str(j),
                    np.asarray(e["base"]),
                    np.asarray(e["root"]),
                    state,
                    1.7,
                    6.0,
                    1,
                ):
                    break
