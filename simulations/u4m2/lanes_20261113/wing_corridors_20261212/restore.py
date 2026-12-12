"""Restore the 127 previous route records and the unresolved loaded holds."""

import sys
from pathlib import Path
import numpy as np

N = Path(__file__).resolve().parent
R = N / "results"
D = N.parent / "wing_steering_20261212"
sys.path.insert(0, str(D))
import setup_study as parent
from setup_study import J, unpack, digest, read_gz, scene as scene, save as save, P as P


def baseline():
    prior = parent.baseline()
    for item in read_gz(D / "results/receipts.json.gz"):
        trace = item["trace"]
        assert trace["target_id"] not in prior and digest(trace) == item["trace_sha256"]
        prior[trace["target_id"]] = trace
    assert len(prior) == 127
    return prior


def setup():
    from prepare import prepare

    prepare(J)
    R.mkdir(exist_ok=True)
    for i, trace in baseline().items():
        if "support_mm" in trace:
            np.savez_compressed(J / "proposals" / f"base_{i}.npz", **unpack(trace))
    for name, v in read_gz(D / "results/open_states.json.gz").items():
        np.savez_compressed(
            J / "holds" / (name + ".npz"),
            z=v["z"],
            tension=v["forces_N"],
            base=v["base"],
            root=v["root"],
            rest=v["rest_mm"],
            port=v["port"],
            id=v["id"],
        )
    print(
        "Loaded",
        len(list((J / "proposals").glob("base*"))),
        "base paths. Holds:",
        [x.stem for x in (J / "holds").glob("*.npz")],
    )


if __name__ == "__main__":
    setup()
