"""Re-equilibrate intermediate commands and recheck swept motion in both directions."""

from pathlib import Path
from guards import Scene, H, OUT, read
from bay import read_gz
from sequence import csvout, profile
from kinematics import get, shape, check, equilibrium
from rod_catalog import InspectionPlant, HEAD_COM_MM
from audit import ROPE
from cast import bridge
import numpy as np, sys, argparse, traceback
from itertools import pairwise


def transitions(run):
    unique = {}
    for n, e in enumerate(run["stages"]):
        i, j = [e[u]["state_ix"] for u in ("a", "b")]
        if i == j:
            continue
        p, q = e["state_transform"]
        if i > j:
            i, j, p, q = j, i, q, p
        key = (i, j, tuple(p), tuple(q))
        unique.setdefault(key, []).append(n)
    return unique


def verify_piece(plant, G, a, b, n=2, diagnostics=False, caps=(28.0, 100.0, 25.0)):
    sx = shape(a)
    sy = shape(b)
    out = []
    prev = sx
    for i in range(1, n):
        t = i / n
        r = equilibrium(plant, a, b, t, True)
        s = shape(r)
        err = np.linalg.norm(
            s[0][1:] - (1.0 - t) * sx[0][1:] - t * sy[0][1:], axis=1
        ).max()
        rc = bridge(G, prev, s)[0]
        right = bridge(G, s, sy)[0] if i == n - 1 else 0
        prev = s
        ok = (
            check(r)
            and not rc
            and not right
            and max(r["tension"]) <= caps[0]
            and np.all(r["bend"][-2:] <= caps[1:])
            and max(r["bend"][:4]) <= 100.0
        )
        row = dict(
            fraction=t,
            pass_all=int(ok),
            incoming_rc=rc,
            final_rc=right,
            max_delta_mm=err,
            tangent=r["K"],
            self_gap_mm=r["self_gap"],
            residual_Nm=r["residual"],
            M5_deg=r["bend"][-2],
            M6_deg=r["bend"][-1],
            min_N=min(r["tension"]),
            max_N=max(r["tension"]),
            **{k + "_N": v for k, v in zip(ROPE, r["tension"])},
            **{k + "_mm": v for k, v in zip(ROPE, r["rest"])},
        )
        if diagnostics:
            row["record"] = r
        out.append(row)
    return out


def verify_run(folder, n=2, only=None, target=None, caps=(28.0, 100.0, 25.0)):
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    runs = read_gz(folder / "mission.json.gz")
    values = []
    target = target or folder / ("midpoints.csv" if n == 2 else "intermediate.csv")
    for k, run in runs.items():
        key = run["result"]["source"]
        if only and only not in key:
            continue
        d = profile(key, folder / "states")
        pairs = transitions(run)
        for (i, j, x, y), uses in pairs.items():
            a, b = get(d, i, x), get(d, j, y)
            item = dict(
                run=k,
                source=key,
                state_from=i,
                state_to=j,
                edge_indices=" ".join(map(str, uses)),
            )
            try:
                rows = verify_piece(p, env.G, a, b, n, caps=caps)
                for r in rows:
                    if not r["pass_all"]:
                        print(
                            "REVIEW",
                            key,
                            i,
                            j,
                            r["fraction"],
                            r["incoming_rc"],
                            r["final_rc"],
                            r["min_N"],
                            r["max_N"],
                            r["M5_deg"],
                            r["M6_deg"],
                            flush=True,
                        )
                    values.append(dict(item, **r))
            except Exception as ex:
                traceback.print_exc()
                values.append(dict(item, pass_all=0, error=str(ex)))
        print(
            "CHECKED",
            k,
            len(pairs),
            "total",
            len(values),
            "fail",
            sum(not v["pass_all"] for v in values),
            flush=True,
        )
        if values:
            fields = list(dict.fromkeys(f for r in values for f in r))
            import csv

            with target.open("w", newline="") as f:
                w = csv.DictWriter(f, fields)
                w.writeheader()
                w.writerows(values)
    assert values and all(v["pass_all"] for v in values)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path, nargs="?", default=OUT)
    ap.add_argument("--div", type=int, default=2)
    ap.add_argument("--only")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--caps", nargs=3, type=float, default=[28.0, 100.0, 25.0])
    opt = ap.parse_args()
    verify_run(opt.folder, opt.div, opt.only, opt.out, opt.caps)
