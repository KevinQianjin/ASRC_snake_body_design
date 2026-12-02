"""Check agreement with a cold replay and reject an inconsistent CAD pose even after cache reuse."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import numpy as np

from port_study import Wing, digest, gates, read_gz, save
from independent_family import Families
from verify_route import verify


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports);family=Families()
    receipt=read_gz(a.receipt)[0];cold=json.loads(a.cold.read_text())[0]
    assert cold["trace_sha256"]==receipt["trace_sha256"]
    numerical=["force_min_N","force_max_N","max_M6_deg","turn_deg","minimum_boundary_scaled_tangent",
               "residual_Nm","capture_after_s","end_after_s","tip_from_steering_mm","feed_assist_mm"]
    check=[]
    for _ in range(2):
        replay=verify(scene,ports,receipt,family)
        np.testing.assert_allclose([replay[k] for k in numerical],[cold[k] for k in numerical],rtol=1e-8,atol=1e-8)
        assert replay["recorded_knots"]==cold["recorded_knots"]
        np.testing.assert_allclose(replay["minimum_recorded_swept_gaps_mm"],cold["minimum_recorded_swept_gaps_mm"],atol=1e-8,rtol=0.)
        check.append(replay["independently_reconstructed_states"])
    changed=deepcopy(receipt);changed["trace"]["steering"][-1]["knots"][-1]["nodes_mm"][-1][1]+=.5
    changed["trace_sha256"]=digest(changed["trace"])
    try:verify(scene,ports,changed,family)
    except (AssertionError,ValueError,RuntimeError):rejected=True
    else:raise ValueError("An inconsistent world-space node passed")
    save(a.out,dict(id=cold["id"],cold_hash=cold["trace_sha256"],repeat_state_counts=check,
                    verified_fields=numerical+["minimum_recorded_swept_gaps_mm","recorded_knots"],
                    tolerance=1e-8,incorrect_world_node_rejected=rejected))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("cad","ports","receipt","cold","out"):p.add_argument(key,type=Path)
    run(p.parse_args())
