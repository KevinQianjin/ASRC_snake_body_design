"""Retain the withdrawal algorithm from wing_access_20261211/retrieval.py.
The locked-length fallback keeps the actual finite force without an upper
cutoff. Per-step trust regions remain local numerical controls.
"""
from limits import J,save,np,released
import retrieval
from collections import Counter
from retrieval import (InspectionPlant,HEAD_COM_MM,FixedWinch,NativeClearance,
    candidate,rankfeed,store_path,sensitivity,local,fit_exit,correct,FAILURES,Rejected)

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
        C, need = retrieval.constraints(w, g, points, dr, p["bend"], dm, 6.15 if circle else 8.6)
        if released():
            # This mode uses passage.gradient, which appends two M6 objectives.
            from passage import gradient
            assert retrieval.constraints is gradient
            assert np.allclose(C[-2],-1.9*dm) and np.allclose(C[-1],-dm)
            C,need=C[:-2]*wall_weight,need[:-2]*wall_weight
        else:
            C[-1] *= bend_weight
            need[-1] *= bend_weight
            C[:-1] *= wall_weight
            need[:-1] *= wall_weight
        A, err = (
            retrieval.align_circle(g, points, dr, axis, horizon)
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
        step = retrieval.solve_step(f, H, Jf, points, dr, base_step, A, err, C, need, retreat, feed_weight)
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
                    if actual.min() < 2.53 or not np.isfinite(actual).all():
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
            if not released() and q["bend"] > 26.92:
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
