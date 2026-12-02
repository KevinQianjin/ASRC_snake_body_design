"""Cross every unverified fastener with every measured port, loaded shape and optical window."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import numpy as np

from port_study import Wing, NativeClearance, gates, get_baseline, read_gz, save
from active_motion import Rejected
from aim_windows import optical
from native_clearance import BODY_RADIUS_MM, CAD_DEFLECTION_MM, MIN_GAP_MM, REAR_RADIUS_MM, centerline_segments, for_rims


def passes_bounds(points, rim, radius):
    """Necessary plane/bounding-rectangle test. Only intersections with the material plane matter here."""
    xyz = points @ rim.basis
    depth = xyz[..., 0] - rim.x
    a, b = depth[:, :-1], depth[:, 1:]
    crossing = ((a <= 0.) & (b >= 0.)) | ((a >= 0.) & (b <= 0.))
    u = np.divide(-a, b-a, out=np.zeros_like(a), where=np.abs(b-a)>1e-12)
    xy = xyz[:, :-1, 1:] + u[..., None] * np.diff(xyz[..., 1:], axis=1)
    guard = radius + CAD_DEFLECTION_MM + MIN_GAP_MM
    inside = np.all((xy >= rim.bounds[0]+guard) & (xy <= rim.bounds[1]-guard), axis=2)
    return ~np.any(crossing & ~inside, axis=1)


def screen(wing, port, target, windows, bank, keep):
    counters = Counter()
    ranked = []
    for j, window in enumerate(windows):
        head, frame = np.asarray(window["head_mm"]), np.asarray(window["frame"])
        counters["shape_window_pairs"] += len(bank["z"])
        if not port.keeps_inboard(head, frame):
            counters["head_outside_inboard_plane"] += len(bank["z"])
            continue
        bases = frame @ bank["frames"][:, -1].transpose(0,2,1)
        points = (bank["nodes"] - bank["nodes"][:, -1:]) @ bases.transpose(0,2,1) + head
        axes = bases[:, :, 0]
        support = points[:, 0] - 1020. * axes
        rear = np.stack([support, points[:, 0]], axis=1)
        valid = (axes @ port.normal < -1e-6) & (support @ port.normal > port.x + 35.)
        counters["visible_exterior_axis"] += int(valid.sum())
        for rim in (port, *port.inner_rims):
            ix = np.flatnonzero(valid)
            if not len(ix):
                break
            valid[ix] = passes_bounds(points[ix], rim, BODY_RADIUS_MM) & passes_bounds(rear[ix], rim, REAR_RADIUS_MM)
        ids = np.flatnonzero(valid)
        counters["crossing_centers_in_bounds"] += len(ids)
        for seed in ids:
            nodes = points[seed]
            rim_gap = for_rims(port, centerline_segments(nodes), BODY_RADIUS_MM)
            if rim_gap < MIN_GAP_MM:
                counters["body_rim_gap"] += 1
                continue
            shaft = for_rims(port, rear[seed:seed+1], REAR_RADIUS_MM)
            if shaft < MIN_GAP_MM:
                counters["rear_rim_gap"] += 1
                continue
            tilt = float(np.degrees(np.arccos(np.clip(bases[seed,1] @ bank["root_frame"][seed,1], -1., 1.))))
            gap = min(rim_gap, shaft)
            ranked.append((gap - .15*tilt, int(seed), j, tilt, bases[seed], nodes, support[seed]))
    counters["spatial_body_and_rear_rims"] = len(ranked)
    ranked.sort(key=lambda x:-x[0])
    accepted = []
    diversity = set()
    for score, seed, j, tilt, base, nodes, support in ranked:
        group=(j, tuple(np.round(bank["frames"][seed,-1,:,0],1)))
        if group in diversity:
            continue
        if counters["complete_static_checks"] >= max(32, 8*keep):
            break
        counters["complete_static_checks"] += 1
        try:
            margins = NativeClearance(port, base[:,0], support).static(wing, nodes, base@bank["frames"][seed,-1])
        except Rejected as error:
            counters[str(error)] += 1
            continue
        selected, coil = optical(wing,port.probe,target["owner"],nodes[-1,None],(base@bank["frames"][seed,-1])[None],counters)
        if not len(selected):
            continue
        diversity.add(group)
        accepted.append(dict(id=target["id"],window=j,seed=seed,gravity_change_deg=tilt,
                             gaps_mm=list(margins),score=float(min(margins)-.15*tilt)))
        if len(accepted)==keep:
            break
    return dict(counters),accepted


def order(rows):
    preferred={"A1-055":0,"A1-063":1,"A3-001":2,"A3-022":3,"A3-023":4}
    return sorted(rows,key=lambda r:(0,preferred[r["id"]]) if r["id"] in preferred else (1,int(r["id"][3:]),r["area"]))


def run(a):
    wing = Wing(a.cad)
    ports = gates(wing,a.ports)
    rows, baseline = get_baseline()
    windows = {r["id"]:r["poses"] for r in read_gz(a.windows)}
    with np.load(a.bank) as f:
        bank=dict(f)
    directory=a.out
    directory.mkdir(exist_ok=True,parents=True)
    for target in order([r for r in wing.records if r["id"] not in baseline]):
        for label, port in ports.items():
            file=directory/(target["id"]+"_"+label+".json")
            if file.is_file():
                continue
            counts,offers=screen(wing,port,target,windows[target["id"]],bank,a.keep)
            save(file,dict(id=target["id"],area=target["area"],port=label,checks=counts,offers=offers,
                           validity="Geometric seeds pending loaded equilibrium and round-trip verification"))
        print(target["id"], "all three native openings screened",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("cad","ports","bank","windows","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--keep",type=int,default=6)
    run(p.parse_args())
