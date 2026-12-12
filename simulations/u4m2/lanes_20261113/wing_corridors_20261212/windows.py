"""Rank all still-open targets at all three apertures against gravity-aware shape seeds.

Each archived native camera window can be clocked by 180 degrees. Rotation
about the viewing axis by half a turn preserves the probe rectangle. The
rigidly reoriented body requires a fresh loaded solve, even at a good score.
"""

from restore import J, D, R, scene, baseline, read_gz, save, np
import csv
from numba import njit
from sweep import offers
from native_clearance import centerline_segments, for_rims
from aperture_motion import body_margin
from assemble import table


@njit(cache=True)
def coarse(nodes, rotations, roots, basis, ring, limits, centers, circular):
    # Maximin distance at the three intersections. Used only for ordering.
    n = len(nodes)
    score = np.full(n, -1.0e6)
    for i in range(n):
        A = basis.T @ rotations[i]
        if A[0, 0] >= -0.045:
            continue
        h = basis.T @ roots[i]
        support = h - 1020 * A[:, 0]
        if support[0] < ring[0] + 5:
            continue
        gap = 42.0
        prev = support
        for k in range(50):
            u = A @ nodes[i, k] + h
            for j in range(3):
                if (prev[0] - ring[j]) * (u[0] - ring[j]) > 0:
                    continue
                alpha = (ring[j] - prev[0]) / (u[0] - prev[0] + 1.0e-18)
                y = prev[1] + alpha * (u[1] - prev[1])
                z = prev[2] + alpha * (u[2] - prev[2])
                r = 20.5 if k == 0 else 32.0
                if circular:
                    dist = 0.5 * (limits[j, 1, 0] - limits[j, 0, 0]) - np.hypot(
                        y - centers[j, 1], z - centers[j, 2]
                    )
                else:
                    dist = min(
                        y - limits[j, 0, 0],
                        limits[j, 1, 0] - y,
                        z - limits[j, 0, 1],
                        limits[j, 1, 1] - z,
                    )
                gap = min(gap, dist - r)
            if gap < -90:
                break
            prev = u
        score[i] = gap
    return score


def catalog(w):
    bank = list(offers(w, baseline()))
    return (
        bank,
        np.array([v[1] for v in bank]),
        np.array([v[2] for v in bank]),
        np.array([v[3] for v in bank]),
    )


def generate():
    w, gs, t = scene()
    bank, bases, nodes, frames = catalog(w)
    views = {r["id"]: r["poses"] for r in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    with (D / "results/open_targets.csv").open() as f:
        todo = list(csv.DictReader(f))
    ranked = []
    for goal in todo:
        i = goal["id"]
        options = []
        for gate, g in gs.items():
            rims = [g, *g.inner_rims]
            args = (
                np.ascontiguousarray(g.basis),
                np.array([r.x for r in rims]),
                np.array([r.bounds for r in rims]),
                np.array([r.center for r in rims]),
                gate != "oval",
            )
            tested = 0
            pool = []
            for j, s in enumerate(views[i]):
                for flip in [1, -1]:
                    frame = np.asarray(s["frame"]) @ np.diag([1, flip, flip])
                    h = np.asarray(s["head_mm"])
                    b = frame @ frames.transpose(0, 2, 1)
                    x = h - np.einsum("nij,nj->ni", b, nodes[:, -1])
                    gap = coarse(nodes, b, x, *args)
                    tested += len(b)
                    gravity = np.linalg.norm((b - bases)[:, 1], axis=1)
                    # Give the entry orientation freedom to change under load.
                    price = 74 * gravity + 1.6 * np.maximum(0, 9.0 - gap) - 0.24 * np.minimum(gap, 25)
                    for idx in np.argsort(price)[:7]:
                        if gap[idx] < -80.0:
                            continue
                        pool.append((price[idx], j, flip, int(idx), b[idx], x[idx], gravity[idx]))
            best = []
            for val, j, flip, idx, b, x, delta in sorted(pool, key=lambda x: x[0])[:75]:
                ns = nodes[idx] @ b.T + x
                rim = for_rims(g, centerline_segments(ns), 31.5)
                rear = for_rims(g, np.array([[x - 1020 * b[:, 0], x]]), 20.0)
                wall = body_margin(w, ns)
                cost = val + 1.5 * max(0, 7 - rim) + max(0, 7 - rear) + 2 * max(0, 7 - wall)
                best.append(
                    dict(
                        id=i,
                        port=gate,
                        price=float(cost),
                        seed=bank[idx][0],
                        seed_index=idx,
                        window=j,
                        half_turn=int(flip < 0),
                        gravity_change=delta,
                        body_rim_mm=rim,
                        shaft_rim_mm=rear,
                        cad_mm=wall,
                    )
                )
            unique = []
            for row in sorted(best, key=lambda q: q["price"]):
                if any(prior["seed"] == row["seed"] for prior in unique):
                    continue
                unique.append(row)
                if len(unique) == 6:
                    break
            options.extend(unique)
            ranked.append(
                dict(
                    id=i,
                    port=gate,
                    shape_variants=len(bank),
                    camera_orientations=2 * len(views[i]),
                    rigid_tests=tested,
                    shortlisted=len(best),
                    ranked=len(unique),
                    first_source=unique[0]["seed"] if unique else "",
                    best_score=unique[0]["price"] if unique else "",
                )
            )
        print(
            i,
            [
                (v["port"], v["seed"], round(v["price"], 1))
                for v in sorted(options, key=lambda q: q["price"])[:2]
            ],
        )
        save(J / "ranks" / (i + ".json"), options)
    assert len(ranked) == 123
    table(R / "window_screen.csv", ranked)
    save(
        R / "seeds.json.gz",
        {
            item["id"]: __import__("json").loads((J / "ranks" / (item["id"] + ".json")).read_text())
            for item in todo
        },
    )


if __name__ == "__main__":
    generate()
