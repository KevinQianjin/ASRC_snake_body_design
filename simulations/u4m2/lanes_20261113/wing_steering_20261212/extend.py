"""Append new commands to a byte-identical prefix, then verify the whole trip."""

import argparse, traceback
from setup_study import np, scene, J, baseline, unpack, digest, save
from common import ev, inject, new_model
from port_study import NativeClearance
from place_routes import FAILURES
from certify import write_verified
from solve_routes import recheck_reverse, encode_edge
from publish_replay import timeline
from independent_family import Families


def extend(w, ports, t, old, raw, k, shortcut):
    b = raw["base"]
    g = ports[str(raw["port"])]
    assert g.label == old["entry_label"]
    m0 = unpack(old)
    n = len(raw["z"]) - len(m0["z"]) + k
    assert n >= 1 and k < len(m0["z"])
    for key in ("base", "support"):
        np.testing.assert_array_equal(m0[key], raw[key])
    for key in ("root", "rest", "z", "tension"):
        np.testing.assert_array_equal(m0[key][k:], raw[key][n:])
    guard = NativeClearance(g, b[:, 0], raw["support"])
    m = new_model(guard)
    m.plant.orient(b)
    first = m0["root"][-1]
    roots = raw["root"]
    edges = list(old["steering"][: len(old["steering"]) - k])
    assert len(edges) == len(roots) - 1 - n
    depths = list((roots[:n:-1] - roots[0]) @ b[:, 0])
    indices = list(range(n, -1, -1)) if not shortcut else [n, 0]
    keys = []
    for ix in indices:
        z, rest = raw["z"][ix], raw["rest"][ix].reshape(3, 4) / 1000.0
        f = m.winch.drive.force(z, rest)
        np.testing.assert_allclose(f.ravel(), raw["tension"][ix].ravel(), atol=2.0e-6, rtol=0)
        key, sam = inject(m, b, z, rest * 1000, m.winch.drive.stability(z, rest, f))
        keys.append(key)
        nodes = roots[ix] + sam.nodes @ b.T
        frame = b @ sam.frames[-1]
        gaps = guard.static(w, nodes, frame)
        depths.append(float((roots[ix] - roots[0]) @ b[:, 0]))
        print("Boundary", ix, "gaps", np.round(gaps, 4))
    coil = ev(w, g, t, nodes, frame)
    for a, d, ia, ib in zip(keys, keys[1:], indices, indices[1:]):
        edge = m.certify(w, a, d, b, roots[ia], roots[ib], fine=True)
        recheck_reverse(w, m, b, a, d, [("steer_and_feed", edge)])
        edges.append(dict(phase="steer_and_feed", **encode_edge(edge, b)))
        print("Edge", ia, ib, len(edge.pieces), np.round(edge.lower_gaps, 5))
    entry = old["entry"]["knots"][-1]
    np.testing.assert_array_equal(first, entry["root_mm"])
    turn = float(
        np.degrees(np.arccos(np.clip(np.array(entry["head_frame"])[:, 0] @ frame[:, 0], -1, 1)))
    )
    displacement = float(np.linalg.norm(nodes[-1] - np.array(entry["nodes_mm"])[-1] - roots[0] + first))
    route = dict(
        old,
        target_id=t["id"],
        capture_owner=t["owner"],
        area=t["area"],
        coil_mm=coil.tolist(),
        active_axis_turn_deg=turn,
        active_tip_displacement_mm=displacement,
        feed_assist_mm=float(np.abs(np.diff(depths)).sum()),
        root_depths_mm=depths,
        steering=edges,
    )
    assert len(depths) == len(edges) + 1
    timeline(w, g.probe, route, g)
    return dict(study="closed_route_extension", trace_sha256=digest(route), trace=route)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("paths", nargs="+")
    p.add_argument("--direct", action="store_true")
    a = p.parse_args()
    w, ports, t = scene()
    routes = baseline()
    cache = Families()
    for name in a.paths:
        s, k = name.rsplit("_", 2)[-2:]
        label = name + ("_direct" if a.direct else "")
        try:
            raw = dict(np.load(J / "proposals" / (name + ".npz")))
            item = extend(w, ports, t[str(raw["id"])], routes[s], raw, int(k), a.direct)
            print("Full independent check", label)
            write_verified(w, ports, item, label, cache)
        except (AssertionError, *FAILURES) as exc:
            traceback.print_exc()
            save(
                J / "failures" / (label + ".json"),
                dict(name=label, reason=type(exc).__name__ + " " + str(exc)),
            )
