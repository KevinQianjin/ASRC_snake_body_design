"""Backward planning from a loaded thermal hold. This module proposes paths only.

The linearized objective fits the *whole projected body and probe* through all
three rim sections. Local signed directions are obtained from CAD closest
points. Only the original adaptive forward / reverse validator can award a hit.
"""

import numpy as np
from common import J, loaded, scene
from active_motion import Rejected
from aperture_motion import corners
from collections import Counter
from control_turn import correct
from native_clearance import centerline_segments, for_rims
from place_routes import FAILURES
from port_study import NativeClearance, save
from rod_catalog import FixedWinch, HEAD_COM_MM, InspectionPlant, make_record
from scipy.linalg import solve
from scipy.optimize import minimize
from native_clearance import chords
import vtk
import argparse

IDS = ["A3-001", "A2-007", "A1-045", "A2-006", "A2-009", "A2-012"]


def nearest(w, points):
    cell, sub, sq = vtk.reference(0), vtk.reference(0), vtk.reference(0.0)
    closest = [0.0, 0.0, 0.0]
    out = np.empty_like(points)
    for k, p in enumerate(points):
        w.locator.FindClosestPoint(p, closest, cell, sub, sq)
        out[k] = closest
    radii = np.linalg.norm(points - out, axis=1)
    return radii, (points - out) / np.maximum(1e-10, radii[:, None])


def local(plant, z, g, extra=0.0):
    n, f, bend, d = make_record(plant, z)
    shell = corners(g.probe, n[-1], f[-1])
    expanded = shell + np.sign((shell - n[-1]) @ f[-1] - [33, 0, 0]) @ f[-1].T * extra
    return np.vstack((n, shell, expanded)), bend[-1], f[-1]


def constraints(w, g, points, dr, m6, dm6, cushion=8.6):
    radii = np.r_[np.full(50, 33.85), np.full(8, 2.0), np.full(8, -5.0)]
    dist, u = nearest(w, points)
    a = [(u[:, None, :] @ dr)[:, 0]]
    c = [dist - radii]
    # Include the three reconstructed sections as planar half-plane obstacles.
    for r in [g, *g.inner_rims]:
        q = points[:58] @ r.basis
        h = r.planes
        v = q[:, 1:] @ h[:, :2].T + h[:, 2]
        k = v.argmax(axis=1)
        axial = q[:, 0] - r.x
        lateral = np.minimum(0, v[np.arange(len(v)), k])
        grad = np.column_stack((axial, lateral[:, None] * h[k, :2])) @ r.basis.T
        l = np.sqrt(axial**2 + lateral**2)
        a.append(((grad / np.maximum(l, 1.0e-8)[:, None])[:, None] @ dr[:58])[:, 0])
        c.append(l - np.r_[np.full(50, 32.0), np.full(8, 1.0)])
    slope = np.vstack(a)
    margin = np.concatenate(c)
    keep = margin < 45
    return np.vstack((slope[keep], -dm6)), np.r_[cushion - margin[keep], m6 - 26.6]


def fit_exit(g, points, dr, axis, clear, horizon=None):
    # Distance to an extruded straight feed, not just the distance to a single
    # crossing point. Oblique feeds enlarge the projected body footprint.
    aa = []
    rr = []
    for r in [g, *g.inner_rims]:
        v = points[:58] @ r.basis
        sel = v[:, 0] - r.x < np.r_[np.full(50, 42.0), np.full(8, 12.0)]
        proj = points[:58][sel]
        jac = dr[:58][sel]
        h = r.planes
        normals = h[:, :2] @ r.basis[:, 1:].T
        alpha = (normals @ axis) / (axis @ r.normal)
        directions = normals - alpha[:, None] * r.normal
        norm = np.linalg.norm(directions, axis=1)
        intercept = h[:, 2] + r.x * alpha
        dist = (proj @ directions.T + intercept) / norm
        i = dist.argmax(axis=1)
        deficit = dist[np.arange(len(i)), i] + np.r_[np.full(50, 32.0), np.full(8, 1.0)][sel] + clear
        deriv = ((directions[i] / norm[i, None])[:, None] @ jac)[:, 0]
        if horizon is not None:
            axial = (r.x - v[sel, 0]) / max(0.05, -axis @ g.normal)
            # Keep the crossing corridor clear now and steer distant sections
            # later, as they approach the access plane.
            weight = np.clip((horizon - axial) / max(20.0, 0.75 * horizon), 0.06, 1.0)
            deriv = deriv * weight[:, None]
            deficit *= weight
        aa.append(deriv)
        rr.append(deficit)
    return np.vstack(aa), np.concatenate(rr)


def align_circle(g, points, dr, axis, horizon):
    # Centre the next portion of the rod at the smallest section. The horizon
    # moves as the carriage withdraws. Only the physical verifier sets gaps.
    r = g.inner_rims[-1]
    local = points[:50] @ r.basis
    direction = axis @ r.basis
    reach = (local[:, 0] - r.x) / direction[0]
    D = r.basis[:, 1:].T - np.outer(direction[1:] / direction[0], r.normal)
    skew = (local[:, 1:] - reach[:, None] * direction[1:]) - r.center[1:]
    importance = 8.0 * np.exp(-(((reach - 22.0) / 54.0) ** 2)) + 0.65 * np.exp(
        -(((reach - 50.0) / horizon) ** 2)
    )
    # The maximum allowable lateral displacement is only a few millimetres.
    # Keep later sections out of the immediate positioning objective.
    v = importance[:, None]
    A = (importance[:, None, None] * (D @ dr[:50])).reshape(-1, 13)
    target = np.clip(skew * v, -14.0, 14.0).ravel()
    return np.vstack((A, -A)), np.r_[target, -target]


def solve_step(f, H, J, points, dr, limit, B, err, C, needs, retreat, weight=0.2):
    n = dr.shape[-1]
    # Penalise motion of the head and body so that control updates are local.
    A = dr[::3].reshape(-1, n)
    lo = np.r_[np.maximum(-limit, 2.75 - f), -28.0]
    hi = np.r_[np.minimum(limit, 29.72 - f), 10.0]
    effort = np.diag(np.r_[np.full(12, 1.4), weight])
    M = np.vstack((0.12 * A, effort))
    desired = np.zeros(len(M))
    desired[-1] = -weight * retreat

    # Piecewise quadratic penalties avoid pulling good sections out of alignment.
    def loss(x):
        e = M @ x - desired
        u = np.maximum(0.0, err + B @ x)
        v = np.maximum(0.0, needs - C @ x)
        return ((e @ e + u @ u + 150.0 * (v @ v)) * 0.5, M.T @ e + B.T @ u - 150.0 * C.T @ v)

    res = minimize(
        loss,
        np.zeros(n),
        method="L-BFGS-B",
        jac=True,
        bounds=list(zip(lo, hi)),
        options={"ftol": 1.0e-11, "maxiter": 250, "gtol": 1e-6, "maxcor": 22},
    )
    return res.x


def sensitivity(plant, z, f, H):
    J = plant.control_jacobian(z)
    return solve(H, -J.T, assume_a="sym"), J


def candidate(plant, winch, g, b, x, z, f, dep):
    rest = winch.drive.inverse(z, f.reshape(3, 4))
    points, angle, frame = local(plant, z, g, 6.0)
    loc = x + dep * b[:, 0]
    return dict(
        z=z,
        tension=f,
        rest=rest * 1000,
        depth=dep,
        points=loc + points @ b.T,
        root=loc,
        frame=b @ frame,
        bend=angle,
    )


def rankfeed(w, guard, p):
    g = guard.gate
    axis = guard.axis
    ns = p["points"][:50]
    shell = p["points"][50:58]
    near = min((ns @ g.normal).min() - 31.5, (shell @ g.normal).min())
    d = max(1.0, (g.x + 30.0 - near) / (-axis @ g.normal))
    body = for_rims(g, centerline_segments(ns, -d * axis), 31.5)
    head = for_rims(g, chords(np.vstack((shell, shell - d * axis))), 0.0)
    if min(body, head) < 5.0:
        return False, [float(body), float(head)], "projected"
    try:
        guard.feed(w, ns, p["frame"], -d * axis)
        return True, [float(body), float(head)], "pass"
    except FAILURES as err:
        return False, [float(body), float(head)], str(err)


def store_path(name, target, g, base, support, path):
    file = J / "proposals" / (name + ".npz")
    file.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        file,
        base=base,
        id=target["id"],
        port=g.label,
        support=support,
        **{key: np.array([p[key] for p in path]) for key in ("z", "tension", "rest", "depth", "root")},
    )
    return file


def walk(
    w,
    g,
    target,
    b,
    x,
    initial,
    name,
    *,
    limit=40,
    base_step=2.5,
    retreat=10.0,
    clear=10.0,
    support=None,
    refresh=5,
    horizon=None,
    feed_weight=0.2,
    bend_weight=1.0,
    circle=False,
    refined=False,
    locked=False,
    bias=0.0,
    resume=None,
    wall_weight=1.0,
):
    axis = b[:, 0]
    support = x - 1020.0 * axis if support is None else np.array(support)
    if refined:
        from refined import Refined

        guard = Refined(g, axis, support)
    else:
        guard = NativeClearance(g, axis, support)
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    winch = FixedWinch(plant)
    path = [candidate(plant, winch, g, b, x, initial["z"], initial["tension"].ravel(), 0.0)]
    if resume:
        prior_data = dict(np.load(J / "proposals" / ("partial_" + resume + ".npz")))
        np.testing.assert_allclose(prior_data["base"], b, atol=1.0e-10)
        for j in range(1, len(prior_data["z"])):
            old = candidate(
                plant,
                winch,
                g,
                b,
                x,
                prior_data["z"][j],
                prior_data["tension"][j],
                prior_data["depth"][j],
            )
            np.testing.assert_allclose(old["root"], prior_data["root"][j], atol=1.0e-8)
            path.append(old)
    H = None
    flags = Counter()
    for it in range(limit + 1):
        p = path[-1]
        z = p["z"]
        f = p["tension"]
        dep = p["depth"]
        points = p["points"]
        ok, pair, why = rankfeed(w, guard, p)
        gaps = guard.static(w, points[:50], p["frame"])
        print(
            name,
            it,
            "depth",
            round(dep, 2),
            "gaps",
            np.round(gaps, 2),
            "exit",
            np.round(pair, 2),
            why,
            "M6",
            round(p["bend"], 1),
        )
        if ok and it > 0:
            store_path(name, target, g, b, support, path)
            flags["candidate"] = 1
            break
        if it == limit:
            break
        if H is None or it % refresh == 0:
            H = plant.hessian(z, f.reshape(3, 4))
        D, Jf = sensitivity(plant, z, f, H)
        eps = 1.0e-4
        samples = [local(plant, z + eps * d, g, 6.0) for d in D.T]
        dr = np.empty((len(points), 3, 13))
        dr[:, :, 12] = axis
        dr[:, :, :12] = ((np.array([s[0] for s in samples]) @ b.T + p["root"] - points) / eps).transpose(
            1, 2, 0
        )
        dm = np.r_[(np.array([s[1] for s in samples]) - p["bend"]) / eps, 0.0]
        C, need = constraints(w, g, points, dr, p["bend"], dm, 6.15 if circle else 8.6)
        C[-1] *= bend_weight
        need[-1] *= bend_weight
        C[:-1] *= wall_weight
        need[:-1] *= wall_weight
        A, err = (
            align_circle(g, points, dr, axis, horizon)
            if circle
            else fit_exit(g, points, dr, axis, clear, horizon)
        )
        if bias:
            # Move away from the near cap and into the free interior during
            # withdrawal. Displacement is a soft objective, not an extra DOF.
            desired = np.clip((np.array([48.0, 124.0]) - points[49, :2]) * 0.23, -11.0, 11.0)
            M = dr[49, :2] * bias
            A = np.vstack((A, M, -M))
            err = np.r_[err, -bias * desired, bias * desired]
        # Clip desired corrections for very large violations to keep a local model.
        err = np.minimum(err, 25.0)
        step = solve_step(f, H, Jf, points, dr, base_step, A, err, C, need, retreat, feed_weight)
        scale = min(1.0, 22.0 / max(1.0, np.max(np.linalg.norm(dr @ step, axis=1))))
        accepted = False
        for fraction in (1.0, 0.5, 0.25, 0.1, 0.04):
            h = scale * fraction * step
            forces = f + h[:12]
            newdep = dep + h[-1]
            guess = z + D @ h[:12]
            try:
                zs = correct(plant, guess, forces, H)
            except FAILURES:
                zs = None
            if zs is None and locked:
                # Beyond a fold in force control, try the original fixed-length
                # equilibrium and keep its actual, unclipped load vector.
                try:
                    cmd = winch.drive.inverse(guess, forces.reshape(3, 4))
                    zs, _, _ = winch.solve(guess, cmd)
                    actual = winch.drive.force(zs, cmd)
                    if actual.min() < 2.53 or actual.max() > 29.93:
                        zs = None
                    else:
                        forces = actual.ravel()
                        flags["locked_step"] += 1
                except FAILURES:
                    zs = None
            if zs is None:
                flags["correction"] += 1
                continue
            if np.max(abs(zs - guess)) > 0.18:
                flags["branch"] += 1
                continue
            q = candidate(plant, winch, g, b, x, zs, forces, newdep)
            if q["bend"] > 26.92:
                flags["M6"] += 1
                continue
            if plant.geometry_constraints(zs).min() < -1e-7:
                flags["geometry"] += 1
                continue
            try:
                margin = guard.static(w, q["points"][:50], q["frame"])
                if min(margin) < (5.34 if circle else 5.4):
                    raise Rejected("reserve")
            except FAILURES as e:
                flags[str(e)] += 1
                continue
            distance = np.linalg.norm(q["points"][:58] - points[:58], axis=1).max()
            if distance > 35:
                flags["jump"] += 1
                continue
            if distance < 0.025:
                flags["stalled"] += 1
                break
            path.append(q)
            accepted = True
            break
        if not accepted:
            flags["no_step"] += 1
            break
    if not flags["candidate"]:
        store_path("partial_" + name, target, g, b, support, path)
    summary = dict(
        id=target["id"],
        label=name,
        port=g.label,
        iterations=it,
        endpoint_exit_gaps_mm=pair,
        endpoint_depth_mm=float(dep),
        status="proposal" if flags["candidate"] else "blocked",
        counts=dict(flags),
    )
    print(summary)
    save(J / "logs" / (name + ".json"), summary)
    return summary


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("ids", nargs="*")
    a.add_argument("--retreat", type=float, default=10.0)
    a.add_argument("--clear", type=float, default=10.0)
    a.add_argument("--step", type=float, default=2.5)
    a.add_argument("--refresh", type=int, default=5)
    a.add_argument("--suffix", default="initial")
    opt = a.parse_args()
    w, ports, t = scene()
    for i in opt.ids or IDS:
        d, s, b, x = loaded(i)
        walk(
            w,
            ports[d["entry"]],
            t[i],
            b,
            x,
            s,
            i + "_" + opt.suffix,
            base_step=opt.step,
            clear=opt.clear,
            retreat=opt.retreat,
            support=d["support_mm"],
            refresh=opt.refresh,
        )
