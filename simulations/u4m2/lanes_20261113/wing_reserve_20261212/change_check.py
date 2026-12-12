"""Evaluate every transition below the tank with the frozen CAD and winch model."""

from pathlib import Path
import sys, json, gzip, argparse
import numpy as np
from itertools import pairwise
from audit import matrix, slot, ROPE
from kinematics import get, shape, batch, fresh, rear, link_time, frame_rule
from guards import Scene, H, read
from cast import bridge
from exterior import stage, connect, stats, cap, ceiling
from rod_catalog import InspectionPlant, HEAD_COM_MM
from sequence import csvout
from subdivide import verify_piece

LIMITS = (26.0, 98.0, 24.0)


def prepare(folder):
    jobs = read(folder / "sweeps.json")
    states = folder / "states"
    out = folder / "exterior"
    out.mkdir(exist_ok=True)
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    totals = []
    for i, (ja, jb) in enumerate(pairwise(jobs), 1):
        a, b = stage(ja, states), stage(jb, states)
        rows = connect(env, p, a, b)
        tag = f"link_{i:02d}"
        np.savez_compressed(out / (tag + ".npz"), **batch(rows, tag))
        totals.append(dict(from_pass=ja["run"], to_pass=jb["run"], **stats(rows)))
    csvout(out / "changeovers.csv", totals)
    print("Computed", len(totals), "transfers", sum(r["s"] for r in totals), "s")


def validate(folder, n=4):
    jobs = read(folder / "sweeps.json")
    states = folder / "states"
    out = folder / "exterior"
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    allrows = []
    groups = {}
    for i, (ja, jb) in enumerate(pairwise(jobs), 1):
        d = dict(np.load(out / f"link_{i:02d}.npz"))
        pos = [get(d, j) for j in range(len(d["z"]))]
        for a, b in [(stage(ja, states), pos[0]), (stage(jb, states), pos[-1])]:
            for k in ["root", "base", "rest", "length", "tension", "bend", "z"]:
                np.testing.assert_allclose(a[k], b[k], rtol=0.0, atol=1.0e-6)
        samples = fresh(d)
        assert all(
            cap(r, LIMITS) and ceiling(r) <= -30.999 and max(r["bend"][:4]) <= 100
            for r in pos
        )
        edges = []
        sec = 0.0
        for k, (a, b) in enumerate(pairwise(pos)):
            sa, sb = shape(a), shape(b)
            rc, mg = bridge(env.G, sa, sb)
            assert not rc and min(mg) >= 5.0
            dt = link_time(a, b)
            edges.append(
                dict(
                    start_s=sec,
                    end_s=sec + dt,
                    phase="Reposition below tank",
                    a=slot(sa, samples, k),
                    b=slot(sb, samples, k + 1),
                    gaps_mm=matrix(mg),
                    rigid=None,
                    rotation_bound_deg=frame_rule(a, b)[1],
                )
            )
            sec += dt
            if n > 1:
                pieces = verify_piece(p, env.G, a, b, n, True, LIMITS)
                for row in pieces:
                    m = row.pop("record")
                    row.update(max_envelope_y_mm=ceiling(m))
                    row["pass_all"] = int(row["pass_all"] and ceiling(m) < -5.5)
                    allrows.append(dict(transfer=i, segment=k, **row))
                    if not row["pass_all"]:
                        print(
                            "REVIEW",
                            i,
                            k,
                            row["fraction"],
                            min(m["tension"]),
                            max(m["tension"]),
                            m["bend"][-2:],
                            ceiling(m),
                            flush=True,
                        )
        groups[ja["run"]] = edges
        print(
            "Verified",
            i,
            "edges",
            len(edges),
            "s",
            round(sec, 3),
            "failures",
            sum(1 - r["pass_all"] for r in allrows),
            flush=True,
        )
        if allrows:
            csvout(out / "intermediate.csv", allrows)
    (out / "transfers.json.gz").write_bytes(
        gzip.compress(
            json.dumps(groups, allow_nan=False, separators=(",", ":")).encode(), mtime=0
        )
    )
    assert all(r["pass_all"] for r in allrows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--div", type=int, default=4)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.folder)
    validate(args.folder, args.div)
