"""Read the fixed source-panel experiment and its independent verifier."""

import os, sys, json, time
from pathlib import Path
from collections import Counter
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "wing_three_port_20261202"
sys.path.insert(0, str(OLD))
from port_study import gates, Wing, NativeClearance, read_gz, digest, get_baseline
from rod_catalog import HEAD_COM_MM
from active_motion import Transitions, Rejected
from solve_routes import register, angles_of
from aim_windows import optical
from transfer_routes import entering_with_pose
from place_routes import FAILURES

J = Path(os.environ.get("J", "work")).resolve()
O = OLD / "results"
R = HERE / "results"


def scene():
    w = Wing(J / "prev/inputs/native-rim-cad")
    ports = gates(w, O / "side_ports.json")
    for label, gate in ports.items():
        gate.label = label
    return w, ports, {r["id"]: r for r in w.records}


def prior():
    old = get_baseline()[1]
    for item in read_gz(O / "route_receipts.json.gz"):
        r = item["trace"]
        assert digest(r) == item["trace_sha256"]
        old[r["target_id"]] = r
    assert len(old) == 90
    return old


def loaded(id):
    m = json.loads((O / "selected_static.json").read_text())[id]
    for key in sorted((J / "base/loaded_endpoints").glob("*/" + id + "*.npz")):
        state = dict(np.load(key))
        if not np.allclose(m["tensions_N"], state["tension"], rtol=0, atol=1e-7):
            continue
        frame = np.array(m["head_frame"]) @ state["frames"][-1].T
        root = np.asarray(m["nodes_mm"][0])
        assert np.max(abs((root + state["nodes"] @ frame.T) - m["nodes_mm"])) < 1e-5
        return m, state, frame, root
    raise RuntimeError(id)


def new_model(guard=None):
    d = {k: [] for k in ["z", "rest", "pitch", "roll", "stiffness"]}
    d["com_mm"] = HEAD_COM_MM
    return Transitions(
        d, **(dict(pose_clearance=guard.static, feed_clearance=guard.feed) if guard else {})
    )


def inject(model, base, z, rest, stiff):
    i = register(model, angles_of(base), np.asarray(z), np.reshape(rest, (3, 4)) / 1000.0, float(stiff))
    return i, model.get(i, i, 0.0)[1]


def ev(wing, gate, target, nodes, frame):
    ok, coil = optical(wing, gate.probe, target["owner"], nodes[-1:, :], frame[None], Counter())
    if not len(ok) or not gate.keeps_inboard(nodes[-1], frame):
        raise Rejected("view")
    return coil[0]


def diagnostics():
    w, ports, targets = scene()
    for p, g in ports.items():
        print(
            p,
            np.round(g.center @ g.basis.T, 1),
            g.normal,
            g.bounds,
            [(len(r.planes), r.x) for r in (g, *g.inner_rims)],
        )
    for i in ["A1-045", "A3-001", "A2-007", "A2-006", "A2-009", "A2-012"]:
        m, s, b, x = loaded(i)
        gate = ports[m["entry"]]
        guard = NativeClearance(gate, b[:, 0], np.array(m["support_mm"]))
        model = new_model(guard)
        ix, sam = inject(model, b, s["z"], s["rest"], s["stiffness"])
        print(
            i,
            "b",
            np.round(b[:, 0], 3),
            "gap",
            np.round(m["gaps_mm"], 2),
            "force",
            sam.force.round(2),
            "tip",
            np.round(m["nodes_mm"][-1], 1),
            "target",
            np.round(targets[i]["center_mm"], 1),
        )
        try:
            entering_with_pose(w, gate, guard, model, ix, b, x)
            print("clear entry")
        except FAILURES as err:
            print("failed", err)
    plant = model.plant
    t0 = time.monotonic()
    for j in range(5):
        plant.hessian(sam.z, sam.force.reshape(3, 4))
        plant.control_jacobian(sam.z)
    print("hessian", (time.monotonic() - t0) / 5)
    t0 = time.monotonic()
    for j in range(100):
        plant.evaluate(sam.z, sam.force.reshape(3, 4))
    print("objective", (time.monotonic() - t0) / 100)


if __name__ == "__main__":
    diagnostics()
