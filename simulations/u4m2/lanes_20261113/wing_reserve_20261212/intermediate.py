"""Interpolate paid-out lengths exactly, re-equilibrate at half steps and repeat the swept tests."""

from guards import OUT
from audit_caps import locked_shapes, read, L
from bay import scene, save
from cast import bridge, Geometry, standard
from connect import Q, qs
from limits import limit
from common import new_model, inject
from refit_loads import (
    make_record,
    FixedWinch,
    InspectionPlant,
    HEAD_COM_MM,
    stack,
    shapes,
)
from audit import ROPE
import numpy as np, csv, sys


def probe(d, i, p, fw):
    z0 = (d["z"][i] + d["z"][i + 1]) * 0.5
    lengths = (d["rest"][i] + d["rest"][i + 1]).reshape(3, 4) / 2000.0
    z, _, _ = fw.solve(z0, lengths)
    force = fw.drive.force(z, lengths)
    nodes, F, bends, details = make_record(p, z)
    residual = p.residual(p.evaluate(z, force)[1])
    K = fw.drive.stability(z, lengths, force)
    m = new_model()
    with limit(np.inf, True):
        _, ss = inject(m, d["base"], z, lengths * 1000.0, float(K))
    assert np.max(abs(ss.rest.flatten() - lengths.ravel() * 1.0e3)) < 1.0e-7
    return (
        dict(
            z=z,
            nodes=nodes,
            frames=F[:: p.sub],
            root=0.5 * (d["root"][i] + d["root"][i + 1]),
            bend=bends,
            residual=residual,
            tension=force.ravel(),
            rest=lengths.ravel() * 1000.0,
        ),
        K,
        ss.self_gap,
    )


def run(folder=OUT):
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    jobs = read(folder / "sweeps.json")
    p = InspectionPlant(HEAD_COM_MM)
    values = []
    for job in jobs:
        e = job["entry"]
        key = e["source"]
        d = standard(dict(np.load(folder / "states" / (key + ".npz"))))
        if e["mode"] != "steer" or len(d["z"]) < 2:
            continue
        p.orient(d["base"])
        fw = FixedWinch(p)
        sh = [qs(s, Q(e)) for s in locked_shapes(g, d)]
        for i in range(len(sh) - 1):
            item = dict(run=job["run"], state_from=i, source=key)
            try:
                r, K, gap = probe(d, i, p, fw)
                v = stack([r], d, d["base"])
                m = shapes(g, v)[0]
                m[0][0] = 0.5 * (sh[i][0][0] + sh[i + 1][0][0])
                # The shaft support follows the endpoint chord. Rotate the remaining points into this pass.
                b0 = m[0][0].copy()
                m = qs(m, Q(e))
                m[0][0] = b0
                a, b = bridge(G, sh[i], m)[0], bridge(G, m, sh[i + 1])[0]
                delta = np.linalg.norm(
                    m[0][1:] - (sh[i][0][1:] + sh[i + 1][0][1:]) / 2.0, axis=1
                )
                pressure = r["tension"]
                ok = (
                    2.5 <= min(pressure) <= max(pressure) <= 28.0
                    and r["bend"][-1] <= 25
                    and r["bend"][-2] <= 100
                    and K > 1.0e-7
                    and gap >= 0
                    and r["residual"] <= 2.0e-7
                    and a == b == 0
                )
                item.update(
                    pass_all=int(ok),
                    left_rc=a,
                    right_rc=b,
                    max_delta_mm=delta.max(),
                    tangent=K,
                    self_gap_mm=gap,
                    residual_Nm=r["residual"],
                    M5_deg=r["bend"][-2],
                    M6_deg=r["bend"][-1],
                    min_N=min(pressure),
                    max_N=max(pressure),
                    **{k + "_N": f for k, f in zip(ROPE, pressure)},
                )
                if not ok:
                    print(
                        "REVIEW",
                        key,
                        i,
                        a,
                        b,
                        max(pressure),
                        r["bend"][-2:],
                        delta.max(),
                    )
            except Exception as ex:
                import traceback

                traceback.print_exc()
                item.update(pass_all=0, error=str(ex))
            values.append(item)
            if i % 10 == 0:
                save(L / "cache" / "midpoint.json", values)
        print("Midpoints", key, len(values), sum(not q["pass_all"] for q in values))
    with (folder / "midpoints.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(dict.fromkeys(k for r in values for k in r)))
        w.writeheader()
        w.writerows(values)


if __name__ == "__main__":
    from pathlib import Path

    run(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
