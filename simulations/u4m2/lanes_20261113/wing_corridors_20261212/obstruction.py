"""Identify the limiting section at aborted circular-port withdrawals.

These are discrete frozen-shape probes at the endpoint and hypothetical
further axial offsets. They never replace a certified articulated sweep.
"""

from restore import J, R, scene, np, save
from assemble import table
from retrieval import local, InspectionPlant, HEAD_COM_MM, FAILURES
from aperture_motion import body_margin
from native_clearance import NativeClearance, centerline_segments
import json


def sample(w, n):
    vec = np.diff(n, axis=0)
    points = n[:-1, None] + np.linspace(0.0, 1.0, 33)[None, :, None] * vec[:, None, :]
    val = w.point_gap(points.reshape(-1, 3)).reshape(-1, 33) - 32.0
    L = np.linalg.norm(vec, axis=1)
    a = val[:, ::8].min(axis=1) - L / 8.0
    b = val.min(axis=1) - L / 64.0
    # Reference bound and a tighter bracket on the same piecewise-linear body.
    assert abs(min(42.0, min(a)) - body_margin(w, n)) < 1e-6
    assert min(a) <= min(b) + 1e-6 and min(b) <= val.min()
    j, k = np.unravel_index(np.argmin(val), val.shape)
    return a.min(), b.min(), val.min(), int(j), sum(L[:j]) + L[j] * k / 32.0


def run():
    w, gates, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    out = []
    failed = {}
    for f in sorted((J / "logs").glob("A2-*.json")):
        log = json.loads(f.read_text())
        if log["status"] != "blocked" or log["port"] == "oval":
            continue
        g = gates[log["port"]]
        d = dict(np.load(J / "proposals" / ("partial_" + f.stem + ".npz")))
        b = d["base"]
        axis = b[:, 0]
        guard = NativeClearance(g, axis, d["support"])
        plant.orient(b)
        n, angle, F = local(plant, d["z"][-1], g)
        y = d["root"][-1] + n[:50] @ b.T
        failed[f.stem] = {k: v.tolist() for k, v in d.items()}
        for delta in (0.0, 1.0, 2.0, 5.0, 10.0, 20.0):
            nodes = y - axis * delta
            lo, refined, hi, j, s = sample(w, nodes)
            rim = guard.rim(centerline_segments(nodes), 31.5)
            try:
                gaps = guard.static(w, nodes, b @ F)
                why = "static only" if min(gaps) >= 5 else "subthreshold"
            except FAILURES as e:
                why = str(e)
            if not delta:
                assert why == "static only"
            classification = (
                "body below requirement"
                if hi < 5
                else "coarse bound only"
                if lo < 5 and refined >= 5
                else "refinement inconclusive"
                if lo < 5
                else "coarse body bound passes"
            )
            out.append(
                dict(
                    id=log["id"],
                    trial=f.stem,
                    port=g.label,
                    last_depth_mm=d["depth"][-1],
                    extra_retraction_mm=delta,
                    static_check=why,
                    body_rim_mm=rim,
                    body_4_sub_lower_mm=lo,
                    body_32_sub_lower_mm=refined,
                    body_32_sub_upper_mm=hi,
                    closest_segment_0_based=j,
                    closest_body_station_mm=s,
                    body_CAD_finding=classification,
                )
            )
    assert len(out) == 6 * len(failed) > 0
    save(R / "partial_circular_paths.json.gz", failed)
    table(R / "circular_stops.csv", out)
    for r in out:
        if r["extra_retraction_mm"] == 5:
            print(
                r["trial"],
                r["static_check"],
                *[
                    round(r[k], 3)
                    for k in (
                        "body_rim_mm",
                        "body_4_sub_lower_mm",
                        "body_32_sub_lower_mm",
                        "body_32_sub_upper_mm",
                        "closest_body_station_mm",
                    )
                ],
            )


if __name__ == "__main__":
    run()
