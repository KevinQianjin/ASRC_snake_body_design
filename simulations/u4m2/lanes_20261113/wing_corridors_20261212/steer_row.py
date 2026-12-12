"""Optimise the 12 winch commands and feed at a fixed rib-2 fixture.

Use the tangent of the loaded fixed-winch equilibrium to aim at a different
fastener. These are endpoint candidates. The entry must already be certified
and the complete path including the new motion still requires a fresh check.
"""

from restore import R, np, scene, save
from extension import base
from common import ev
from rear_bound import DenseGuard
from reel_fit import qp, vision, FixedWinch, InspectionPlant, HEAD_COM_MM, local, cho_solve
from passage import gradient
from place_routes import FAILURES
from active_motion import Rejected
import sys


def fit(w, g, t, key, previous=None, trim=False, narrow=False, oval=None):
    p = base() if oval is None else oval
    native = oval is not None
    k = p["steering"][-1]["knots"][-1]
    b = np.array(p["root_frame"])
    x = np.array(k["root_mm"])
    a = b[:, 0]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    winch = FixedWinch(plant)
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
    if previous:
        import json

        path = R / (previous + "_branches.json")
        if trim and (R / (previous + "_trim.json")).exists():
            path = R / (previous + "_trim.json")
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
    history = []
    options = []
    for j in range(14 if native else 32 if trim else 20):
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
            if min(f) < 2.53 or max(f) > 29.94 or m > 26.92:
                raise Rejected("force or M6")
            if plant.geometry_constraints(z).min() < -1.0e-7:
                raise Rejected("internal geometry")
            gaps = guard.static(w, points[:50], F)
            info["gaps_mm"] = list(gaps)
            if min(gaps) < 5.13:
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
        gap = np.r_[-E, 4.0 * (f - 2.63), 4.0 * (29.87 - f), V * 2.3]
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
                4.0 * (29.9 - f),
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
                4.0 * (29.91 - f),
                3.0 * (26.75 - m),
                q * 2.1,
            ]
            if j >= 2:
                steps = np.r_[np.full(12, 8.0 if j < 9 else 3.0), 2.0 if j < 9 else 0.75]
        diff = qp(
            C,
            gap,
            price,
            r,
            -limits,
            np.minimum(limits, np.r_[limits[:12], 48.0 if native else 0.0]),
            steps,
        )
        norm = max(1.0, np.linalg.norm(dr @ diff, axis=1).max() / 23.0)
        delta = diff * (0.88 if j < 5 else 0.6) / norm
        z = z + dz @ delta[:12]
        r += delta
        if np.linalg.norm(delta) < 0.0001:
            break
    save(
        R
        / (
            key
            + (
                "_via_" + p["target_id"] + ".json"
                if native
                else "_narrow.json"
                if narrow
                else "_trim.json"
                if trim
                else "_branches.json"
            )
        ),
        dict(id=key, source=previous or p["target_id"], history=history, options=options),
    )
    return bool(options)


if __name__ == "__main__":
    w, gates, t = scene()
    if sys.argv[1] == "--oval":
        from restore import read_gz, baseline, J

        paths = baseline()
        for f in (J / "receipts").glob("A1-*.json.gz"):
            if not (J / "verified" / (f.name[:-8] + ".json")).is_file():
                continue
            q = read_gz(f)[0]["trace"]
            paths[q["target_id"]] = q
        for pair in sys.argv[2:]:
            target, source = ("A1-" + k for k in pair.split("="))
            q = paths[source]
            assert q["entry_label"] == "oval"
            fit(w, gates["oval"], t, target, trim=True, oval=q)
    elif sys.argv[1] in ("--resume", "--trim", "--narrow"):
        seed = sys.argv[2]
        for key in sys.argv[3:]:
            if fit(
                w, gates["rib-2"], t, key, seed, sys.argv[1] != "--resume", sys.argv[1] == "--narrow"
            ):
                seed = key
    else:
        for key in sys.argv[1:]:
            fit(w, gates["rib-2"], t, key)
