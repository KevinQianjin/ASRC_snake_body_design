"""Use exactly the audit clock for every accepted motion edge, including the moving rear support."""

import numpy as np
from bay import read
from pathlib import Path
from cast import standard, feed
from connect import Q, qs
from audit_caps import OUT, L, locked_shapes
from fast_port import distance
from shots import load_profile


def estimate(job, d=None):
    e = job["entry"]
    if d is None:
        f = OUT / "states" / (e["source"] + ".npz")
        if f.exists():
            d = standard(dict(np.load(f)))
        else:
            d = load_profile(e["source"])
    from types import SimpleNamespace

    g = SimpleNamespace(probe=SimpleNamespace(height=24.0, width=32.0, span=np.array([24.0, 32.0])))
    sh = locked_shapes(g, d)
    a = qs(sh[0], Q(e))
    if e["mode"] == "fixture":
        base = distance(a, e["q"]) / 30
    else:
        if "port_q" in e:
            base = np.linalg.norm(e["port_q"][-1][:3]) / 30
        else:
            base = np.linalg.norm(feed(sh[-1])[0][1] - sh[-1][0][1]) / 30
        for i in range(1, len(sh)):
            base += max(
                np.linalg.norm(sh[i][0][:2] - sh[i - 1][0][:2], axis=1).max() / 30,
                np.max(abs(d["rest"][i] - d["rest"][i - 1])) / 12,
                0.001,
            )
    traverse = distance(sh[0], [i["q"] for i in job["path"]]) / 30
    dwell = 11.5 * sum("id" in v for v in job["path"])
    return np.array([2 * base, traverse, dwell])


if __name__ == "__main__":
    import sys

    for case in sys.argv[1:]:
        jobs = read(Path(case) / "sweeps.json")
        x = []
        for j in jobs:
            q = estimate(j)
            x.append(q)
            print(j["name"], q.round(1), round(sum(q), 2))
        print("totals", np.sum(x, axis=0), np.sum(x))
