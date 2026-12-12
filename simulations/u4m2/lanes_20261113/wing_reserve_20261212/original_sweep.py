"""Recheck against the original CAD library. Split translations without modifying motion."""

from pathlib import Path
import numpy as np
import sys, os
from cast import bridge as raw, dbl
import mission
from guards import H
import shutil, json

splits = []


def basic(G, s, t, depth=0):
    code, gap = raw(G, s, t)
    if not code:
        return code, gap
    if depth == 12:
        return code, gap
    if np.max(abs(s[2] - t[2])) > 1.0e-9:
        return code, gap
    splits.append([depth, int(code), float(np.linalg.norm(t[0][-1] - s[0][-1]))])
    print("SUBDIVIDE", splits[-1], flush=True)
    m = [dbl((u + v) * 0.5) for u, v in zip(s, t)]
    a, A = basic(G, s, m, depth + 1)
    if a:
        return a, A
    b, B = basic(G, m, t, depth + 1)
    return b, np.minimum(A, B)


def rerun(root, target):
    target.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(root / "sweeps.json", target / "sweeps.json")
    mission.bridge = basic
    mission.compile_plan(target, root / "states")
    (target / "splits.json").write_text(json.dumps(splits))


if __name__ == "__main__":
    rerun(Path(sys.argv[1]), Path(sys.argv[2]))
