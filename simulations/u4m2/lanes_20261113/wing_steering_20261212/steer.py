"""Branch from a verified fixture using coupled local force and feed corrections.

All gradient approximations rank candidates only. Use the unchanged original
adaptive forward and backward verifier before reporting a complete route.
"""

import argparse
from setup_study import J, np, scene, save
from common import ev
from retrieval import (
    InspectionPlant,
    HEAD_COM_MM,
    FixedWinch,
    local,
    candidate,
    NativeClearance,
    correct,
    sensitivity,
    constraints,
    FAILURES,
)
from free_pose import vision
from aim_windows import local_triangles
from scipy.optimize import minimize


def limiting_faces(w, g, h, F):
    """Return local supporting planes of the nearest native triangles.

    The separating axes are the three box directions, the triangle normal
    and the nine edge cross products. Unit L1 normalization gives growth in
    the verifier's box inflation variable, measured in millimetres.
    """
    tri, half = local_triangles(w, g.probe, h, F, np.zeros(3), 15.0)
    if not len(tri):
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0)
    edges = tri - np.roll(tri, 1, axis=1)
    I = np.eye(3)
    normals = np.concatenate(
        (
            np.broadcast_to(I, tri.shape),
            np.cross(edges[:, 0], edges[:, 1])[:, None, :],
            np.cross(edges[:, :, None, :], I).reshape(len(tri), 9, 3),
        ),
        axis=1,
    )
    lengths = np.abs(normals).sum(axis=2)
    normals /= np.maximum(lengths[:, :, None], 1.0e-14)
    coords = normals @ tri.transpose(0, 2, 1)
    lo, hi = coords.min(axis=2), coords.max(axis=2)
    gap = np.maximum(lo, -hi) - np.abs(normals) @ half
    gap[lengths < 1.0e-12] = -1.0e10
    k = gap.argmax(axis=1)
    rr = np.arange(len(k))
    best = gap[rr, k]
    keep = np.argsort(best)[:12]
    rows = rr[keep]
    idx = k[keep]
    n = normals[rows, idx] * np.where(lo[rows, idx] >= -hi[rows, idx], 1.0, -1.0)[:, None]
    pt = tri[rows, np.argmin((tri[rows] * n[:, None, :]).sum(axis=2), axis=1)]
    return n, pt @ F.T + h + 33.0 * F[:, 0], best[keep]


def face_jac(w, g, h, F, heads, frames, eps):
    n, pt, val = limiting_faces(w, g, h, F)

    def proj(v, R):
        return (((pt - v) @ R) * n).sum(axis=1)

    jac = np.asarray([proj(v, R) - proj(h, F) for v, R in zip(heads, frames)]).T / eps
    return jac, val


def next_step(w, g, t, plant, b, p, H, target, weight, clamp, reserve):
    z, f = p["z"], p["tension"]
    R = p["frame"]
    ns = p["points"]
    h = ns[49]
    D, _ = sensitivity(plant, z, f, H)
    eps = 0.00008
    shapes = [local(plant, z + d * eps, g, 6.0) for d in D.T]
    frames = np.array([b @ v[2] for v in shapes] + [R])
    dr = np.empty((len(ns), 3, 13))
    dr[:, :, :12] = ((np.array([v[0] for v in shapes]) @ b.T + p["root"] - ns) / eps).transpose(1, 2, 0)
    dr[:, :, 12] = b[:, 0]
    heads = h + eps * dr[49].T
    dm = np.r_[(np.array([v[1] for v in shapes]) - p["bend"]) / eps, 0.0]
    C, need = constraints(w, g, ns, dr, p["bend"], dm, 6.25)
    C[-1] *= 12.0
    need[-1] = 12.0 * (p["bend"] - 26.81)
    A, gap = face_jac(w, g, h, R, heads, frames, eps)
    C = np.vstack((C, 1.45 * A))
    need = np.r_[need, 1.45 * (reserve - gap)]
    loss = vision(w, g, t, R, h)
    v = loss(R, h)
    optic = np.asarray([loss(r, q) - v for r, q in zip(frames, heads)]).T / eps
    center = np.asarray(t["center_mm"])
    ref = (center - h) @ R
    dt = np.asarray([(center - q) @ r - ref for r, q in zip(frames, heads)]).T / eps
    # Weak aim bias prevents stopping exactly on an occluding flange.
    M = np.vstack(
        (0.016 * dr[::6].reshape(-1, 13), np.diag(np.r_[np.full(12, 0.19), 0.025]), 0.095 * dt)
    )
    d = np.r_[np.zeros(len(M) - 3), 0.095 * (target - ref)]
    lo = np.r_[np.maximum(-clamp, 2.557 - f), -14.0]
    hi = np.r_[np.minimum(clamp, 29.89 - f), 14.0]

    def loss_step(x):
        a = M @ x - d
        b1 = np.maximum(0.0, need - C @ x)
        b2 = np.maximum(0.0, -v - optic @ x)
        return (0.5 * (a @ a + weight * b1 @ b1 + b2 @ b2), M.T @ a - weight * C.T @ b1 - optic.T @ b2)

    step = minimize(
        loss_step,
        np.zeros(13),
        jac=True,
        method="L-BFGS-B",
        bounds=list(zip(lo, hi)),
        options={"maxiter": 300, "maxcor": 22, "ftol": 1.0e-12},
    ).x
    step *= min(1.0, 18.0 / max(1.0, np.linalg.norm(dr @ step, axis=1).max()))
    return D, step, ref, v.min(), gap.min(initial=100.0)


def branch(w, g, t, raw, k, name, args):
    b = raw["base"]
    x = raw["root"][0]
    guard = NativeClearance(g, b[:, 0], raw["support"])
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    winch = FixedWinch(plant)
    seed = candidate(plant, winch, g, b, x, raw["z"][k], raw["tension"][k].ravel(), raw["depth"][k])
    path = [seed]
    y = t["center_mm"][1]
    desired = np.r_[81.0, 0.0, 0.0]
    if t["area"] == 1 and (-329.0 < y < -310.0 or 53.0 < y < 67.0):
        sign = 1.0 if y < 0.0 else -1.0
        dc = seed["frame"][1, 1:]
        desired[1:] = sign * dc * np.array([6.6, 10.0]) / np.linalg.norm(dc)
    record = dict(label=name, id=t["id"], port=g.label, history=[], status="open")
    for j in range(args.limit):
        p = path[-1]
        z = p["z"]
        f = p["tension"]
        H = plant.hessian(z, f.reshape(3, 4))
        D, step, ref, margin, gap = next_step(
            w, g, t, plant, b, p, H, desired, args.weight, args.clamp, args.reserve
        )
        print(
            name,
            j,
            "local",
            ref.round(3),
            "M6",
            round(p["bend"], 3),
            "optic",
            round(margin, 3),
            "probe",
            round(gap, 3),
            "max",
            round(np.max(abs(step)), 3),
        )
        row = dict(k=j, sensor_mm=ref.tolist(), m6=p["bend"], proxy_mm=gap, optic=margin)
        record["history"].append(row)
        try:
            ev(w, g, t, p["points"][:50], p["frame"])
            row["view"] = True
            row["gaps"] = guard.static(w, p["points"][:50], p["frame"])
            if min(row["gaps"]) >= 5.27:
                out = {}
                for key, data in raw.items():
                    if key in ["root", "rest", "tension", "depth", "z"]:
                        part = np.array([a[key] for a in path[::-1]]).reshape(-1, *data.shape[1:])
                        out[key] = np.concatenate((part, data[k + 1 :]), axis=0)
                    else:
                        out[key] = data
                out["id"] = t["id"]
                out["depth"] -= out["depth"][0]
                np.savez_compressed(J / "proposals" / (name + ".npz"), **out)
                record.update(status="proposal", steps=len(path) - 1)
                print(name, "FOUND", row["gaps"])
                break
        except FAILURES as e:
            row["reason"] = str(e)
        if np.linalg.norm(step) < 0.002:
            break
        for frac in [1.0, 0.55, 0.25, 0.1, 0.045, 0.016]:
            u = step * frac
            ft = f + u[:12]
            guess = z + D @ u[:12]
            try:
                zs = correct(plant, guess, ft, H)
                if zs is None:
                    cmd = winch.drive.inverse(guess, ft.reshape(3, 4))
                    zs, _, _ = winch.solve(guess, cmd)
                    ft = winch.drive.force(zs, cmd).ravel()
                if ft.min() < 2.535 or ft.max() > 29.916 or np.max(np.abs(zs - guess)) > 0.16:
                    continue
                q = candidate(plant, winch, g, b, x, zs, ft, p["depth"] + u[12])
                if q["bend"] > 26.92 or plant.geometry_constraints(zs).min() < -1.0e-7:
                    continue
                m = guard.static(w, q["points"][:50], q["frame"])
                if min(m) < 5.27:
                    continue
                path.append(q)
                break
            except FAILURES as e:
                row["blocked"] = str(e)
        else:
            break
    if record["status"] == "open" and len(path) > 1:
        out = {}
        for key, data in raw.items():
            if key in ["root", "rest", "tension", "depth", "z"]:
                part = np.array([a[key] for a in path[::-1]]).reshape(-1, *data.shape[1:])
                out[key] = np.concatenate((part, data[k + 1 :]), axis=0)
            else:
                out[key] = data
        out["id"] = t["id"]
        out["depth"] -= out["depth"][0]
        np.savez_compressed(J / "proposals" / ("partial_" + name + ".npz"), **out)
    save(J / "branches" / (name + ".json"), record)
    return record


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("pairs", nargs="+")
    a.add_argument("--knots", type=int, nargs="+", default=[0])
    a.add_argument("--reserve", type=float, default=6.0)
    a.add_argument("--weight", type=float, default=24.0)
    a.add_argument("--clamp", type=float, default=4.0)
    a.add_argument("--limit", type=int, default=12)
    a.add_argument("--tag", default="turn")
    args = a.parse_args()
    w, ports, t = scene()
    for pair in args.pairs:
        goal, src = pair.split("=")
        raw = dict(np.load(J / "proposals" / (src + ".npz")))
        for k in args.knots:
            name = f"{goal}_{args.tag}_{src}_{k}"
            data = branch(w, ports[str(raw["port"])], t[goal], raw, k, name, args)
            if data["status"] == "proposal":
                break
