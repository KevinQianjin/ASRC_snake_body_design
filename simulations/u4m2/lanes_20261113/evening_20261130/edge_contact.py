"""Evening 2026-11-30: segment-to-bore + bore-edge contact for the coupled body/NiTi model.

Handoff Priority 1 of evening_20261129/HANDOFF.md.  ``EdgeContactModel`` subclasses the archived
``morning_20261127/coupled_nonlinear.CoupledModel`` (the archived file is not edited).  Body
energy, rod energy, calibration (K_locals), ring bands, loads and constants are inherited
unchanged.  Only the contact law, its Hessian assembly and the load continuation are replaced:

1. **Ring solid instead of node-in-band test.**  Each hub ring is modelled as the axisymmetric
   solid ``{rho >= R_BORE, |z| <= half-band}`` in its own corotated frame, with optional
   end-edge fillet radius ``r_edge`` (rounded convex corner = Minkowski sum of the shrunken
   half-strip with a disc).  The rod centre-line gap is ``g = dist(point, ring solid) - R_BB``.
   The distance to a convex set is C1 outside it, so the bore wall, the bore exit edge and the
   ring end face are one smooth contact surface (the archived model has no edge/face at all:
   a node leaving the band stops feeling the ring, which is why its contact states chatter).
2. **Segment (line) contact.**  The penalty energy is integrated along every rod element with
   ``m`` sample points: ``E = sum_j w_j * 0.5 * k_l * min(g_j, 0)^2``, ``w_j = h/m``.  ``k_l`` is a
   *per-length* penalty (N/mm^2), so it does not change with h (the archived per-node penalty does).
3. **Exact ring-rotation gradient.**  Contact torques are mapped to the rotation-vector DOFs
   through the SO(3) left Jacobian (the archived contact gradient used the small-rotation form).
4. **Hessian.** Body columns by *central* difference of the full gradient (the archived forward
   difference left O(10) N/mm noise on ~0.02 N/mm rod modes); rod-rod band by 5-colouring of the
   analytic rod gradient (central); body/rod coupling rows from symmetry of the
   conservative rod+contact energy (H[body, rod] = H[rod, body]^T).
5. **Follower wrenches** (station wrenches rotating with the guide frames) by a homotopy from the
   converged D0-frame solution, blending the wrench frame with mu: 0 -> 1.
6. **Adaptive continuation.**  Contact is active from lambda = 0; omega and wrenches are ramped
   together (as archived), with step halving on Newton failure and a continuation restart from
   the last converged lambda.

Run ``python3.13 edge_contact.py --help``.
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MORNING = HERE.parent / "morning_20261127"
EV29 = HERE.parent / "evening_20261129"
sys.path.insert(0, str(MORNING))
import coupled_nonlinear as CN  # noqa: E402

R_BB, R_BORE, C_RAD = CN.R_BB, CN.R_BORE, CN.C_RAD
RING_IDX = CN.RING_IDX
TOL = 1e-5


def left_jacobian(th):
    t2 = float(th @ th)
    K = np.array([[0.0, -th[2], th[1]], [th[2], 0.0, -th[0]], [-th[1], th[0], 0.0]])
    if t2 < 1e-8:
        return np.eye(3) + 0.5 * K + K @ K / 6.0
    t = math.sqrt(t2)
    return np.eye(3) + (1 - math.cos(t)) / t2 * K + (t - math.sin(t)) / (t2 * t) * (K @ K)


def ring_distance(q, hb, r_edge):
    """Distance from points q (n,3, ring frame) to the ring solid and its gradient d(dist)/dq."""
    Rb, hz = R_BORE + r_edge, hb - r_edge
    rho = np.maximum(np.hypot(q[:, 0], q[:, 1]), 1e-12)
    za = np.abs(q[:, 2])
    sz = np.where(q[:, 2] >= 0, 1.0, -1.0)
    dr, dz = Rb - rho, za - hz
    d0 = np.empty_like(rho); gr = np.empty_like(rho); gz = np.empty_like(rho)
    a = dz <= 0                       # beside the bore wall
    d0[a], gr[a], gz[a] = dr[a], -1.0, 0.0
    b = (~a) & (dr <= 0)              # beyond the end face (outside the bore radius)
    d0[b], gr[b], gz[b] = dz[b], 0.0, 1.0
    c = (~a) & (dr > 0)               # nearest point is the (rounded) bore exit edge
    hc = np.hypot(dr[c], dz[c])
    d0[c], gr[c], gz[c] = hc, -dr[c] / hc, dz[c] / hc
    grad = np.c_[gr * q[:, 0] / rho, gr * q[:, 1] / rho, gz * sz]
    return d0 - r_edge, grad


class EdgeContactModel(CN.CoupledModel):
    def __init__(self, K_locals, ring_z, h=1.0, r_edge=0.0, k_l=2.0e4, m=8, exact_rot=True):
        super().__init__(K_locals, ring_z, h)
        self.r_edge, self.k_l, self.m, self.exact_rot = r_edge, k_l, m, exact_rot
        self.ss = (np.arange(m) + 0.5) / m
        self.w = self.h / m

    def _samples(self, rn):
        return (1 - self.ss)[None, :, None] * rn[:-1, None] + self.ss[None, :, None] * rn[1:, None]

    def contact_terms(self, rn, Rs, ps):
        """Per ring: gaps (ne,m), world force on rod samples dE/dP (ne,m,3)."""
        P = self._samples(rn)
        out = []
        for b, ridx in enumerate(RING_IDX):
            Rk, pk = Rs[ridx], ps[ridx]
            q = (P.reshape(-1, 3) - pk) @ Rk
            d, gd = ring_distance(q, self.ring_half[b], self.r_edge)
            gN = d - R_BB
            pen = np.minimum(gN, 0.0)
            dEdq = (self.w * self.k_l * pen)[:, None] * gd
            out.append((gN.reshape(P.shape[:2]), (dEdq @ Rk.T).reshape(P.shape), P))
        return out

    def grad_rod_only(self, x, R_d1, Rs, ps, contact=True):
        rn = self.rod_nodes(x, R_d1)
        e = np.diff(rn, axis=0)
        le = np.linalg.norm(e, axis=1)
        t = e / le[:, None]
        dt = np.diff(t, axis=0)
        grad_rn = np.zeros_like(rn)
        g_t = np.zeros_like(t)
        c_b = CN.EI / self.h
        g_t[1:] += c_b * dt
        g_t[:-1] -= c_b * dt
        dot_gt = (g_t * t).sum(axis=1, keepdims=True)
        g_e = (g_t - dot_gt * t) / le[:, None] + ((CN.EA / self.h) * (le - self.h))[:, None] * t
        grad_rn[1:] += g_e
        grad_rn[:-1] -= g_e
        g_body = np.zeros(self.n_body)
        if contact:
            for (ridx, (gN, fP, P)) in zip(RING_IDX, self.contact_terms(rn, Rs, ps)):
                if not np.any(gN < 0):
                    continue
                grad_rn[:-1] += ((1 - self.ss)[None, :, None] * fP).sum(1)
                grad_rn[1:] += (self.ss[None, :, None] * fP).sum(1)
                b0 = 6 * (ridx - 1)
                f = fP.reshape(-1, 3)
                g_body[b0:b0 + 3] -= f.sum(0)
                tq = -np.cross(P.reshape(-1, 3) - ps[ridx], f).sum(0)
                if self.exact_rot:
                    th = x[b0 + 3:b0 + 6]
                    tq = left_jacobian(th).T @ tq
                g_body[b0 + 3:b0 + 6] += tq
        g_body[36:39] += grad_rn[-2] + grad_rn[-1]
        return g_body, grad_rn[2:-2].ravel()

    def hessian(self, x, g0, R_d1, W_m12, W_p12, contact=True, follower_wrenches=False):
        nb, n = self.n_body, self.n_tot
        H = np.zeros((n, n))
        xp = x.copy()
        db = 1e-5   # central differences: forward differences left O(10) N/mm noise on ~0.02 N/mm rod modes
        for j in range(nb):
            xp[j] = x[j] + db
            gp = self.grad(xp, R_d1, W_m12, W_p12, contact, follower_wrenches)
            xp[j] = x[j] - db
            gm = self.grad(xp, R_d1, W_m12, W_p12, contact, follower_wrenches)
            H[:, j] = (gp - gm) / (2 * db)
            xp[j] = x[j]
        Rs, ps, _ = self.unpack_body(x[:nb], R_d1)
        dh = 1e-6
        for rem in range(5):
            nodes = np.arange(rem, self.nv, 5)
            for coord in range(3):
                xp[:] = x
                xp[nb + 3 * nodes + coord] += dh
                _, gp_r = self.grad_rod_only(xp, R_d1, Rs, ps, contact)
                xp[nb + 3 * nodes + coord] -= 2 * dh
                _, gm_r = self.grad_rod_only(xp, R_d1, Rs, ps, contact)
                dg = (gp_r - gm_r) / (2 * dh)
                for k in nodes:
                    lo, hi = max(0, k - 2), min(self.nv, k + 3)
                    H[nb + 3 * lo: nb + 3 * hi, nb + 3 * k + coord] = dg[3 * lo: 3 * hi]
        H[:nb, nb:] = H[nb:, :nb].T          # conservative rod + contact energy
        return H

    def energy(self, x, R_d1, Wm, Wp):
        """Total potential (D0-frame wrenches are conservative in these coordinates)."""
        xb = x[:self.n_body]
        Rs, ps, _ = self.unpack_body(xb, R_d1)
        E = sum(self.seg_energy(s, Rs[s], ps[s], Rs[s + 1], ps[s + 1]) for s in range(7))
        E -= Wm @ xb[6 * (CN.G_MINUS_IDX - 1): 6 * CN.G_MINUS_IDX] + Wp @ xb[6 * (CN.G_PLUS_IDX - 1): 6 * CN.G_PLUS_IDX]
        rn = self.rod_nodes(x, R_d1)
        e = np.diff(rn, axis=0); le = np.linalg.norm(e, axis=1); t = e / le[:, None]
        E += 0.5 * CN.EI / self.h * float((np.diff(t, axis=0) ** 2).sum()) + 0.5 * CN.EA / self.h * float(((le - self.h) ** 2).sum())
        for gN, _, _ in self.contact_terms(rn, Rs, ps):
            E += 0.5 * self.w * self.k_l * float((np.minimum(gN, 0.0) ** 2).sum())
        return E

    def newton(self, x, R_d1, Wm, Wp, fol, tol, max_iter=40):
        """Newton; a step is accepted on Armijo decrease of the total potential (D0 wrenches) OR a ||g|| decrease."""
        merit = (lambda xx, gg: float(np.linalg.norm(gg))) if fol else (lambda xx, gg: self.energy(xx, R_d1, Wm, Wp))
        g = self.grad(x, R_d1, Wm, Wp, True, fol)
        f = merit(x, g)
        for _ in range(max_iter):
            if np.max(np.abs(g)) < tol:
                return x, g, True
            H = self.hessian(x, g, R_d1, Wm, Wp, True, fol)
            ok = False
            if not fol:   # conservative: symmetrise and shift to positive definite (modified Newton)
                Hs = 0.5 * (H + H.T)
                lam_min = float(np.linalg.eigvalsh(Hs)[0])
                dmax = float(np.abs(np.diag(Hs)).max())
                shift = 0.0 if lam_min > 1e-13 * dmax else 1e-8 * dmax - lam_min   # only when indefinite
                H = Hs + shift * np.eye(self.n_tot)
            for reg in (0.0, 1e-2, 1.0, 1e2, 1e4):
                try:
                    dx = np.linalg.solve(H + reg * np.eye(self.n_tot) if reg else H, -g)
                except np.linalg.LinAlgError:
                    continue
                slope = float(g @ dx)
                if not fol and slope >= 0:
                    continue
                a = 1.0
                for _ in range(14):
                    xn = x + a * dx
                    try:
                        gg = self.grad(xn, R_d1, Wm, Wp, True, fol)
                        fn = merit(xn, gg)
                    except (ValueError, FloatingPointError):
                        fn = np.inf
                    good = np.isfinite(fn) and ((fn <= f + 1e-4 * a * slope if not fol else fn < f * (1 - 1e-4 * a))
                                                or (np.max(np.abs(g)) < 1e-2 and   # round-off regime only
                                                    np.linalg.norm(gg) < np.linalg.norm(g) * (1 - 1e-4 * a)))
                    if good or (np.isfinite(fn) and np.max(np.abs(gg)) < tol):
                        x, g, f, ok = xn, gg, fn, True
                        break
                    a *= 0.5
                if ok:
                    break
            if not ok:   # merit stalled (contact-set kink / round-off): accept a ||g|| decrease instead
                gn0 = float(np.linalg.norm(g))
                dx = np.linalg.solve(H + 1e-2 * np.eye(self.n_tot), -g)
                a = 1.0
                for _ in range(14):
                    gg = self.grad(x + a * dx, R_d1, Wm, Wp, True, fol)
                    if np.all(np.isfinite(gg)) and np.linalg.norm(gg) < gn0 * (1 - 1e-4 * a):
                        x, g, ok = x + a * dx, gg, True
                        f = merit(x, g)
                        break
                    a *= 0.5
            if not ok:
                return x, g, bool(np.max(np.abs(g)) < tol)
        return x, g, bool(np.max(np.abs(g)) < tol)

    def continuation(self, omega, Wm, Wp, x0=None, lam0=0.0, follower=False, dlam=0.1, dmin=1 / 320):
        """Adaptive load continuation; returns (x, g, converged, n_increments, lam_reached)."""
        x = self.initial_guess(np.zeros(3)) if x0 is None else x0.copy()
        lam, nst = lam0, 0
        while lam < 1.0 - 1e-12:
            lt = min(1.0, lam + dlam)
            xn, g, ok = self.newton(x, CN.exp_so3(lt * omega), lt * Wm, lt * Wp, follower,
                                    TOL if lt >= 1.0 - 1e-9 else 1e-3)
            if ok:
                x, lam, nst = xn, lt, nst + 1
                dlam = min(0.1, dlam * 1.5)
            else:
                dlam *= 0.5
                if dlam < dmin:
                    return x, g, False, nst, lam
        R1 = CN.exp_so3(omega)
        g = self.grad(x, R1, Wm, Wp, True, follower)
        for _ in range(6):   # polish: plain (unsymmetrised, unshifted) Newton while |g| keeps falling
            if np.max(np.abs(g)) <= 1e-7:
                break
            xn = x + np.linalg.solve(self.hessian(x, g, R1, Wm, Wp, True, follower), -g)
            gn = self.grad(xn, R1, Wm, Wp, True, follower)
            if not np.max(np.abs(gn)) < np.max(np.abs(g)):
                break
            x, g = xn, gn
        return x, g, bool(np.max(np.abs(g)) <= TOL), nst, lam

    def grad(self, x, R_d1, W_m12, W_p12, contact=True, follower_wrenches=False):
        mu = getattr(self, "mu", None)
        if follower_wrenches and mu is not None and mu < 1.0:   # blended D0 -> follower station wrenches
            return ((1 - mu) * super().grad(x, R_d1, W_m12, W_p12, contact, False)
                    + mu * super().grad(x, R_d1, W_m12, W_p12, contact, True))
        return super().grad(x, R_d1, W_m12, W_p12, contact, follower_wrenches)

    def follower_homotopy(self, x_d0, omega, Wm, Wp, dmu=0.25, dmin=1 / 256):
        """From a converged D0-frame solution at lambda = 1, blend the station wrenches into the
        follower (guide-frame) wrenches, mu: 0 -> 1.  Returns (x, g, converged, mu_reached)."""
        x, mu = x_d0.copy(), 0.0
        R1 = CN.exp_so3(omega)
        try:
            while mu < 1.0 - 1e-12:
                mt = min(1.0, mu + dmu)
                self.mu = mt
                xn, g, ok = self.newton(x, R1, Wm, Wp, True, TOL if mt >= 1.0 - 1e-9 else 1e-3)
                if ok:
                    x, mu, dmu = xn, mt, min(0.25, dmu * 1.5)
                else:
                    dmu *= 0.5
                    if dmu < dmin:
                        break
            self.mu = mu
            g = self.grad(x, R1, Wm, Wp, True, True)
            for _ in range(6):
                if np.max(np.abs(g)) <= 1e-7:
                    break
                xn = x + np.linalg.solve(self.hessian(x, g, R1, Wm, Wp, True, True), -g)
                gn = self.grad(xn, R1, Wm, Wp, True, True)
                if not np.max(np.abs(gn)) < np.max(np.abs(g)):
                    break
                x, g = xn, gn
        finally:
            self.mu = None
        return x, g, bool(mu >= 1.0 - 1e-9 and np.max(np.abs(g)) <= TOL), mu

    def contact_report(self, x, omega):
        R_d1 = CN.exp_so3(omega)
        Rs, ps, _ = self.unpack_body(x[:self.n_body], R_d1)
        rn = self.rod_nodes(x, R_d1)
        rows = []
        for b, (ridx, (gN, fP, P)) in enumerate(zip(RING_IDX, self.contact_terms(rn, Rs, ps), )):
            f = -fP.reshape(-1, 3)        # force on the rod from the ring
            act = gN.ravel() < 0
            zl = ((P.reshape(-1, 3) - ps[ridx]) @ Rs[ridx])[:, 2]
            rows.append(dict(ring=f"ring_{b}", min_gap_mm=float(gN.min()),
                             force_N=float(np.linalg.norm(f.sum(0))),
                             force_vec_world_N=f.sum(0).tolist(),
                             active_samples=int(act.sum()),
                             contact_z_local_mm=[float(zl[act].min()), float(zl[act].max())] if act.any() else None,
                             band_half_mm=float(self.ring_half[b])))
        return rows


KEEP = ("D1_rot_deg", "rod_axial_force_mean_N", "rod_axial_force_max_abs_N", "sleeve_bond_avg_shear_MPa",
        "max_niti_bending_strain", "max_niti_axial_strain", "sleeve_tip_moment_prox_Nmm", "sleeve_tip_moment_dist_Nmm")


def run_state(model, S, s, follower=False, x0=None):
    """follower=True: D0-frame continuation to lambda = 1, then the D0 -> follower wrench homotopy."""
    t0 = time.monotonic()
    om = S["end_rotvec"][s]; Wm, Wp = S["station_wrench"][s, 0], S["station_wrench"][s, 1]
    x, g, ok, nst, lam = model.continuation(om, Wm, Wp, x0=x0, follower=False)
    mu = None
    if follower and ok:
        x, g, ok, mu = model.follower_homotopy(x, om, Wm, Wp)
    elif follower:
        ok = False
    rep = model.report(x, lam * om)
    cr = model.contact_report(x, lam * om)
    row = {k: rep[k] for k in KEEP} | dict(
        step=int(s), h_mm=model.h, r_edge_mm=model.r_edge, k_l=model.k_l, m=model.m, follower=follower,
        converged=ok, res_inf=float(np.max(np.abs(g))), lam_reached=lam, increments=nst, follower_mu_reached=mu,
        min_gap_mm=min(c["min_gap_mm"] for c in cr), min_gap_ring=min(cr, key=lambda c: c["min_gap_mm"])["ring"],
        total_contact_force_N=float(sum(c["force_N"] for c in cr)), rings=cr, seconds=time.monotonic() - t0)
    return x, row


def short(r):
    return (f"s{r['step']} h={r['h_mm']} re={r['r_edge_mm']} kl={r['k_l']:.0e} fol={int(r['follower'])} "
            f"{'OK ' if r['converged'] else 'FAIL'} lam={r['lam_reached']:.3f} |g|={r['res_inf']:.1e} "
            f"rot={r['D1_rot_deg']:.1f} gap={r['min_gap_mm']:+.4f} {r['min_gap_ring']} F={r['total_contact_force_N']:.2f}N "
            f"eps={r['max_niti_bending_strain']*100:.2f}% N={r['rod_axial_force_mean_N']:+.2f}N "
            f"ring forces={[round(c['force_N'], 2) for c in r['rings']]} t={r['seconds']:.0f}s")


def load(module):
    cal = np.load(MORNING / "results/frame_calibration.npz")
    ring_z = np.load(CN.EV26 / "results/unit_poses.npz")["ring_z"]
    S = dict(np.load(EV29 / f"results/rod_steps_{module}.npz"))
    return cal["K_locals"], ring_z, S


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--module", default="M5", choices=("M5", "M6"))
    p.add_argument("--steps", type=int, nargs="+", required=True)
    p.add_argument("--h", type=float, nargs="+", default=[1.0])
    p.add_argument("--r_edge", type=float, nargs="+", default=[0.0])
    p.add_argument("--k_l", type=float, nargs="+", default=[2.0e4])
    p.add_argument("--follower", action="store_true", help="also run follower-frame station wrenches")
    p.add_argument("--follower_only", action="store_true", help="run only the follower-wrench variant")
    p.add_argument("--legacy_rot", action="store_true", help="small-rotation contact torque (as archived)")
    p.add_argument("--out", required=True, help="JSONL output (appended; finished cases are skipped)")
    a = p.parse_args()
    Kl, rz, S = load(a.module)
    out = Path(a.out)
    done = set()
    if out.exists():
        for l in out.read_text().splitlines():
            r = json.loads(l); done.add((r["step"], r["h_mm"], r["r_edge_mm"], r["k_l"], r["follower"]))
    for h in a.h:
        for re_ in a.r_edge:
            for kl in a.k_l:
                model = EdgeContactModel(Kl, rz, h=h, r_edge=re_, k_l=kl, exact_rot=not a.legacy_rot)
                for s in a.steps:
                    for fol in ((True,) if a.follower_only else (False, True) if a.follower else (False,)):
                        if (s, model.h, re_, kl, fol) in done:
                            continue
                        _, r = run_state(model, S, s, follower=fol)
                        r["module"] = a.module; r["exact_rot"] = not a.legacy_rot
                        print(a.module, short(r), flush=True)
                        with out.open("a") as f:
                            f.write(json.dumps(r, default=float) + "\n")
