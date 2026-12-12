"""Distance from a swept collinear adapter or rear shaft to the native CAD mesh.

For a rigid segment sliding along itself, the union of its positions is one
segment. Its minimum triangle distance occurs at an intersection, a projected
endpoint inside a triangle or a segment-to-edge closest pair. Parallel interior
minima are also attained at the boundary. No camera or articulated-body pass
is derived from this calculation.
"""

import csv
from setup_study import J, np, scene, P, R


def dot(x, y):
    return (x * y).sum(axis=-1)


def closest_segment(a, b, tris):
    """Analytic segment to triangle soup distance. Degeneracies retain edge tests."""
    d = b - a
    L = float(d @ d)
    assert L > 1.0e-12
    A, B, C = tris.transpose(1, 0, 2)
    N = np.cross(B - A, C - A)
    norm2 = dot(N, N)
    valid = norm2 > 1.0e-22
    best = (float("inf"), -1, 0.0, "")

    def test(dist, s, mask, label):
        nonlocal best
        v = np.where(mask, dist, np.inf)
        j = int(np.argmin(v))
        if v[j] < best[0]:
            best = (float(v[j]), j, float(s[j]), label)

    den = dot(N, d)
    s = np.zeros(len(tris))
    mask = valid & (abs(den) > 1.0e-13 * np.sqrt(norm2 * L))
    s[mask] = dot(N[mask], A[mask] - a) / den[mask]
    for label, q, use in [
        ("first endpoint", np.zeros_like(s), valid),
        ("last endpoint", np.ones_like(s), valid),
        ("intersection", s, mask & (s >= 0.0) & (s <= 1.0)),
    ]:
        p = a + d * q[:, None]
        h = dot(N, p - A)
        inside = use.copy()
        for u, v in [(A, B), (B, C), (C, A)]:
            inside &= dot(np.cross(v - u, p - u), N) >= -norm2 * 1.0e-11
        test(h * h / np.maximum(norm2, 1.0e-22), q, inside, label)
    for u, v in [(A, B), (B, C), (C, A)]:
        e = v - u
        ell = dot(e, e)
        dd = dot(d, e)
        t = u - a
        dt = dot(d, t)
        et = dot(e, t)
        divisor = L * ell - dd**2
        take = divisor > 1.0e-14 * L * ell
        f = (ell * dt - dd * et) / np.where(take, divisor, 1.0)
        y = (dd * f - et) / np.maximum(ell, 1.0e-22)
        diff = d * f[:, None] - t - e * y[:, None]
        test(
            dot(diff, diff), f, take & (f >= 0.0) & (f <= 1.0) & (y >= 0.0) & (y <= 1.0), "edge interior"
        )
        f = np.clip(dt / L, 0.0, 1.0)
        diff = d * f[:, None] - t
        test(dot(diff, diff), f, True, "mesh vertex")
        for end in (0.0, 1.0):
            y = np.clip((dd * end - et) / np.maximum(ell, 1.0e-22), 0.0, 1.0)
            diff = d * end - t - e * y[:, None]
            test(dot(diff, diff), np.full(len(t), end), True, "endpoint to edge")
    return np.sqrt(best[0]), *best[1:]


def measure(w, lo, hi):
    # One known finite upper bound safely culls distant triangle AABBs.
    coarse = np.linspace(lo, hi, 129)
    bound = w.point_gap(coarse).min() + 0.001
    hits = np.all(
        (w.low_tri <= np.maximum(lo, hi) + bound) & (w.high_tri >= np.minimum(lo, hi) - bound), axis=1
    )
    dist, i, s, feature = closest_segment(lo, hi, w.tri[hits])
    x = lo + (hi - lo) * s
    # Independent VTK sample using the nearest point of any triangle.
    witness = w.point_gap(x[None])[0]
    samples = int(np.ceil(np.linalg.norm(hi - lo) / 0.1))
    discrete = w.point_gap(np.linspace(lo, hi, samples + 1)).min()
    assert abs(witness - dist) < 1.0e-5
    assert discrete - 0.05001 <= dist <= discrete + 1.0e-5
    return dist, int(np.flatnonzero(hits)[i]), x, feature, float(witness), float(discrete)


def tests():
    tri = np.array([[[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [0.0, 2.0, 0.0]]])
    for lo, hi, expected in [
        ((0.5, 0.5, -1.0), (0.5, 0.5, 1.0), 0.0),
        ((0.5, 0.5, 1.0), (0.5, 0.5, 2.0), 1.0),
        ((-1.0, -1.0, 0.75), (3.0, -1.0, 0.75), 1.25),
        ((-1.0, 1.0, 0.5), (3.0, 1.0, 0.5), 0.5),
        ((-1.0, 0.0, 0.0), (3.0, 0.0, 0.0), 0.0),
        ((3.0, 0.0, 0.0), (4.0, 0.0, 0.0), 1.0),
    ]:
        for p, q in ((lo, hi), (hi, lo)):
            assert abs(closest_segment(np.array(p), np.array(q), tri)[0] - expected) < 1.0e-10
    d = closest_segment(np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, 2.0]), np.zeros((1, 3, 3)))
    assert abs(d[0] - 1.0) < 1.0e-10


def run():
    tests()
    w, ports, t = scene()
    old = {
        r["id"]: r
        for r in csv.DictReader((P / "results/adapter_screen.csv").open())
        if r["setting"] == "centered0"
    }
    g = ports["rib-2"]
    rows = []
    for i, prev in old.items():
        d = dict(np.load(J / "holds" / (i + "_centered0.npz")))
        x = d["root"]
        a = d["base"][:, 0]
        np.testing.assert_allclose(np.linalg.norm(a), 1.0, atol=1.0e-12, rtol=0.0)
        depart = (g.x + 45.0 - x @ g.normal) / (a @ g.normal)
        assert -1020.0 < depart < 0.0
        for name, r, l, h in [("adapter", 31.5, depart, 20.0), ("shaft", 20.0, -1020.0, 0.0)]:
            dist, face, pt, feature, ref, discrete = measure(w, x + a * l, x + a * h)
            gap = dist - r - 0.5
            ad = name == "adapter"
            coarse = float(prev["coarse_lower_mm"]) if ad else ""
            fine = float(prev["fine_lower_mm"]) if ad else ""
            if ad:
                assert coarse <= gap + 1.0e-5 and fine <= gap + 1.0e-5
            rows.append(
                dict(
                    id=i,
                    entry="rib-2",
                    fixture="centered0",
                    component=name,
                    radius_mm=r,
                    axial_start_mm=l,
                    axial_end_mm=h,
                    triangle_index=face,
                    feature=feature,
                    closest_axis_point_mm=" ".join(f"{v:.9f}" for v in pt),
                    distance_mm=dist,
                    cad_allowance_mm=0.5,
                    clearance_mm=gap,
                    margin_over_5_mm=gap - 5.0,
                    vtk_witness_error_mm=abs(dist - ref),
                    grid_upper_mm=discrete - r - 0.5,
                    grid_lower_mm=discrete - r - 0.5 - 0.05,
                    prior_4_bound_mm=coarse,
                    prior_32_bound_mm=fine,
                )
            )
            print(i, name, "clearance", gap, "error", abs(dist - ref))
    R.mkdir(exist_ok=True)
    with (R / "axis_clearance.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    run()
