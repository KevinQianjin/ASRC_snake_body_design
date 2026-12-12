"""Controlled tension study. Match the preceding fixed-fixture optimizer with only the upper force reserve parameterized."""
from pathlib import Path
import csv
from functools import lru_cache
from restore import baseline,read_gz
import restore
OUT=Path(__file__).resolve().parent/"results"
PARENT=restore.R
from restore import np, scene, save
from limits import released
from extension import base
from common import ev
from rear_bound import DenseGuard
from reel_fit import qp, vision, FixedWinch, InspectionPlant, HEAD_COM_MM, local, cho_solve
from passage import gradient
from place_routes import FAILURES
from active_motion import Rejected
import sys


@lru_cache(maxsize=1)
def shared():return base()

def fit(w, g, t, key, cap, previous=None, trim=False, narrow=False, oval=None, upward=None, clearance=False, refine_state=None):
    p = upward if upward is not None else shared() if oval is None else oval
    native = oval is not None
    k = p["steering"][-1]["knots"][-1]
    b = np.array(p["root_frame"])
    x = np.array(k["root_mm"])
    a = b[:, 0]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    winch = FixedWinch(plant)
    if upward is not None:
        from refined import Refined
        guard = Refined(g,a,np.array(p["support_mm"]))
    else:
        guard = DenseGuard(g, a, np.array(p["support_mm"]))
    if native:
        from native_clearance import NativeClearance

        guard = NativeClearance(g, a, np.array(p["support_mm"]))
    z0 = np.array(k["z"])
    cmd0 = np.array(k["commands_mm"]).reshape(3, 4) / 1000
    z = z0
    target = t[key]
    r = np.zeros(13)
    r[-1] = np.clip(
        (target["center_mm"] - np.array(t[p["target_id"]]["center_mm"])) @ a + 12.0, -110.0, 0.0
    )
    if native:
        r[-1] = 0.0
    if upward is not None:
        r[-1]=np.clip((target["center_mm"] - np.asarray(t[p["target_id"]]["center_mm"]))@a,-138.,54.)
    if previous:
        import json

        path = PARENT / (previous + "_branches.json")
        if trim and (PARENT / (previous + "_trim.json")).exists():
            path = PARENT / (previous + "_trim.json")
        r0 = json.loads(path.read_text())["options"][-1][0]
        z = np.array(r0["z"])
        cmd0 = np.array(r0["rest"]).reshape(3, 4) / 1000.0
        r[-1] = r0["shift"] + (target["center_mm"] - np.array(t[previous]["center_mm"])) @ a
    limits = np.r_[np.full(12, 450.0), 630.0 if previous else 174.0]
    steps = np.r_[np.full(12, 44.0), 12.0]
    price = np.r_[np.full(12, 0.035), 0.008 if previous else 0.031]
    if trim:
        price = np.r_[np.full(12, 0.010), 0.004]
        steps = np.r_[np.full(12, 32.0), 9.0]
    if refine_state:
        assert released() and trim and upward is not None
        r[-1]=refine_state["shift"]
        cmd0=np.asarray(refine_state["rest"]).reshape(3,4)/1000.
        z=np.asarray(refine_state["z"])
        steps=np.r_[np.full(12,6.),2.]
        price=np.r_[np.full(12,.006),.013]
    history = []
    options = []
    for j in range(17 if upward is not None else 14 if native else 32 if trim else 20):
        cmd = cmd0 + r[:12].reshape(3, 4) * 1.0e-5
        try:
            z, res, _ = winch.solve(z, cmd)
            if res > 2.0e-7:
                raise Rejected("residual")
            winch.tangent(z, cmd)
        except FAILURES as exc:
            history.append(dict(iteration=j, status=str(exc)))
            break

        def pose(zz, dd, shift):
            pts, m, F = local(plant, zz, g, 6.0)
            return pts @ b.T + x + a * shift, b @ F, m, winch.drive.force(zz, dd).ravel()

        points, F, m, f = pose(z, cmd, r[-1])
        loss = vision(w, g, target, F, points[49])
        V = loss(F, points[49])
        info = dict(
            iteration=j,
            shift_mm=float(r[-1]),
            bend=float(m),
            force=[float(min(f)), float(max(f))],
            forces_N=f.tolist(),
            worst_camera_margin=float(min(V)),
        )
        if trim:
            from passage import rims, limiting_faces
            from refined import refined_body

            if native:
                from aperture_motion import body_margin as refined_body
            info["body_mm"] = refined_body(w, points[:50])
            info["rim_mm"] = rims(g, points).tolist()
            faces = limiting_faces(w, g, points[49], F)[2]
            info["probe_plane_mm"] = float(min(faces, default=15.0))
        try:
            if min(f) < 2.53 or max(f) > (cap - .06) or (not released() and m > 26.92):
                raise Rejected("force or M6")
            if plant.geometry_constraints(z).min() < -1.0e-7:
                raise Rejected("internal geometry")
            gaps = guard.static(w, points[:50], F)
            info["gaps_mm"] = list(gaps)
            if min(gaps) < 5.13 or (refine_state and min(gaps[:2]) < 5.335):
                raise Rejected("planning margin")
            info["standoff_mm"] = ev(w, g, target, points[:50], F).tolist()
            options.append([dict(z=z.tolist(), rest=(1000 * cmd).ravel().tolist(), shift=float(r[-1]))])
            info["status"] = "endpoint eligible"
        except FAILURES as e:
            info["status"] = str(e)
        history.append(info)
        print(
            key,
            j,
            round(r[-1], 2),
            round(min(V), 3),
            info["status"],
            np.round(info.get("gaps_mm", []), 2),
            flush=True,
        )
        if len(options) >= 2:
            break
        eps = 1.0e-7
        grad = winch.drive.energy(z, cmd)[1]
        G = np.column_stack(
            [(winch.drive.energy(z, cmd + e.reshape(3, 4))[1] - grad) / eps for e in np.eye(12) * eps]
        )
        dz = -cho_solve(winch.factor, G) * 1.0e-5
        h = 0.0002
        results = [
            pose(z + dz @ u[:12], cmd + u[:12].reshape(3, 4) * 1.0e-5, r[-1] + u[-1])
            for u in np.eye(13) * h
        ]

        def deriv(i, v):
            return (np.stack([q[i] for q in results], axis=-1) - v[..., None]) / h

        dr = deriv(0, points)
        df = deriv(3, f)
        dm = (np.array([q[2] for q in results]) - m) / h
        dv = np.column_stack([(loss(q[1], q[0][49]) - V) / h for q in results])
        D, E = gradient(w, g, points, dr, m, dm, 5.8)
        D[-1] *= 6
        E[-1] *= 6
        C = np.vstack((D, 4.0 * df, -4.0 * df, dv * 2.3))
        gap = np.r_[-E, 4.0 * (f - 2.63), 4.0 * (cap - .13 - f), V * 2.3]
        if trim:
            # Use the active face and exact rim margins, avoiding forces from
            # the older enlarged corner proxy in a nearly tangent passage.
            from passage import rims, limiting_faces
            from refined import refined_body

            if native:
                from aperture_motion import body_margin as refined_body

            def margins(P):
                return np.r_[rims(g, P), refined_body(w, P[:50])]

            jac = np.column_stack(
                [
                    (margins(points + h * v) - margins(points - h * v)) / (2 * h)
                    for v in dr.transpose(2, 0, 1)
                ]
            )
            L = margins(points)
            u, pt, val = limiting_faces(w, g, points[49], F)
            dfm = np.stack([(q[1] - F) / h for q in results], axis=2)
            dprobe = np.einsum("nl,kla,nk->na", u, dfm, pt - points[49]) - (u @ F.T) @ dr[49]
            q = V.copy()
            q[:20] += 0.50
            q[20:30] += 0.40
            q[-18:] += 0.50
            C = np.vstack((4.0 * jac, 4.0 * dprobe, 4.0 * df, -4.0 * df, -4.0 * dm, dv * 1.9))
            gap = np.r_[
                4.0 * (L - 5.45),
                4.0 * (val - 5.72),
                4.0 * (f - 2.58),
                4.0 * (cap - .10 - f),
                4.0 * (26.75 - m),
                q * 1.9,
            ]
        if narrow:
            # Use smaller trust regions as the pose approaches simultaneous
            # body and head contact. Check the exact 5 mm rule on every output.
            q = V.copy()
            q[:20] += 0.62
            q[20:30] += 0.55
            q[-18:] += 0.72
            C = np.vstack((12.0 * jac, 2.0 * dprobe, 4.0 * df, -4.0 * df, -3.0 * dm, dv * 2.1))
            gap = np.r_[
                12.0 * (L - 5.17),
                2.0 * (val - 5.46),
                4.0 * (f - 2.555),
                4.0 * (cap - .09 - f),
                3.0 * (26.75 - m),
                q * 2.1,
            ]
            if j >= 2:
                steps = np.r_[np.full(12, 8.0 if j < 9 else 3.0), 2.0 if j < 9 else 0.75]
        if clearance:
            # Preserve the same final checks. Put greater weight on clearing
            # the nearest faces during fitting when two stops nearly meet.
            assert upward is not None and trim and cap==np.inf
            q=V.copy()
            q[:20]+=.66
            q[20:30]+=.55
            q[30:35]+=.46
            q[-18:]+=.82
            C=np.vstack((10*jac,12*dprobe,6*df,-6*df,-9*dm,3*dv))
            gap=np.r_[10*(L-5.31),12*(val-5.43),6*(f-2.59),
                6*(cap-f),9*(26.83-m),3*q]
            if j>=3:
                steps=np.r_[np.full(12,9. if j<9 else 3.5),2.1 if j<9 else .85]
        if released():
            # All trim variants place the single M6 derivative immediately
            # before the camera rows. Remove that objective, retaining optics.
            assert trim and upward is not None and np.isposinf(cap)
            row=len(gap)-len(V)-1
            assert np.allclose(C[row],-(9. if clearance else 3. if narrow else 4.)*dm)
            C=np.delete(C,row,axis=0)
            gap=np.delete(gap,row)
        if refine_state:
            # Start at the previous static solution. Move the limiting
            # probe faces out of the quarter-millimetre motion reserve.
            q=V.copy()
            q[:20]+=.66
            q[20:30]+=.55
            q[30:35]+=.4
            q[-18:]+=.83
            C=np.vstack((9*jac,11*dprobe,9*df,-9*df,5*dv))
            gap=np.r_[9*(L-5.39),11*(val-5.55),9*(f-2.58),9*(cap-f),5*q]
        if cap==np.inf:
            # Omit the 12 upper force penalties entirely. Trust regions are incremental.
            mask=np.isposinf(gap)
            assert mask.sum()==12 and np.isfinite(gap[~mask]).all()
            gap=gap[~mask]
            C=C[~mask]
        diff = qp(
            C,
            gap,
            price,
            r,
            -limits,
            np.minimum(limits, np.r_[limits[:12], 56.0 if upward is not None else 48.0 if native else 0.0]),
            steps,
        )
        norm = max(1.0, np.linalg.norm(dr @ diff, axis=1).max() / 23.0)
        delta = diff * (0.88 if j < 5 else 0.6) / norm
        z = z + dz @ delta[:12]
        r += delta
        if np.linalg.norm(delta) < 0.0001:
            break

    return dict(id=key,M6_limit_deg=None if released() else 27.,source=previous or p["target_id"],port=g.label,upper_N=None if cap==np.inf else cap,history=history,options=options)

def seeds():
    targets={r["id"] for r in csv.DictReader((PARENT/"open_targets.csv").open())}
    selection={}
    for row in csv.DictReader((PARENT/"branch_trials.csv").open()):
        k=row["id"]
        if k in targets and (k.startswith("A1") or row["trial"].endswith("_branches.json")):
            selection[k]=row
    assert set(selection)==targets and len(targets)==24
    return selection

def source_paths():
    paths=baseline()
    for q in read_gz(PARENT/"receipts.json.gz"):
        r=q["trace"]
        paths[r["target_id"]]=r
    assert len(paths)==144
    return paths

def batch(caps,ids):
    w,ports,t=scene()
    sources=seeds()
    paths=source_paths()
    if not ids:
        ids=[i for i in ("A1-024","A1-052","A1-056","A2-030","A2-033","A1-028","A1-032","A1-048","A2-036")]+[i for i in sorted(sources) if i not in ("A1-024","A1-052","A1-056","A2-030","A2-033","A1-028","A1-032","A1-048","A2-036")]
    for cap in caps:
        for key in ids:
            src=sources[key]["seed"]
            dst=OUT/"fixed"/f"{key}_{cap:g}N.json"
            if dst.exists():continue
            is_oval=key.startswith("A1")
            if is_oval:
                result=fit(w,ports["oval"],t,key,cap,trim=True,oval=paths[src])
            else:
                assert src=="A2-027"
                result=fit(w,ports["rib-2"],t,key,cap,previous=src)
            save(dst,result)
            print("Completed",key,cap,len(result["options"]),result["history"][-1]["status"],flush=True)

if __name__=="__main__":
    batch([float(k) for k in sys.argv[1].split(",")],sys.argv[2:])
