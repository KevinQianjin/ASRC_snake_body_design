"""Recompute the equilibrium and exact scene checks behind each published receipt."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from aim_windows import Probe
from aperture_motion import Gate
from assemble_ledger import read
from crossing_steer import CrossingClearance
from inspection_checks import MIN_GAP_MM
from publish_replay import timeline
from rod_catalog import HEAD_COM_MM, M6_SCREEN_DEG, ROPE_FLOOR_N, ROPE_PLANNER_CEILING_N
from solve_routes import Rejected, Transitions, angles_of, register
from wing_scene import Wing, encode


def trace(wing, gate, p, *, clearance_type=CrossingClearance, equilibrium_cache=None):
    base = np.asarray(p["root_frame"])
    root = np.asarray(p["steering"][-1]["knots"][-1]["root_mm"])
    support = np.asarray(p.get("support_mm", root - 1020. * base[:, 0]))
    checks = clearance_type(gate, base[:, 0], support)
    commands = {k: [] for k in ("pitch", "roll", "z", "rest", "stiffness")}
    commands["com_mm"] = HEAD_COM_MM
    angles = angles_of(base)
    if equilibrium_cache is None:
        model = Transitions(commands, pose_clearance=checks.static, feed_clearance=checks.feed)
        cached = {}
        boundary_tangents = None
    else:
        # Only body-frame quantities at the same gravity, commands and state may be reused.
        # Scene collisions, native surface ownership and the reverse sweep are placement-specific.
        model, cached, boundary_tangents = equilibrium_cache
    extrema = np.array([np.inf, -np.inf, np.inf, 0., 0.])
    sampled, observed, projected_knots = 0, set(),0
    segments = [p["entry"], *p["steering"]]
    for segment in segments:
        first,last = segment["knots"][0],segment["knots"][-1]
        delta = np.asarray(last["root_mm"])-first["root_mm"]
        fixed_shape = all(k["commands_mm"] == first["commands_mm"] and k["z"] == first["z"]
                          for k in segment["knots"])
        translation = fixed_shape and np.linalg.norm(delta)>1e-7
        if translation:
            np.testing.assert_allclose(delta,(delta@checks.axis)*checks.axis,atol=2e-6,rtol=0.)
            # The same swept hull and projected tube cover both travel directions.
            assert min(checks.feed(wing,np.asarray(first["nodes_mm"]),np.asarray(first["head_frame"]),delta))>=MIN_GAP_MM
        for j, data in enumerate(segment["knots"]):
            z, rest = [np.asarray(data[k]) for k in ("z", "commands_mm")]
            position = np.asarray(data["root_mm"])
            identity = z.tobytes(), rest.tobytes()
            observed.add(identity)
            if identity not in cached:
                index = register(model, angles, z, rest.reshape(3, 4) / 1000., 1.)
                key, actual = model.get(index, index, 0.)
                cached[identity] = key, actual
            key, actual = cached[identity]
            world = position + actual.nodes @ base.T
            pointing = base @ actual.frames[-1]
            np.testing.assert_allclose(world, data["nodes_mm"], atol=2e-6, rtol=0.)
            np.testing.assert_allclose(pointing, data["head_frame"], atol=2e-7, rtol=0.)
            np.testing.assert_allclose(actual.force, data["tensions_N"], atol=2e-7, rtol=0.)
            assert actual.force.min() >= ROPE_FLOOR_N and actual.force.max() <= ROPE_PLANNER_CEILING_N
            assert actual.bend[-1] <= M6_SCREEN_DEG and actual.residual <= 2e-7
            try:
                assert min(checks.static(wing, world, pointing)) >= MIN_GAP_MM
            except Rejected as error:
                # A capsule's projected translation has its own conservative rim proof.
                if not translation or str(error)!="rod_at_aperture_edge":
                    raise
                projected_knots+=1
            if j in (0, len(segment["knots"]) - 1):
                # Recompute the loaded tangent at each phase boundary, then require the saved value.
                if boundary_tangents is None or identity not in boundary_tangents:
                    model.eigen.pop(key, None)
                    k = model.check_tangent(key, actual)
                    if boundary_tangents is not None:boundary_tangents[identity] = k
                else:
                    k = boundary_tangents[identity]
                np.testing.assert_allclose(k, data["scaled_tangent"], atol=2e-6, rtol=3e-6)
                extrema[2] = min(extrema[2], k)
            extrema[0] = min(extrema[0], actual.force.min())
            extrema[1] = max(extrema[1], actual.force.max())
            extrema[3] = max(extrema[3], actual.bend[-1])
            extrema[4] = max(extrema[4], actual.residual)
            sampled += 1
    labeled = timeline(wing, gate.probe, p, gate)
    return dict(recorded_knots=sampled, independently_reconstructed_states=len(observed),
                knots_covered_by_translation_rim_bound=projected_knots,
                force_min_N=float(extrema[0]), force_max_N=float(extrema[1]),
                minimum_boundary_scaled_tangent=float(extrema[2]), max_M6_deg=float(extrema[3]),
                residual_Nm=float(extrema[4]), minimum_recorded_swept_gaps_mm=labeled["gaps_mm"],
                capture_after_s=labeled["capture_s"], end_after_s=labeled["duration_s"])


def run(a):
    wing = Wing(a.cad)
    ports = {"oval": wing.evidence["aperture"], **json.loads(a.apertures.read_text(encoding="utf-8"))}
    gates = {name: Gate(wing, Probe(*a.section), boundary) for name, boundary in ports.items()}
    provenance=dict(mesh_sha256=hashlib.sha256((a.cad/"scene.npz").read_bytes()).hexdigest(),
                    source_evidence_sha256=hashlib.sha256((a.cad/"source_evidence.json").read_bytes()).hexdigest(),
                    target_register_sha256=hashlib.sha256((a.cad/"targets.json").read_bytes()).hexdigest(),
                    source_apertures_sha256=hashlib.sha256(a.apertures.read_bytes()).hexdigest(),
                    section_mm=list(a.section))
    prior = {}
    for filename in a.reuse:
        past = json.loads(filename.read_text(encoding="utf-8"))
        assert past["provenance"]==provenance
        prior.update({r["path_sha256"]:r for r in past["reconstructed"]})
    result = []
    for item in read(a.receipts):
        p = item["trace"]
        record = json.dumps(p, sort_keys=True, separators=(",", ":"), allow_nan=False)
        assert hashlib.sha256(record.encode()).hexdigest() == item["trace_sha256"]
        checked = prior.get(item["trace_sha256"])
        if checked is None:
            stats = trace(wing, gates[p["entry_label"]], p)
        else:
            assert checked["id"] == p["target_id"]
            stats = {k:v for k,v in checked.items() if k not in ("id","path_sha256","source")}
        result.append(dict(id=p["target_id"], path_sha256=item["trace_sha256"], source=item["study"], **stats))
        encode(a.out,dict(provenance=provenance,reconstructed=result,
                          counts_by_source=dict(Counter(r["source"] for r in result))))
        print(f"{p['target_id']}: {stats['recorded_knots']} knots verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("cad", "apertures", "receipts", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--section", type=float, nargs=2, default=(24., 32.))
    parser.add_argument("--reuse", type=Path, nargs="*", default=[])
    run(parser.parse_args())
