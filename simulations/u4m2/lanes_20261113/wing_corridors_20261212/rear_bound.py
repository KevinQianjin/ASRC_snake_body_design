"""Uniform conservative rear-shaft distance on the entire swept segment.

A shaft anchored at the external support slides on one fixed axis. All its
positions are subsets of the longest segment. Mesh distance is 1-Lipschitz.
Subtract half the largest sampling interval, the tube radius and CAD allowance.
The exact projected minimum over all three aperture sections also applies.
"""

from restore import R, np, read_gz, save, scene
from native_clearance import REAR_RADIUS_MM, CAD_DEFLECTION_MM
from active_motion import Rejected
from refined import Refined
from functools import lru_cache


@lru_cache(maxsize=1)
def stroke():
    d = read_gz(R / "circular_candidate.json.gz")
    ref = np.array(d["support"])
    a = np.asarray(d["base"])[:, 0]
    roots = np.array(d["root"]) - ref
    x = roots @ a
    np.testing.assert_allclose(roots, x[:, None] * a, atol=1.0e-8, rtol=0.0)
    assert min(x) >= 0.0 and max(x) <= 1084.0
    return ref, a, float(max(x) + 1.0e-6)


def compute(guard, wing, translated=False):
    ref, a, L = stroke()
    if translated:
        ref = guard.support
    np.testing.assert_allclose(guard.support, ref, rtol=0.0, atol=1.0e-8)
    np.testing.assert_allclose(guard.axis, a, rtol=0.0, atol=1.0e-10)
    end = ref + L * a
    steps = int(np.ceil(L / 0.1))
    sampled = wing.point_gap(np.linspace(ref, end, steps + 1))
    lower = float(sampled.min() - L / (2 * steps) - REAR_RADIUS_MM - CAD_DEFLECTION_MM)
    rim = guard.rim(np.array([[ref, end]]), REAR_RADIUS_MM)
    return dict(
        span_mm=L,
        intervals=steps,
        station_mm=float(sampled.argmin() * L / steps),
        pitch_mm=L / steps,
        minimum_sample_mm=float(sampled.min()),
        radius_mm=REAR_RADIUS_MM,
        mesh_allowance_mm=CAD_DEFLECTION_MM,
        surface_lower_mm=lower,
        rim_lower_mm=float(rim),
        bound_mm=min(rim, lower),
    )


def whole_shaft(self, wing, root):
    ref, a, L = stroke()
    translated = getattr(self, "translated_fixture", False)
    if translated:
        ref = self.support
    x = root - ref
    h = x @ a
    if not 0.0 <= h <= L or np.linalg.norm(x - a * h) > 1.0e-7:
        raise Rejected("outside swept support range")
    if not hasattr(self, "_constant_rear"):
        self._constant_rear = compute(self, wing, translated)["bound_mm"]
    if self._constant_rear < 5.0:
        raise Rejected("swept rear tube")
    return self._constant_rear


class DenseGuard(Refined):
    rear_gap = whole_shaft


class OffsetGuard(DenseGuard):
    """Boundary-only fixture sensitivity. Recompute the entire rear bound at each translation."""

    translated_fixture = True


if __name__ == "__main__":
    from bore import measure
    from validate_turn import ReferenceClearance
    from interval import one

    w, ports, t = scene()
    d = read_gz(R / "circular_candidate.json.gz")
    g = ports[d["port"]]
    s, a, L = stroke()
    guard = DenseGuard(g, a, s)
    result = compute(guard, w)
    check = compute(ReferenceClearance(g, a, s), w)
    assert abs(check["bound_mm"] - result["bound_mm"]) <= 1e-5
    dist, face, witness, kind, ref, grid = measure(w, s, s + L * a)
    gap = dist - REAR_RADIUS_MM - CAD_DEFLECTION_MM
    assert result["surface_lower_mm"] - 1.0e-5 <= gap <= result["surface_lower_mm"] + 0.05001
    result.update(
        analytic_gap_mm=gap,
        feature=kind,
        face=face,
        witness_mm=witness.tolist(),
        reference_rim_mm=check["rim_lower_mm"],
    )
    print(result)
    save(R / "rear_sweep.json", result)
    cases = []
    for cls in (Refined, DenseGuard):
        q = cls(g, a, s)
        for reverse in [False, True]:
            r = one(w, d, q, 83, reverse)
            r["rear_evaluator"] = cls.__name__
            cases.append(r)
            print(r)
            save(R / "interval_83.json", cases)
    # Preserve the original blocked checkpoint. On a clean rebuild the
    # independent reproduction of edge 83 supplies the same rejection.
    checkpoint = R / "rear95_failure.json"
    first = cases[0]
    assert first["edge"] == 83 and first["rear_evaluator"] == "Refined"
    assert first["status"] == "articulation_interval_margin"
    if not checkpoint.exists():
        save(checkpoint, dict(edge=first["edge"], reason="Rejected " + first["status"]))
