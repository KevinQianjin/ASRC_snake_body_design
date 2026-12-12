"""Branch from a fixed circular entry without crediting intermediate views.

The independent replayer reconstructs all states, including the shared part.
Only exactly equal, previously checked motion segments use the corresponding
two-direction receipt. Independently sweep each appended segment in both
directions. A fresh --resolve can repeat the combined route without this cache.
"""

from restore import R, J, save, np, read_gz, scene
from common import digest, inject, new_model, ev
from dense_proof import TRACE, CHECK
from rear_bound import DenseGuard, whole_shaft
from native_clearance import NativeClearance
from solve_routes import encode_edge, recheck_reverse
from verify_route import verify
from validate_turn import recheck
from unittest.mock import patch
from publish_replay import timeline
from place_routes import FAILURES
from independent_family import Families
import json, sys


def base():
    a = read_gz(TRACE)
    assert digest(a["trace"]) == a["trace_sha256"]
    return a["trace"]


def append(w, g, target, tail, src=None):
    if src is None:
        src = base()
    b = np.array(src["root_frame"])
    a = b[:, 0]
    guard = DenseGuard(g, a, np.array(src["support_mm"]))
    m = new_model(guard)
    m.plant.orient(b)
    start = src["steering"][-1]["knots"][-1]
    origin = np.array(start["root_mm"])
    initial = src["entry"]["knots"][0]
    k, p = inject(m, b, start["z"], start["commands_mm"], start["scaled_tangent"])
    x = origin
    depths = list(src["root_depths_mm"])
    edges = list(src["steering"])
    for state in tail:
        if "z" in state:
            z = np.asarray(state["z"])
            rest = np.asarray(state["rest"]).reshape(3, 4)
            force = m.winch.drive.force(z, rest / 1000)
            stiff = m.winch.drive.stability(z, rest / 1000, force)
            h, p = inject(m, b, z, rest, stiff)
        else:
            h = k
        y = origin + state["shift"] * a
        link = m.certify(w, k, h, b, x, y, fine=True)
        recheck_reverse(w, m, b, k, h, [("steer_and_feed", link)])
        edge = dict(phase="steer_and_feed", **encode_edge(link, b))
        for name in ("root_mm", "commands_mm", "z", "tensions_N", "head_frame", "nodes_mm"):
            np.testing.assert_allclose(
                edges[-1]["knots"][-1][name], edge["knots"][0][name], atol=1.0e-7, rtol=0.0
            )
        edges.append(edge)
        depths.append(float(state["shift"]))
        k, x = h, y
    last = edges[-1]["knots"][-1]
    n = np.array(last["nodes_mm"])
    F = np.array(last["head_frame"])
    gaps = guard.static(w, n, F)
    assert min(gaps) >= 5.0
    view = ev(w, g, target, n, F)
    u = np.array(initial["head_frame"])[:, 0]
    angle = float(np.rad2deg(np.arccos(np.clip(u @ F[:, 0], -1, 1))))
    initial_arm = np.array(initial["nodes_mm"])[-1] - initial["root_mm"]
    displacement = float(np.linalg.norm(n[-1] - n[0] - initial_arm))
    route = dict(
        src,
        target_id=target["id"],
        capture_owner=target["owner"],
        area=target["area"],
        coil_mm=view.tolist(),
        active_axis_turn_deg=angle,
        active_tip_displacement_mm=displacement,
        root_depths_mm=(np.array(depths) - depths[-1]).tolist(),
        feed_assist_mm=float(np.abs(np.diff(depths)).sum()),
        steering=edges,
    )
    timeline(w, g.probe, route, g)
    return dict(study="fixed_circular_entry_extension", trace_sha256=digest(route), trace=route)


class Prefix(Families):
    def __init__(self):
        super().__init__()
        self.src = base()
        self.proof = json.loads(CHECK.read_text())
        assert self.proof["id"] == "A2-003"
        assert len(self.proof["checked_edges"]) == 103

    def recheck(self, w, g, route):
        src, proof = self.src, self.proof
        for field in (
            "entry",
            "root_frame",
            "support_mm",
            "entry_label",
            "geometry_scope",
            "pose_angles_deg",
        ):
            assert route[field] == src[field]
        n = len(src["steering"])
        assert src["steering"] == route["steering"][:n]
        assert digest(src) == proof["trace_sha256"]
        assert proof["id"] == src["target_id"] and proof["port"] == g.label
        assert len(proof["checked_edges"]) == 1 + n and n >= 102
        new = route["steering"][n:]
        assert new
        extra = recheck(w, g, dict(route, entry=new[0], steering=new[1:]))
        assert len(extra) == len(new)
        return proof["checked_edges"] + extra


def prove(w, ports, item, family):
    with (
        patch.object(NativeClearance, "static", DenseGuard.static),
        patch.object(NativeClearance, "rear_gap", whole_shaft),
    ):
        check = verify(w, ports, item, family)
    assert check["trace_sha256"] == digest(item["trace"])
    assert check["force_min_N"] >= 2.5 and check["force_max_N"] <= 30.0
    assert check["residual_Nm"] <= 2.0e-7 and check["max_M6_deg"] <= 27.0
    assert check["minimum_boundary_scaled_tangent"] > 1.0e-7
    assert min(check["minimum_recorded_swept_gaps_mm"]) >= 5.0
    assert check["sections_checked"] == 3 and min(check["lowest_spatial_rim_gaps_mm"]) >= 5.0
    assert all(q["forward_knots"] == q["reverse_knots"] for q in check["checked_edges"])
    assert len(check["checked_edges"]) == 1 + len(item["trace"]["steering"])
    family.src, family.proof = item["trace"], check
    return check


def candidates():
    q = {"A2-006": [[dict(shift=-11.0)]]}
    for f in sorted(R.glob("A2-*_branches.json")):
        r = json.loads(f.read_text())
        if r["options"]:
            q[r["id"]] = r["options"]
    for f in sorted(R.glob("A2-*_trim.json")):
        r = json.loads(f.read_text())
        if r["options"]:
            q[r["id"]] = r["options"]
    return q


def run(keys, do_verify):
    w, gates, t = scene()
    if do_verify:
        family = Prefix()
    for key in keys:
        label = key + "_refined"
        f = J / "receipts" / (label + ".json.gz")
        if do_verify:
            if not f.exists():
                continue
            assert CHECK.exists()
            row = read_gz(f)[0]
            check = prove(w, gates, row, family)
            save(J / "verified" / (label + ".json"), check)
            print("Verified", key, check["recorded_knots"], check["trace_sha256"], flush=True)
        else:
            history = []
            for i, tail in enumerate(candidates()[key]):
                try:
                    item = append(w, gates["rib-2"], t[key], tail)
                    save(f, [item])
                    history.append(dict(index=i, sha256=item["trace_sha256"], status="assembled"))
                    print("Assembled", key, item["trace_sha256"], flush=True)
                    break
                except FAILURES as e:
                    history.append(dict(index=i, status="rejected", reason=str(e)))
                    print("Rejected", key, i, e, flush=True)
            save(R / (key + "_suffix.json"), dict(id=key, shared_sha256=digest(base()), trials=history))


if __name__ == "__main__":
    run(sys.argv[2:], sys.argv[1] == "--verify")
