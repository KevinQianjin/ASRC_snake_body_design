"""Verification of the edge contact submodel (run: python3.13 test_edge_submodel.py)."""
import math
import numpy as np
import edge_submodel as M

ok = True
def check(name, val, ref, tol):
    global ok
    rel = abs(val - ref) / abs(ref)
    flag = rel <= tol
    ok &= flag
    print(f"{'PASS' if flag else 'FAIL'} {name}: {val:.5g} vs {ref:.5g} (rel {rel:.3%}, tol {tol:.0%})")

# 1. BEM vs Hertz, sphere R = 1 mm on flat, F = 20 N (E* of the PA12/NiTi pair)
R, F = 1.0, 20.0
a_h = (3 * F * R / (4 * M.E_STAR)) ** (1 / 3)
p0_h = 3 * F / (2 * math.pi * a_h ** 2)
for N in (64, 128):
    L = 2.2 * a_h
    xs = (np.arange(N) - (N - 1) / 2) * (2 * L / N)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    h = R - np.sqrt(np.maximum(R * R - X * X - Y * Y, 0))
    p, d, it, err = M.solve_contact(h, 2 * L / N, 2 * L / N, F)
    dx = 2 * L / N
    check(f"Hertz sphere p0 (N={N})", p.max(), p0_h, 0.03 if N == 64 else 0.015)
    check(f"Hertz sphere area (N={N})", (p > 0).sum() * dx * dx, math.pi * a_h ** 2, 0.05 if N == 64 else 0.03)
    check(f"Hertz sphere approach (N={N})", d, a_h ** 2 / R, 0.02)
    if N == 128:
        # 2. sub-surface stress on the axis vs Hertz (nu = 0.4 body)
        S = p > 0
        z = np.array([0.3, 0.5, 0.8]) * a_h
        s = M.boussinesq_stress(p[S] * dx * dx, X[S], Y[S], np.stack([np.zeros(3), np.zeros(3), z], 1))
        nu = M.NU_PA12
        sz = -p0_h / (1 + (z / a_h) ** 2)
        sr = -p0_h * ((1 + nu) * (1 - (z / a_h) * np.arctan(a_h / z)) - 0.5 / (1 + (z / a_h) ** 2))
        for i in range(3):
            check(f"Hertz axis sigma_z at z/a={z[i]/a_h:.1f}", s[i, 2], sz[i], 0.02)
            check(f"Hertz axis sigma_r at z/a={z[i]/a_h:.1f}", s[i, 0], sr[i], 0.04)

# 3. rounded-edge SDF: sharp corner and fillet
P = np.array([[M.R_BORE - 0.1, 0, M.Z_FACE + 0.1]])
check("sdf sharp corner", M.sdf_material(P, 0.0)[0], math.hypot(0.1, 0.1), 1e-9)
check("sdf fillet r=0.5 at corner diag", M.sdf_material(np.array([[M.R_BORE, 0, M.Z_FACE]]), 0.5)[0],
      math.hypot(0.5, 0.5) - 0.5, 1e-9)
# 4. tangent-plane gap curvatures on the real ring_0 geometry (state 1,843, r_e = 1 mm):
#    across the rod 1/R_rod - cos(alpha)/rho (saddle: concave hoop), along the rod 1/r_e
recs = M.load_records(["../evening_20261201/results/contact_loads_s1843.jsonl"])
rec = recs["ring_0"][0]
pts = np.array(rec["rod_point_local_mm"]); t = pts[-1] - pts[0]; t /= np.linalg.norm(t)
r_e = 1.0
X0, n, axn, info = M.contact_frame(pts.mean(0), t, r_e)
alpha = math.radians(info["normal_angle_from_radial_deg"])
h = 0.01
xs = np.array([-h, 0.0, h]); X, Y = np.meshgrid(xs, xs, indexing="ij")
g, e1, e2 = M.gap_function(X0, n, axn, t, r_e, X, Y)
rho = M.R_BORE + r_e - r_e * math.cos(alpha)
check("gap curvature across rod", (g[1, 0] + g[1, 2] - 2 * g[1, 1]) / h ** 2, 1 / M.R_ROD - math.cos(alpha) / rho, 0.01)
check("gap curvature along rod", (g[0, 1] + g[2, 1] - 2 * g[1, 1]) / h ** 2, 1 / r_e, 0.01)
check("contact normal perpendicular to rod (|n.t|+1)", abs(float(n @ t)) + 1, 1.0, 1e-9)
print("ALL PASS" if ok else "SOME CHECKS FAILED")
raise SystemExit(0 if ok else 1)
