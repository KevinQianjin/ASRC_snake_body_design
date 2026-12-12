"""Run the unmodified legacy acceptance checks, including an independent solve."""

import numpy as np
from common import J, ev, inject, new_model, scene
from place_routes import FAILURES
from port_study import NativeClearance, read_gz, save
from solve_routes import recheck_reverse
from transfer_routes import entering_with_pose
from verify_route import verify
from steer_from_hold import Placement, complete
import argparse


def certify(w, ports, ts, file, indices=None, models=None):
    raw = dict(np.load(file))
    g = ports[str(raw["port"])]
    base = raw["base"]
    t = ts[str(raw["id"])]
    guard = NativeClearance(g, base[:, 0], raw["support"])
    cache = {} if models is None else models
    identity = (tuple(np.round(base[1], 10)), raw["z"].tobytes(), raw["rest"].tobytes())
    if identity not in cache:
        cache[identity] = (new_model(guard), {}, base[1].copy())
    m, known, up = cache[identity]
    np.testing.assert_allclose(up, base[1], atol=1.0e-11, rtol=0.0)
    m.pose_clearance = guard.static
    m.feed_clearance = guard.feed
    m.plant.orient(base)
    order = list(range(len(raw["z"]))) if indices is None else list(indices)
    keys = []
    roots = []
    for ix in order[::-1]:
        z, rest = raw["z"][ix], raw["rest"][ix].reshape(3, 4) / 1000
        f = m.winch.drive.force(z, rest)
        np.testing.assert_allclose(f.ravel(), raw["tension"][ix].ravel(), atol=2.0e-6, rtol=0.0)
        if ix not in known:
            stiff = m.winch.drive.stability(z, rest, f)
            known[ix] = inject(m, base, z, rest * 1000, stiff)
        key, sam = known[ix]
        root = raw["root"][ix]
        nodes = root + sam.nodes @ base.T
        frame = base @ sam.frames[-1]
        print(
            "knot",
            ix,
            "force",
            sam.force.min(),
            sam.force.max(),
            "gaps",
            guard.static(w, nodes, frame),
            "M6",
            sam.bend[-1],
        )
        keys.append(key)
        roots.append(root)
    coil = ev(w, g, t, nodes, frame)
    entry = entering_with_pose(w, g, guard, m, keys[0], base, roots[0])
    arcs = []
    for j, (a, b) in enumerate(zip(keys, keys[1:])):
        edge = m.certify(w, a, b, base, roots[j], roots[j + 1], fine=True)
        print("edge", j, len(edge.pieces), edge.lower_gaps)
        recheck_reverse(w, m, base, a, b, [("steer_and_feed", edge)])
        arcs.append(edge)
    pl = Placement(0.0, base, root, coil, guard)
    depths = [float((r - root) @ base[:, 0]) for r in roots]
    assert max(np.linalg.norm(r - root - d * base[:, 0]) for r, d in zip(roots, depths)) < 1e-5
    return complete(w, g, t, pl, m, keys[0], keys[-1], entry, arcs, depths)


def write_verified(w, ports, item, name, cache=None):
    save(J / "receipts" / (name + ".json.gz"), [item])
    receipt = read_gz(J / "receipts" / (name + ".json.gz"))[0]
    checked = verify(w, ports, receipt, cache)
    save(J / "verified" / (name + ".json"), checked)
    print("VERIFIED", name, checked["recorded_knots"])
    return checked


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="+")
    a.add_argument("--indices", nargs="+", type=int)
    opt = a.parse_args()
    w, ports, t = scene()
    for name in opt.names:
        try:
            result = certify(w, ports, t, J / "proposals" / (name + ".npz"), opt.indices)
            write_verified(w, ports, result, name)
        except (AssertionError, *FAILURES) as exc:
            import traceback

            traceback.print_exc()
            save(
                J / "failures" / (name + ".json"),
                dict(name=name, reason=type(exc).__name__ + " " + str(exc)),
            )
