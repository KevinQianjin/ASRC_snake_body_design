"""Local rod-on-bore-exit-edge contact submodel for the M5 hub rings (Evening 2 Dec 2026).

Purpose (1 Dec handoff, Priority 1, first stage): resolve the contact pressure and the
sub-surface stress where the Ø1.80 mm NiTi backbone bears on the bore exit edge of the M5
PA12 hub rings (`ring_0` +z edge, `ring_1` -z edge), for edge radii r_e = 0.05 ... 2 mm.

Model
-----
* Geometry is taken from the 1 Dec ring-frame contact export
  (`../evening_20261201/results/*contact_loads*.jsonl`): rod centre-line points of the active
  contact samples (their difference gives the local rod axis direction) and the contact force
  resultant on the ring. Bore radius 4.20 mm, exit faces at |z| = 1.525 mm in the ring frame,
  rod radius 0.90 mm (all as in the coupled model and the CAD check of 1 Dec).
* The bore exit edge is an axisymmetric rounded corner: quadrant {rho >= R_b, z <= z_f}
  rounded with radius r_e (exact signed-distance function). r_e = 0 is the archived sharp edge.
* For each r_e, the straight rod (fixed axis direction) is translated along the contact normal
  until it just touches the rounded edge; the contact normal n, the touch point and the
  tangent-plane gap function g(x, y) between the undeformed rod cylinder and the rounded edge
  are computed exactly by ray casting along n (no Hertz curvature approximation).
* The normal contact problem is solved on the tangent plane with a half-space boundary-element
  method (Love's uniform-rectangle influence coefficients, FFT convolution, Polonsky-Keer
  conjugate-gradient, force control). Composite modulus E* from PA12 (E = 1530 MPa, nu = 0.4,
  repository value) and NiTi (E = 40 GPa, nu = 0.33, coupled-model value). Frictionless.
* Sub-surface stress in the PA12 is obtained by superposing Boussinesq point-load solutions
  (PA12 nu = 0.4) of the converged cell forces, along the depth line under the pressure peak
  and on a 3D cloud for the 0.5 mm hemisphere average.
* The contact force per ring is the resolved sharp-edge force of the 1 Dec export (held fixed
  over r_e: conservative), and alternatively scaled with the 30 Nov edge-radius re-solves
  (r_e 0.25 mm: -13.3 %, 0.5 mm: -21 % for ring_0; see README).

Limitations (also in README): linear elastic half-space idealisation; it is only valid when
the contact semi-width is small compared with r_e (the ratio a/r_e is reported, and results
with a/r_e > 0.5 are flagged as invalid lower bounds); no plasticity, creep, friction,
rod curvature or wear; no PA12 strength data for the printed lot.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

R_BORE = 4.2          # mm
Z_FACE = 1.525        # mm (ring band half-height)
R_ROD = 0.9           # mm
E_PA12, NU_PA12 = 1530.0, 0.40
E_NITI, NU_NITI = 40000.0, 0.33
E_STAR = 1.0 / ((1 - NU_PA12 ** 2) / E_PA12 + (1 - NU_NITI ** 2) / E_NITI)


# ----------------------------------------------------------------------------- geometry
def sdf_material(P, r_e, z_f=Z_FACE, R_b=R_BORE):
    """Signed distance to the PA12 ring corner {rho >= R_b, z <= z_f} rounded with r_e.
    Negative inside the material."""
    rho = np.hypot(P[..., 0], P[..., 1])
    u = rho - R_b - r_e
    v = z_f - P[..., 2] - r_e
    inside = (u >= 0) & (v >= 0)
    d_out = np.hypot(np.minimum(u, 0), np.minimum(v, 0))
    d_in = -np.minimum(u, v)
    return np.where(inside, d_in, d_out) - r_e


def contact_frame(axis_pt, t, r_e):
    """Touch the straight rod (axis through axis_pt, direction t) on the rounded edge.
    Returns contact point X0, unit normal n (from PA12 into rod), shifted rod axis point."""
    Rc, zc = R_BORE + r_e, Z_FACE - r_e
    phi0 = math.atan2(axis_pt[1], axis_pt[0])
    best = None
    for span, n_pts in ((0.6, 2001), (0.002, 2001)):
        lo = phi0 if best is None else best
        phis = np.linspace(lo - span, lo + span, n_pts)
        C = np.stack([Rc * np.cos(phis), Rc * np.sin(phis), np.full_like(phis, zc)], 1)
        w = C - axis_pt
        perp = w - np.outer(w @ t, t)
        dist = np.linalg.norm(perp, axis=1)
        best = phis[np.argmin(dist)]
    C = np.array([Rc * math.cos(best), Rc * math.sin(best), zc])
    w = C - axis_pt
    Q = axis_pt + (w @ t) * t                     # closest point on rod axis
    n = (Q - C) / np.linalg.norm(Q - C)
    X0 = C + r_e * n
    axis_new = X0 + R_ROD * n                     # rod axis passes through here after the shift
    # n must lie in the fillet quadrant: inward radially and +z (towards the free side)
    er = np.array([math.cos(best), math.sin(best), 0.0])
    n_r, n_z = float(n @ er), float(n[2])
    return X0, n, axis_new, {"phi_deg": math.degrees(best), "n_radial": n_r, "n_axial": n_z,
                             "normal_angle_from_radial_deg": math.degrees(math.atan2(n_z, -n_r))}


def gap_function(X0, n, axis_pt, t, r_e, X, Y):
    """Exact separation along n between the rod cylinder (on +n side) and the rounded edge."""
    e1 = t - (t @ n) * n
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    P = X0 + X[..., None] * e1 + Y[..., None] * e2
    # rod: |(P + s n - A) x t| = R_ROD, smallest s
    d = P - axis_pt
    dp = d - (d @ t)[..., None] * t
    nperp = n - (n @ t) * t
    a = nperp @ nperp
    b = 2 * (dp @ nperp)
    c = np.einsum("...i,...i", dp, dp) - R_ROD ** 2
    disc = b * b - 4 * a * c
    s_rod = np.where(disc >= 0, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), 10.0)
    # edge: first crossing of sdf_material = 0 going along -n from P
    s_grid = -np.linspace(0, 3.0, 3001)
    best = np.full(X.shape, 3.0)
    prev_s = np.zeros(X.shape)
    prev_v = sdf_material(P, r_e)
    found = prev_v <= 0
    best[found] = 0.0
    # the edge is saddle-shaped (convex 1/r_e in the meridian, concave -1/R_b in the hoop), so
    # the tangent plane can lie inside the material away from X0: march along +n to the exit
    inside0 = np.where(found & (np.abs(X) + np.abs(Y) > 0))
    if inside0[0].size:
        Pq = P[inside0]
        lo = np.zeros(len(Pq))
        hi = np.full(len(Pq), 1e-4)
        for _ in range(60):
            still = sdf_material(Pq + hi[:, None] * n, r_e) <= 0
            if not still.any():
                break
            hi = np.where(still, 2 * hi, hi)
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            inside = sdf_material(Pq + mid[:, None] * n, r_e) <= 0
            lo = np.where(inside, mid, lo)
            hi = np.where(inside, hi, mid)
        best[inside0] = -0.5 * (lo + hi)
    for s in s_grid[1:]:
        v = sdf_material(P + s * n, r_e)
        hit = (~found) & (v <= 0)
        if hit.any():
            lo, hi = prev_s[hit], np.full(hit.sum(), s)
            Pp = P[hit]
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                vm = sdf_material(Pp + mid[:, None] * n, r_e)
                inside = vm <= 0
                hi = np.where(inside, mid, hi)
                lo = np.where(inside, lo, mid)
            best[hit] = -0.5 * (lo + hi)
            found |= hit
        prev_s[:] = s
        if found.all():
            break
    g = s_rod + best
    return np.minimum(g, 5.0), e1, e2


# ----------------------------------------------------------------------------- BEM contact
def love_kernel(N, dx, dy):
    """Displacement at cell centres due to unit uniform pressure on a dx*dy cell, compliance 1/(pi E*)."""
    i = np.arange(-N + 1, N)
    x = i[:, None] * dx + 0 * i[None, :]
    y = 0 * i[:, None] + i[None, :] * dy
    a, b = dx / 2, dy / 2

    xp, xm, yp, ym = x + a, x - a, y + b, y - b

    def term(u, v):  # u * ln(v + sqrt(u^2+v^2))
        r = np.hypot(u, v)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(np.abs(u) > 0, u * np.log(np.where(np.abs(u) > 0, v + r, 1.0)), 0.0)

    K = (term(xp, yp) - term(xp, ym) - term(xm, yp) + term(xm, ym)
         + term(yp, xp) - term(yp, xm) - term(ym, xp) + term(ym, xm))
    return K / (math.pi * E_STAR)


def solve_contact(h, dx, dy, F, tol=1e-9, itmax=3000):
    """Polonsky-Keer CG, force control. h: initial gap (mm). Returns pressure (MPa) and approach."""
    N1, N2 = h.shape
    assert N1 == N2
    N = N1
    K = love_kernel(N, dx, dy)
    Kp = np.zeros((2 * N, 2 * N))
    Kp[: 2 * N - 1, : 2 * N - 1] = K
    Kf = np.fft.rfft2(np.roll(np.roll(Kp, -(N - 1), 0), -(N - 1), 1))

    def conv(p):
        pp = np.zeros((2 * N, 2 * N))
        pp[:N, :N] = p
        return np.fft.irfft2(np.fft.rfft2(pp) * Kf, s=(2 * N, 2 * N))[:N, :N]

    A = dx * dy
    p = np.where(h < h.min() + 1e-3 * (h.max() - h.min() + 1e-12), 1.0, 0.0)
    p *= F / (A * p.sum())
    G_old, delta = 1.0, 0
    t = np.zeros_like(p)
    for it in range(itmax):
        u = conv(p)
        g = u + h
        S = p > 0
        g_bar = g[S].mean()
        g = g - g_bar
        G = (g[S] ** 2).sum()
        t = np.where(S, g + delta * (G / G_old) * t, 0.0)
        G_old = G
        r = conv(t)
        r = r - r[S].mean()
        denom = (r[S] * t[S]).sum()
        tau = (g[S] * t[S]).sum() / denom if denom != 0 else 0.0
        p_old = p.copy()
        p = p - tau * t
        p[p < 0] = 0.0
        Iol = (p == 0) & (g < 0)
        delta = 0 if Iol.any() else 1
        p[Iol] = p[Iol] - tau * g[Iol]
        p *= F / (A * p.sum())
        err = A * np.abs(p - p_old).sum() / F
        if err < tol and it > 5:
            break
    u = conv(p)
    approach = float(np.mean((u + h)[p > 0]))
    return p, approach, it + 1, float(err)


# ----------------------------------------------------------------------------- sub-surface stress
def boussinesq_stress(P, xs, ys, pts, nu=NU_PA12):
    """Stress (MPa, compression negative) at points pts (M,3; z>0 depth) from normal point
    forces P (N) at surface points (xs, ys). Returns (M, 6): sxx syy szz sxy sxz syz."""
    out = np.zeros((len(pts), 6))
    for k, (x0, y0, z) in enumerate(pts):
        x = x0 - xs
        y = y0 - ys
        r2 = x * x + y * y
        rho2 = r2 + z * z
        rho = np.sqrt(rho2)
        r2s = np.where(r2 > 1e-30, r2, 1e-30)
        c = P / (2 * math.pi)
        A1 = (1 - 2 * nu) / r2s
        sxx = c * (A1 * ((1 - z / rho) * (x * x - y * y) / r2s + z * y * y / rho ** 3) - 3 * z * x * x / rho ** 5)
        syy = c * (A1 * ((1 - z / rho) * (y * y - x * x) / r2s + z * x * x / rho ** 3) - 3 * z * y * y / rho ** 5)
        szz = -3 * P * z ** 3 / (2 * math.pi * rho ** 5)
        sxy = c * (A1 * ((1 - z / rho) * x * y / r2s - x * y * z / rho ** 3) - 3 * x * y * z / rho ** 5)
        sxz = -3 * P * x * z * z / (2 * math.pi * rho ** 5)
        syz = -3 * P * y * z * z / (2 * math.pi * rho ** 5)
        out[k] = [sxx.sum(), syy.sum(), szz.sum(), sxy.sum(), sxz.sum(), syz.sum()]
    return out


def von_mises(s):
    sxx, syy, szz, sxy, sxz, syz = s.T
    return np.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2) + 3 * (sxy ** 2 + sxz ** 2 + syz ** 2))


def strain_from_stress(s, E=E_PA12, nu=NU_PA12):
    sxx, syy, szz, sxy, sxz, syz = s.T
    exx = (sxx - nu * (syy + szz)) / E
    eyy = (syy - nu * (sxx + szz)) / E
    ezz = (szz - nu * (sxx + syy)) / E
    g = (1 + nu) / E
    return np.stack([exx, eyy, ezz, g * sxy, g * sxz, g * syz], 1)


def principal(e6):
    exx, eyy, ezz, exy, exz, eyz = e6
    M = np.array([[exx, exy, exz], [exy, eyy, eyz], [exz, eyz, ezz]])
    return np.linalg.eigvalsh(M)


# ----------------------------------------------------------------------------- driver
def hertz_estimate(F, r_e, tilt_rad, kappa_rod=0.0):
    """Approximate elliptical Hertz (rod curvature 1/R_ROD normal to its axis, edge 1/r_e in the
    meridian, -1/R_b in the hoop). Used only to size the BEM window."""
    k_rod = np.array([[0.0, 0], [0, 1 / R_ROD]])      # (along-axis, across-axis)
    c, s = math.cos(tilt_rad), math.sin(tilt_rad)
    # edge curvature tensor in the (rod-axis, across) basis, meridian at angle tilt to the axis
    Km = np.array([[1 / r_e, 0], [0, -1 / R_BORE]])
    Rm = np.array([[c, -s], [s, c]])
    k_edge = Rm @ Km @ Rm.T
    Kt = k_rod + k_edge - np.array([[kappa_rod, 0], [0, 0]])
    ev = np.linalg.eigvalsh(Kt)
    A_, B_ = 0.5 * ev.min(), 0.5 * ev.max()
    Re = 0.5 / math.sqrt(max(A_ * B_, 1e-12))
    a_eq = (3 * F * Re / (4 * E_STAR)) ** (1 / 3)
    e_ratio = (B_ / max(A_, 1e-9)) ** (2 / 3)        # approx a/b
    a = a_eq * math.sqrt(e_ratio)
    b = a_eq / math.sqrt(e_ratio)
    p0 = 3 * F / (2 * math.pi * a * b)
    return {"A": A_, "B": B_, "a": a, "b": b, "p0": p0}


def run_case(rec, ring, r_e, F, N, win_scale=1.0):
    """One (ring, edge radius, grid) case; returns a result dict."""
    pts = np.array(rec["rod_point_local_mm"])
    flip = rec["surface_point_local_mm"][0][2] < 0      # ring_1: -z exit edge -> mirror to +z
    if flip:
        pts = pts * np.array([1, 1, -1])
    t = pts[-1] - pts[0]
    t /= np.linalg.norm(t)
    axis_pt = pts.mean(0)
    tilt = math.degrees(math.acos(abs(t[2])))
    X0, n, axis_new, info = contact_frame(axis_pt, t, r_e)
    he = hertz_estimate(F, r_e, math.radians(tilt))
    t0 = time.time()
    # pass 1 (coarse, generous window from the rough Hertz size) -> contact extent;
    # pass 2: window = 1.4 x the coarse contact half-extent, so N cells resolve the contact itself
    L = 2.2 * max(he["a"], he["b"], 0.02)
    for pass_ in (0, 1):
        n_grid = 64 if pass_ == 0 else N
        dx = 2 * L / n_grid
        xs = (np.arange(n_grid) - (n_grid - 1) / 2) * dx
        X, Y = np.meshgrid(xs, xs, indexing="ij")
        g, e1, e2 = gap_function(X0, n, axis_new, t, r_e, X, Y)
        p, approach, iters, err = solve_contact(g, dx, dx, F)
        if pass_ == 0:
            S0 = p > 0
            L = win_scale * 1.4 * (max(np.abs(X[S0]).max(), np.abs(Y[S0]).max()) + dx)
    A = dx * dx
    S = p > 0
    # contact extents
    xa = np.abs(X[S]).max() + dx / 2
    ya = np.abs(Y[S]).max() + dx / 2
    i0 = np.unravel_index(np.argmax(p), p.shape)
    x0, y0 = X[i0], Y[i0]
    a_char = math.sqrt(S.sum() * A / math.pi)
    # depth profile under the peak
    depths = np.linspace(max(1.5 * dx, 0.02 * a_char), 3.0 * a_char, 60)
    s_line = boussinesq_stress(p[S] * A, X[S], Y[S], np.stack([np.full_like(depths, x0), np.full_like(depths, y0), depths], 1))
    vm = von_mises(s_line)
    k = int(np.argmax(vm))
    # 0.5 mm hemisphere average (strain), PA12 side, centred at the pressure peak
    rng = np.random.default_rng(0)
    M = 1500
    v = rng.normal(size=(M * 3, 3))
    v[:, 2] = np.abs(v[:, 2])
    v /= np.linalg.norm(v, axis=1)[:, None]
    rr = 0.5 * rng.random(M * 3) ** (1 / 3)
    cloud = v * rr[:, None]
    cloud = cloud[cloud[:, 2] > 2 * dx][:M]
    cloud[:, 0] += x0
    cloud[:, 1] += y0
    s_cloud = boussinesq_stress(p[S] * A, X[S], Y[S], cloud)
    e_mean = strain_from_stress(s_cloud).mean(0)
    pe = principal(e_mean)
    return {
        "ring": ring, "step": rec.get("step"), "r_edge_mm": r_e, "force_N": F, "N": N,
        "window_half_mm": L, "cell_mm": dx, "rod_tilt_deg": tilt, **info,
        "approach_mm": approach, "iterations": iters, "residual": err, "solve_s": time.time() - t0,
        "p_max_MPa": float(p.max()), "p_mean_MPa": float(F / (S.sum() * A)),
        "contact_area_mm2": float(S.sum() * A), "contact_half_extent_mm": [float(xa), float(ya)],
        "a_equiv_mm": a_char, "a_over_r_edge": float(max(xa, ya) / r_e) if r_e > 0 else None,
        "halfspace_valid": bool(r_e > 0 and max(xa, ya) / r_e <= 0.5),
        "vm_max_MPa": float(vm[k]), "vm_max_depth_mm": float(depths[k]),
        "vm_surface_near_MPa": float(vm[0]),
        "hemi05_mean_strain_principal": [float(x) for x in pe],
        "hemi05_max_abs_principal_pct": float(100 * np.abs(pe).max()),
        "hertz_estimate": he,
        "edge_window_edge_pressure_ratio": float(max(p[0].max(), p[-1].max(), p[:, 0].max(), p[:, -1].max()) / p.max()),
    }


def load_records(paths):
    out = {}
    for f in paths:
        for line in open(f):
            d = json.loads(line)
            for r in d["export_rings"]:
                if r["rod_point_local_mm"]:
                    F = float(np.linalg.norm(r["resultant_local_N"]))
                    r = dict(r, step=d["step"], force_N=F)
                    key = r["ring"]
                    out.setdefault(key, []).append(r)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--loads", nargs="+", required=True)
    ap.add_argument("--step", type=int, default=1843, help="state whose geometry is used")
    ap.add_argument("--radii", type=float, nargs="+", default=[0.05, 0.1, 0.25, 0.5, 1.0, 2.0])
    ap.add_argument("--grids", type=int, nargs="+", default=[64, 128])
    ap.add_argument("--force", choices=["state", "envelope"], default="envelope",
                    help="state: the step's own force; envelope: max force over all loaded states")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    recs = load_records(a.loads)
    with open(a.out, "w") as fo:
        for ring, lst in sorted(recs.items()):
            rec = next(r for r in lst if r["step"] == a.step)
            Fenv = max(r["force_N"] for r in lst)
            F = Fenv if a.force == "envelope" else rec["force_N"]
            for r_e in a.radii:
                for N in a.grids:
                    res = run_case(rec, ring, r_e, F, N)
                    res.update({"geometry_step": a.step, "force_mode": a.force,
                                "force_envelope_N": Fenv, "n_states": len(lst)})
                    fo.write(json.dumps(res) + "\n")
                    fo.flush()
                    print(f"{ring} r_e={r_e:5.2f} N={N:4d} F={F:6.2f} N  pmax={res['p_max_MPa']:8.1f} MPa "
                          f"pmean={res['p_mean_MPa']:7.1f} vm={res['vm_max_MPa']:7.1f}@{res['vm_max_depth_mm']:.3f} "
                          f"a/r={res['a_over_r_edge']:.2f} hemi={res['hemi05_max_abs_principal_pct']:.2f}% "
                          f"it={res['iterations']} {res['solve_s']:.1f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
