"""Restore the December 11 independent receipts without re-running its searches."""

from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
P = HERE.parent / "wing_access_20261211"
R = HERE / "results"
sys.path.insert(0, str(P))
from common import J, scene as scene, prior
from port_study import read_gz, digest, save as save


def baseline():
    routes = prior()
    for row in read_gz(P / "results/receipts.json.gz"):
        r = row["trace"]
        assert digest(r) == row["trace_sha256"]
        assert r["target_id"] not in routes
        routes[r["target_id"]] = r
    assert len(routes) == 114
    return routes


def unpack(r):
    knots = [edge["knots"][-1] for edge in [r["entry"], *r["steering"]]][::-1]
    root = np.array([k["root_mm"] for k in knots])
    b = np.array(r["root_frame"])
    return dict(
        id=r["target_id"],
        port=r["entry_label"],
        base=b,
        support=np.asarray(r["support_mm"]),
        root=root,
        depth=(root - root[0]) @ b[:, 0],
        z=np.array([k["z"] for k in knots]),
        tension=np.array([k["tensions_N"] for k in knots]),
        rest=np.array([k["commands_mm"] for k in knots]),
    )


def prepare():
    from prepare import prepare as extract

    extract(J)
    for i, r in baseline().items():
        if "support_mm" not in r:
            continue
        np.savez_compressed(J / "proposals" / ("base_" + i + ".npz"), **unpack(r))
    for name, d in read_gz(P / "results/open_states.json.gz").items():
        np.savez_compressed(
            J / "holds" / (name + ".npz"),
            z=d["z"],
            tension=d["forces_N"],
            base=d["base"],
            root=d["root"],
            rest=d["rest_mm"],
            port=d["port"],
            id=d["id"],
        )
    print("Restored 114 routes and", len(list((J / "holds").glob("*.npz"))), "open states")


if __name__ == "__main__":
    prepare()
