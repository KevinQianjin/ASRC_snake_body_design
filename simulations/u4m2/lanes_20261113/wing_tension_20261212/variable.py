"""Refit camera and fixture with a bounded 12-force equilibrium.

The gravity Jacobian, nonlinear corrections and exact fixed-winch tests follow
the archived free_pose study. The force cap is a scenario argument. Only full
gravity can generate a saved proposal. All proposals require a motion proof.
"""
from limits import np,save,J,scene,limit as scenario
from limits import released
from fixed import source_paths
from free_pose import pose,gravity_jac,move,linearise
from common import ev
from active_motion import Rejected
from aperture_motion import body_margin
from native_clearance import centerline_segments,for_rims,NativeClearance
from fit_window import fixture as shaft,lens,InspectionPlant,HEAD_COM_MM,FAILURES
from posture import focus,load_constraints
from retrieval import constraints as generic
from rod_catalog import FixedWinch,equilibrium
from collections import Counter
from scipy.linalg import solve
from scipy.optimize import minimize,root
import sys
def project(plant, z, f, F, h, up, trial, w, g, t, H, cap, mode, align=False):
    H, K, D = linearise(plant, z, f, up, trial, F, H)
    center = np.asarray(t["center_mm"])
    eps = 0.00015
    local_poses = [move(center, F, h, xx) for xx in eps * np.eye(6)]
    delta = []
    for R, head in local_poses:
        row = gravity_jac(z, plant.scale, np.ascontiguousarray(R[1]))[0]
        plant.base.gw = up + (row - up) * trial
        delta.append(plant.evaluate(z, f.reshape(3, 4))[1])
    row = gravity_jac(z, plant.scale, np.ascontiguousarray(F[1]))[0]
    plant.base.gw = up + (row - up) * trial
    base = plant.evaluate(z, f.reshape(3, 4))[1]
    D2 = solve(K, -(np.array(delta) - base).T / eps)
    deriv = np.column_stack((D[:, :12], D2, D[:, 12]))
    optics = (focus if mode==1 else lens)(w, g, t, F, h)
    clear = optics(F, h)
    optic_j = (np.array([optics(R, p) for R, p in local_poses]) - clear).T / eps
    ns, angle, b = pose(plant, z, F, h)
    other = [(F, h)] * 12 + local_poses + [(F, h)]
    shapes = [pose(plant, z + eps * d, R, p) for (R, p), d in zip(other, deriv.T)]
    dr = ((np.array([q[0] for q in shapes]) - ns) / eps).transpose(1, 2, 0)
    dm = (np.array([q[1] for q in shapes]) - angle) / eps
    C, need = (load_constraints if mode==1 else generic)(w, g, ns, dr, angle, dm, 7.35)
    if released():
        # posture adds one bend objective before the original one.
        n=2 if mode==1 else 1
        np.testing.assert_allclose(C[-1],-dm,rtol=0.,atol=1.e-10)
        if n==2:np.testing.assert_allclose(C[-2],-5.4*dm,rtol=0.,atol=1.e-10)
        C,need=C[:-n],need[:-n]
    else:
        C[-1] *= 2.8
        need[-1] = (angle - 25.65) * 2.8
    shaft_gap = shaft(g, ns, b, align)
    shaft_j = (np.array([shaft(g, p, r, align) for p, a, r in shapes]) - shaft_gap).T / eps
    C = np.vstack(
        (C, shaft_j, 2.0 * np.column_stack((np.zeros((len(clear), 12)), optic_j, np.zeros(len(clear)))))
    )
    need = np.r_[need, -shaft_gap, -2.0 * clear]
    motion = dr[:50:3].reshape(-1, 19) * 0.042
    W = np.vstack(
        (motion[:, :-1], np.diag(np.r_[np.full(12, 0.24), np.full(3, 0.43), np.full(3, 0.56)]))
    )
    e = np.r_[motion[:, -1], 0.025 * (f - 16.0), np.zeros(6)]
    lo = np.r_[np.maximum(-7.0, 2.56 - f), np.full(3, -6.0), np.full(3, -2.0)]
    hi = np.r_[np.minimum(7.0, cap - .13 - f), np.full(3, 6.0), np.full(3, 2.0)]

    def cost(x):
        u = W @ x + e
        v = np.maximum(0.0, need - C[:, -1] - C[:, :-1] @ x)
        return (0.5 * (u @ u + 13.0 * v @ v), W.T @ u - 13.0 * C[:, :-1].T @ v)

    sol = minimize(
        cost,
        np.zeros(18),
        method="L-BFGS-B",
        jac=True,
        bounds=list(zip(lo, hi)),
        options={"maxiter": 210, "ftol": 1.0e-10, "maxcor": 24},
    )
    R, head = move(center, F, h, sol.x[12:])
    return K, z + deriv @ np.r_[sol.x, 1.0], f + sol.x[:12], R, head, H


def solve_free(w, g, t, plant, seed, window, name, cap, mode, rate=0.28, limit=20, align=False):
    up = seed["root_frame"][1].copy()
    z = seed["z"].copy()
    f = seed["tension"].copy().ravel()
    F = np.asarray(window["frame"])
    h = np.asarray(window["head_mm"])
    plant.orient(seed["root_frame"])
    step = rate
    progress = 0.0
    history = []
    failures = Counter()
    H = None
    rec = dict(
        name=name, M6_limit_deg=None if released() else 27., upper_N=None if cap==np.inf else cap, id=t["id"], port=g.label, history=history, failures=failures, result="unresolved"
    )
    for it in range(limit):
        trial = min(1.0, progress + step)
        K, guess, fc, R, head, H = project(plant, z, f, F, h, up, trial, w, g, t, H, cap, mode, align)

        def obj(y):
            row = gravity_jac(y, plant.scale, np.ascontiguousarray(R[1]))[0]
            plant.base.gw = up + (row - up) * trial
            return plant.evaluate(y, fc.reshape(3, 4))[1]

        try:
            sol = root(
                obj, guess, jac=lambda _: K, method="hybr", options={"xtol": 1.0e-9, "maxfev": 65}
            )
            res = plant.residual(obj(sol.x))
        except FAILURES:
            res = 1.0e7
        if res > 1.0e-7 or np.max(abs(sol.x - guess)) > 0.2:
            failures["correction"] += 1
            step *= 0.52
            H = None
            if step < 0.007:
                break
            continue
        z = sol.x
        f = fc
        F = R
        h = head
        progress = trial
        step = min(rate, step * 1.5)
        ns, angle, b = pose(plant, z, F, h)
        gap = for_rims(g, centerline_segments(ns[:50]), 31.5)
        wall = body_margin(w, ns[:50])
        history.append([round(trial, 4), round(angle, 4), round(gap, 4), round(wall, 4)])
        H = None
        if progress < 1.0:
            continue
        plant.orient(b)
        if (released() or angle <= 27.0) and wall > -0.5 and gap > -1.0:
            # These states must still pass the exact model and optical checks.
            (J / "leads").mkdir(exist_ok=True)
            np.savez_compressed(
                J / "leads" / (name + "_" + str(it) + ".npz"),
                id=t["id"],
                port=g.label,
                z=z,
                tension=f,
                base=b,
                root=ns[0],
                head=h,
                frame=F,
                m6=angle,
            )
        try:
            rec.update(
                progress=progress,
                m6_deg=angle,
                rim_mm=gap,
                wall_mm=wall,
                force_range_N=[f.min(), f.max()],
            )
            if not released() and angle > 27.0:
                raise Rejected("M6_above_limit")
            supp = ns[0] - 1020.0 * b[:, 0]
            if b[:, 0] @ g.normal >= -0.01 or supp @ g.normal <= g.x + 5:
                raise Rejected("axis")
            guard = NativeClearance(g, b[:, 0], supp)
            margins = guard.static(w, ns[:50], F)
            coil = ev(w, g, t, ns[:50], F)
            cmd = FixedWinch(plant).drive.inverse(z, f.reshape(3, 4))
            if align:
                r = g.inner_rims[-1]
                rec["root_offset_mm"] = float(
                    np.linalg.norm(r.line_offset(ns[0], b[:, 0]) @ r.basis - r.center)
                )
                if rec["root_offset_mm"] > 1.0:
                    raise Rejected("off_axis")
            state, reason = equilibrium(plant, z, cmd)
            if state is None:
                raise Rejected(reason)
            if min(margins[:2]) < 5.28:
                raise Rejected("insufficient_sweep_reserve")
            rec.update(result="loaded", gaps_mm=list(margins), coil_mm=coil.tolist())
            (J / "holds").mkdir(exist_ok=True)
            np.savez_compressed(
                J / "holds" / (name + ".npz"), **state, base=b, root=ns[0], port=g.label, id=t["id"]
            )
            break
        except FAILURES as e:
            failures[str(e)] += 1
            rec.update(result=str(e))
        if sum(1 for row in history if row[0] == 1.0) >= 8:
            break
    rec.update(progress=progress)
    save(J / "free" / (name + ".json"), rec)
    print(name, rec["result"], round(progress, 3), history[-1] if history else "no step")
    return rec



def fit_target(w,gates,targets,plant,cap,mode,goal,path,extra=None,label=""):
    g=gates["oval"]
    p=path
    k=p["steering"][-1]["knots"][-1]
    seed=dict(z=np.asarray(k["z"]),tension=np.array(k["tensions_N"]),root_frame=np.array(p["root_frame"]))
    ctr=np.array(targets[goal]["center_mm"])
    F=np.array(k["head_frame"])
    h0=np.array(k["nodes_mm"][-1])
    delta=(ctr-h0)@F
    if mode==1:
        h=h0+ctr-np.array(targets[p["target_id"]]["center_mm"])
    elif mode==2:
        h=ctr-F@np.r_[82.,np.array([6.6,10.1])*F[1,1:]*np.sign((ctr-h0)[1])]
    else:
        h=ctr-F@np.clip(delta,[75.,-7.,-10.],[86.,7.,10.])
    if extra is not None: F,h=extra
    key=f"{goal}_{cap:g}N_{p['target_id']}_{mode}"+label
    if (J/"free"/(key+".json")).exists():return
    try:
        with scenario(cap):
            return solve_free(w,g,targets[goal],plant,seed,dict(head_mm=h,frame=F),key,cap,mode,rate=.55,limit=18)
    except FAILURES as exc:
        save(J/"free"/(key+".json"),dict(id=goal,name=key,upper_N=None if cap==np.inf else cap,result=str(exc)))
        print(key,exc)

def run(caps,modes,pairs):
    w,gs,t=scene()
    paths=source_paths()
    plant=InspectionPlant(HEAD_COM_MM)
    for cap in caps:
        for mode in modes:
            for pair in pairs:
                i,s=pair.split("=")
                fit_target(w,gs,t,plant,cap,mode,"A1-"+i,paths["A1-"+s])
if __name__=="__main__":run([float(i)for i in sys.argv[1].split(",")],[int(i)for i in sys.argv[2].split(",")],sys.argv[3:])
