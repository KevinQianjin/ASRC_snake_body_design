"""Independently reconstruct each route at its explicitly recorded access, in both directions."""
import argparse
from pathlib import Path
import numpy as np
from port_study import Wing, digest, gates, read_gz, save
from validate_turn import ReferenceClearance, recheck
from verify_receipts import trace
from rim_distances import lowest_rim_distances
from publish_replay import timeline


def verify(wing, ports, item, families=None):
    route = item["trace"]
    if digest(route) != item["trace_sha256"]:
        raise ValueError("Receipt hash mismatch")
    label = route["entry_label"]
    gate = ports[label]
    target = wing.records[route["capture_owner"]]
    assert (target["id"], target["area"]) == (route["target_id"], route["area"])
    axis = np.array(route["root_frame"])[:, 0]
    support = np.array(route["support_mm"])
    assert axis @ gate.normal < 0. and support @ gate.normal > gate.x + 5.
    cache=families.checked_states(np.asarray(route["root_frame"])) if families is not None else None
    stats = trace(wing, gate, route, clearance_type=ReferenceClearance,equilibrium_cache=cache)
    checked = recheck(wing, gate, route) if families is None else families.recheck(wing,gate,route)
    rims = lowest_rim_distances(gate, route)
    assert min(rims) >= 5.
    view = timeline(wing, gate.probe, route, gate)
    return dict(id=target["id"], port=label, trace_sha256=item["trace_sha256"], **stats,
                sections_checked=1+len(gate.inner_rims), lowest_spatial_rim_gaps_mm=rims,
                checked_edges=checked, turn_deg=view["pose_turn_deg"], feed_assist_mm=view["feed_assist_mm"],
                tip_from_steering_mm=view["tip_from_steering_mm"], yaw_pitch_change_deg=view["yaw_pitch_change_deg"],
                coil_mm=view["coil_mm"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","receipts","out"):
        parser.add_argument(k,type=Path)
    opts=parser.parse_args()
    scene=Wing(opts.cad)
    markers=gates(scene,opts.ports)
    output=[]
    for item in read_gz(opts.receipts):
        output.append(verify(scene,markers,item))
        save(opts.out,output)
        print(output[-1]["id"],output[-1]["port"],output[-1]["recorded_knots"],flush=True)
