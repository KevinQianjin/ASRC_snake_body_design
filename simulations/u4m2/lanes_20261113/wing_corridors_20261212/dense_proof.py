"""Separate round-trip evaluation with 32 body subdivisions and a swept-shaft bound.

Only spatial lower-bound quadrature changes. The aperture model, motion
reserves, frame, hardware, load and bidirectional acceptance tests stay fixed.
Parallel workers certify disjoint ranges of the same trace. Preserve outside
entry, exposure and join checks on the assembled data.
"""

from restore import R, np, scene, save, read_gz
from common import ev, new_model, inject, digest
from certify import Placement, complete, entering_with_pose, recheck_reverse
from rear_bound import DenseGuard, whole_shaft
from native_clearance import NativeClearance
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
from place_routes import FAILURES
import certify, sys

SOURCE = R / "circular_candidate.json.gz"
TRACE = R / "refined_receipt.json.gz"
CHECK = R / "refined_check.json"


def setup():
    global w, ports, t, d, g, b, guard
    w, ports, t = scene()
    d = read_gz(SOURCE)
    g = ports[d["port"]]
    b = np.array(d["base"])
    guard = DenseGuard(g, b[:, 0], np.array(d["support"]))
    assert b[:, 0] @ g.normal < 0.0 and guard.support @ g.normal > g.x + 5.0


def endpoint(m, i):
    z = np.array(d["z"][i])
    rest = np.array(d["rest"][i]).reshape(3, 4)
    f = m.winch.drive.force(z, rest / 1000.0)
    np.testing.assert_allclose(f.ravel(), np.array(d["tension"][i]).ravel(), atol=2e-6, rtol=0.0)
    stiff = m.winch.drive.stability(z, rest / 1000.0, f)
    k, p = inject(m, b, z, rest, stiff)
    x = np.asarray(d["root"][i])
    nodes = x + p.nodes @ b.T
    frame = b @ p.frames[-1]
    assert min(guard.static(w, nodes, frame)) >= 5
    return k, x, nodes, frame


def block(spec):
    start, end = spec
    m = new_model(guard)
    m.plant.orient(b)
    count = len(d["z"]) - 1
    k, x, _, _ = endpoint(m, count - start)
    seq = []
    for j in range(start, end):
        try:
            h, y, _, _ = endpoint(m, count - j - 1)
            link = m.certify(w, k, h, b, x, y, fine=True)
            recheck_reverse(w, m, b, k, h, [("steer_and_feed", link)])
            print("passed edge", j, len(link.pieces), np.round(link.lower_gaps, 4), flush=True)
            seq.append(link)
            k, x = h, y
        except (AssertionError, *FAILURES) as e:
            save(R / "refined_failure.json", dict(edge=j, reason=type(e).__name__ + " " + str(e)))
            raise
    return start, seq


def prepare():
    # Test the problematic rear passage and the remaining terminal region first.
    parts = [
        (82, 90),
        (90, 102),
        (53, 59),
        (59, 65),
        (65, 70),
        (39, 45),
        (45, 53),
        (29, 39),
        (70, 75),
        (75, 82),
        (14, 29),
        (0, 14),
    ]
    assert sorted(i for u, v in parts for i in range(u, v)) == list(range(102))
    arcs = {}
    with ProcessPoolExecutor(max_workers=2, initializer=setup) as pool:
        for group in (parts[:2], parts[2:]):
            for start, links in pool.map(block, group, chunksize=1):
                arcs.update(enumerate(links, start))
    setup()
    assert len(arcs) == len(d["z"]) - 1
    links = [arcs[i] for i in range(len(arcs))]
    m = new_model(guard)
    m.plant.orient(b)
    first, x, _, _ = endpoint(m, -1)
    last, root, ns, F = endpoint(m, 0)
    target = t[d["id"]]
    coil = ev(w, g, target, ns, F)
    pl = Placement(0.0, b, root, coil, guard)
    entry = entering_with_pose(w, g, guard, m, first, b, x)
    depths = []
    for k, z in enumerate(reversed(d["root"])):
        delta = np.asarray(z) - root
        dep = float(delta @ b[:, 0])
        assert 0.0 <= float((np.asarray(z) - guard.support) @ b[:, 0]) <= 1084.0
        assert np.linalg.norm(delta - dep * b[:, 0]) < 1.0e-5
        depths.append(dep)
    for left, right in zip([entry] + links, links):
        p = left.pieces[-1]
        q = right.pieces[0]
        np.testing.assert_allclose(p.root, q.root, atol=1e-8, rtol=0.0)
        np.testing.assert_allclose(p.sample.z, q.sample.z, atol=2e-7, rtol=0.0)
        np.testing.assert_allclose(p.sample.rest, q.sample.rest, atol=1e-8, rtol=0.0)
    row = complete(w, g, target, pl, m, first, last, entry, links, depths)
    row["study"] = "separate_refined_body_and_rear_trial"
    save(TRACE, row)
    print("Assembled", row["trace_sha256"])


def independent():
    setup()
    row = read_gz(TRACE)
    assert row["trace_sha256"] == digest(row["trace"])
    with (
        patch.object(NativeClearance, "static", DenseGuard.static),
        patch.object(NativeClearance, "rear_gap", whole_shaft),
    ):
        from parallel_check import IndependentGroups

        check = certify.verify(w, ports, row, IndependentGroups())
    assert check["residual_Nm"] <= 2.0e-7 and check["max_M6_deg"] <= 27.0
    assert check["force_min_N"] >= 2.5 and check["force_max_N"] <= 30.0
    assert check["minimum_boundary_scaled_tangent"] > 1.0e-7
    assert min(check["minimum_recorded_swept_gaps_mm"]) >= 5.0
    assert check["sections_checked"] == 3 and min(check["lowest_spatial_rim_gaps_mm"]) >= 5.0
    assert len(check["checked_edges"]) == 103
    assert all(r["forward_knots"] == r["reverse_knots"] for r in check["checked_edges"])
    save(CHECK, check)
    print("Independent refined-model check passed", check["trace_sha256"])


if __name__ == "__main__":
    if "--verify" not in sys.argv:
        prepare()
    if "--assemble" not in sys.argv:
        independent()
