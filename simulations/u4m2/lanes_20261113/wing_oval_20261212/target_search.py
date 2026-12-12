"""Full-gravity fixed winch camera fits with a single underside oval."""

from bay import J, OUT, scene, np, save, read, read_gz
from limits import limit, PRE, FREE_BEND
from restore import baseline
from sweep import offers
from windows import coarse
from aperture_motion import body_margin
from native_clearance import for_rims, centerline_segments
from refined import Refined
from fit_window import InspectionPlant, HEAD_COM_MM, FAILURES
from unittest.mock import patch
import variable, sys, time, argparse


def bank():
    file = J / "seeds.npz"
    if not file.exists():
        paths = baseline()
        for v in read_gz(PRE / "receipts.json.gz"):
            p = v["trace"]
            if p["entry_label"] == "oval":
                paths[p["target_id"]] = p
        entries = list(offers(None, paths))
        names, b, n, f, z, ten = map(np.array, zip(*entries))
        np.savez_compressed(file, names=names, b=b, n=n, f=f, z=z, ten=ten)
    return dict(np.load(file))


def rank(w, g, goal, s, poses):
    bases, nodes, frames = s["b"], s["n"], s["f"]
    best = []
    rs = [g, *g.inner_rims]
    args = (
        np.ascontiguousarray(g.basis),
        np.array([r.x for r in rs]),
        np.array([r.bounds for r in rs]),
        np.array([r.center for r in rs]),
        False,
    )
    passed = 0
    for j, p in enumerate(poses):
        h = np.array(p["head_mm"])
        for flip in (1, -1):
            H = p["frame"] @ np.diag([1, flip, flip])
            B = H @ frames.transpose(0, 2, 1)
            x = h - np.einsum("nij,nj->ni", B, nodes[:, -1])
            gap = coarse(nodes, B, x, *args)
            passed += int((gap >= 5).sum())
            delta = np.linalg.norm(B[:, 1] - bases[:, 1], axis=1)
            trac = nodes[:, 1::4, :] @ B.transpose(0, 2, 1) + x[:, None, :]
            x0, z0, x1, z1 = w.evidence["envelope_xz_mm"]
            borders = np.min(
                np.where(
                    trac[:, :, 1] > -37,
                    np.minimum.reduce(
                        [
                            trac[:, :, 0] - x0,
                            x1 - trac[:, :, 0],
                            trac[:, :, 2] - z0,
                            z1 - trac[:, :, 2],
                            280 - trac[:, :, 1],
                        ]
                    )
                    - 32,
                    42,
                ),
                axis=1,
            )
            price = (
                32 * delta
                + 1.65 * np.maximum(0, 10 - gap)
                - 0.23 * np.minimum(gap, 32)
                + 2 * np.maximum(0, 6 - borders)
                + 18 * np.maximum(0.0, 0.47 - B[:, 1, 0])
            )
            for m in np.argsort(price)[:9]:
                if gap[m] < -90:
                    continue
                best.append((price[m], j, int(m), flip, B[m], x[m], delta[m]))
    seen = set()
    candidates = []
    for price, j, m, flip, b, x, diff in sorted(best, key=lambda x: x[0])[:90]:
        if (j, m, flip) in seen:
            continue
        seen.add((j, m, flip))
        n = nodes[m] @ b.T + x
        rim = min(
            for_rims(g, centerline_segments(n), 31.5),
            for_rims(g, np.array([[x - 1020 * b[:, 0], x]]), 20.0),
        )
        wall = body_margin(w, n)
        v = price + 1.65 * max(0.0, 7.0 - rim) + 2.6 * max(0.0, 7.0 - wall)
        candidates.append(
            dict(seed=m, j=j, flip=flip, price=v, rim=rim, wall=wall, gravity_rotation=diff)
        )
    chosen = []
    for row in sorted(candidates, key=lambda r: r["price"]):
        if any(c["seed"] == row["seed"] for c in chosen):
            continue
        chosen.append(row)
        if len(chosen) == 8:
            break
    save(
        J / "plans" / (goal + ".json"),
        dict(tested=len(bases) * 2 * len(poses), broad=passed, starts=chosen),
    )
    return chosen


def solve(w, g, t, plant, s, poses, row, key, mode):
    j = row["j"]
    m = row["seed"]
    B = poses[j]["frame"] @ np.diag([1, row["flip"], row["flip"]])
    v = dict(frame=B, head_mm=np.asarray(poses[j]["head_mm"]))
    seed = dict(root_frame=s["b"][m], z=s["z"][m], tension=s["ten"][m])
    with limit(np.inf, True), patch.object(variable, "NativeClearance", Refined):
        try:
            out = variable.solve_free(w, g, t, plant, seed, v, key, np.inf, mode, rate=0.5, limit=15)
        except FAILURES as e:
            out = dict(id=t["id"], name=key, port="oval", result=str(e))
            save(J / "free" / (key + ".json"), out)
            print(key, str(e))
    return out


def run():
    p = argparse.ArgumentParser()
    p.add_argument("--part", type=int, default=-1)
    p.add_argument("--skip-good", action="store_true")
    p.add_argument("--rank", type=int, default=0)
    p.add_argument("--end", type=int, default=1)
    p.add_argument("--mode", type=int, default=1)
    p.add_argument("ids", nargs="*")
    z = p.parse_args()
    w, G, t = scene()
    g = G["oval"]
    model = InspectionPlant(HEAD_COM_MM)
    s = bank()
    print("bank", len(s["b"]), flush=True)
    order = z.ids or sorted(t, key=lambda k: (int(k[3:]) % 5, int(k[3:]), k))
    for i in order:
        if z.part != -1 and t[i]["owner"] % 2 != z.part:
            continue
        if z.skip_good and any((J / "holds").glob(i + "*.npz")):
            continue
        f = J / "images" / (i + ".json")
        if not f.exists():
            continue
        poses = read(f)["poses"]
        if not poses:
            continue
        q = J / "plans" / (i + ".json")
        rows = read(q)["starts"] if q.exists() else rank(w, g, i, s, poses)
        for j in range(z.rank, min(z.end, len(rows))):
            key = f"{i}_infN_s{j}m{z.mode}"
            if (J / "free" / (key + ".json")).exists():
                continue
            res = solve(w, g, t[i], model, s, poses, rows[j], key, z.mode)
            if res["result"] == "loaded":
                break


if __name__ == "__main__":
    run()
