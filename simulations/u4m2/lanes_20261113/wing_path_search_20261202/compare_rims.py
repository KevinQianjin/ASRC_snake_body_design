"""Compare archived path clearance against the old, repaired and stepped oval."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "wing_fastener_mission_20261130"))
from aim_windows import Probe
from aperture_motion import Gate, corners
from assemble_ledger import read
from crossing_steer import plane_margin
from inspection_checks import MIN_GAP_MM, REAR_RADIUS_MM
from rim_distances import lowest_rim_distances
from wing_scene import Wing, encode


def projected_bounds(gate, path):
    """Keep swept translations separate from recorded articulated knots."""
    axis = np.asarray(path["root_frame"])[:, 0]
    final = np.asarray(path["steering"][-1]["knots"][-1]["root_mm"])
    support = np.asarray(path.get("support_mm", final - 1020. * axis))
    bounds = np.array([1000., 1000., 1000.])
    for segment in (path["entry"], *path["steering"]):
        knots = segment["knots"]
        a, b = knots[0], knots[-1]
        translation = (np.linalg.norm(np.subtract(a["root_mm"], b["root_mm"])) > 1e-7
                       and all(k["commands_mm"] == a["commands_mm"] and k["z"] == a["z"] for k in knots))
        if translation:
            nodes0, nodes1 = np.asarray(a["nodes_mm"]), np.asarray(b["nodes_mm"])
            head0 = corners(gate.probe, nodes0[-1], np.asarray(a["head_frame"]))
            head1 = corners(gate.probe, nodes1[-1], np.asarray(b["head_frame"]))
            inboard = max((nodes0, nodes1), key=lambda nodes: (nodes[0] - support) @ axis)
            margins = (gate.crossing_envelope(inboard, axis), plane_margin(gate, np.vstack((head0, head1))),
                       gate.crossing_envelope(np.stack((support, inboard[0])), radius=REAR_RADIUS_MM))
            bounds = np.minimum(bounds, margins)
            continue
        for knot in knots:
            nodes = np.asarray(knot["nodes_mm"])
            shell = corners(gate.probe, nodes[-1], np.asarray(knot["head_frame"]))
            margins = (gate.crossing_envelope(nodes), plane_margin(gate, shell),
                       gate.crossing_envelope(np.stack((support, nodes[0])), radius=REAR_RADIUS_MM))
            bounds = np.minimum(bounds, margins)
    return bounds.tolist()


def run(args):
    wing, probe = Wing(args.native), Probe(24., 32.)
    revised = wing.evidence["aperture"]
    legacy = json.loads((args.old / "source_evidence.json").read_text(encoding="utf-8"))["aperture"]
    outer = {key: value for key, value in revised.items() if key != "inner_rims"}
    gates = {key: Gate(wing, probe, marker) for key, marker in
             (("legacy", legacy), ("outer", outer), ("stepped", revised))}
    records = []
    for item in read(args.receipts):
        p = item["trace"]
        if p["entry_label"] != "oval":
            continue
        bounds = {key: projected_bounds(gate, p) for key, gate in gates.items()}
        measured = lowest_rim_distances(gates["stepped"], p)
        records.append(dict(id=p["target_id"], source=item["study"], path_sha256=item["trace_sha256"],
                            projected_guard_bounds_mm=bounds, spatial_rim_bounds_mm=measured,
                            passes_projected_guard={key: min(value) >= MIN_GAP_MM for key, value in bounds.items()},
                            passes_spatial_rims=min(measured) >= MIN_GAP_MM))
        encode(args.output, records)
    print(dict(projected={key: sum(r["passes_projected_guard"][key] for r in records) for key in gates},
               spatial_stepped=sum(r["passes_spatial_rims"] for r in records)), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("old", "native", "receipts", "output"):
        parser.add_argument(key, type=Path)
    run(parser.parse_args())
