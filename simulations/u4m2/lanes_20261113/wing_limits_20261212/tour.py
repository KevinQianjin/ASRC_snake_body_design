"""Optimize stop order in each verified network. Use a metric closure and subtour cuts."""

import numpy as np
from scipy.sparse.csgraph import connected_components
from scipy.optimize import Bounds, LinearConstraint, milp
from fast_port import trees, distance
from shots import load_profile, shapes, join, qs, Q, read, save, Geometry, scene, L, OLD, OUT
from connect import path
from schedule_caps import prepare, compile_plan
from timing import estimate
from copy import deepcopy
from itertools import product
import sys


def cycle(dm):
    n = len(dm)
    if n <= 3:
        return list(range(n)) + [0]
    m = np.triu_indices(n, 1)
    R = np.zeros((n, len(m[0])))
    R[m[0], np.arange(R.shape[1])] = 1
    R[m[1], np.arange(R.shape[1])] = 1
    rules = [LinearConstraint(R, 2.0, 2.0)]
    for _ in range(90):
        s = milp(
            dm[m],
            constraints=rules,
            integrality=1,
            bounds=Bounds(0, 1),
            options=dict(time_limit=2.0, mip_rel_gap=0.0),
        )
        if not s.success:
            break
        M = np.zeros(dm.shape, dtype=bool)
        M[m] = s.x > 0.5
        M |= M.T.copy()
        nc, ix = connected_components(M)
        if nc == 1:
            seq = [0]
            for i in range(n - 1):
                seq.append(next(k for k in np.flatnonzero(M[seq[-1]]) if k not in seq))
            return [int(i) for i in seq] + [0]
        for k in range(nc):
            cut = np.logical_xor(ix[m[0]] == k, ix[m[1]] == k)
            rules.append(LinearConstraint(cut.astype(float), 2.0, np.inf))
    raise RuntimeError("Unresolved tour MIP")


def closure(D):
    d = D.copy()
    n = len(d)
    nx = np.tile(np.arange(n), (n, 1))
    for j in range(n):
        v = d[:, j, None] + d[j, None, :]
        lo = v < d - 1.0e-8
        nx[lo] = np.broadcast_to(nx[:, j, None], d.shape)[lo]
        d[lo] = v[lo]
    return d, nx


def collect(G, g, name, keys, archive, refine=1):
    tree = trees(name)
    e = deepcopy(tree["entry"])
    if name == "A1-079_fixture_pair":
        e["q"] = read(L / "stages" / "A1-079_fixture.json")
    shapes0 = shapes(g, load_profile(e["source"]))
    s = shapes0[0]
    records = tree["cloud"]
    groups = ["root"] + keys
    assert all(i in records for i in groups)
    vertices = []
    index = {}

    def idx(q):
        k = tuple(np.round(q, 9))
        if k not in index:
            index[k] = len(vertices)
            vertices.append(np.asarray(q))
        return index[k]

    pts = [idx(records[i]["q"]) for i in groups]
    links = []
    for k, r in records.items():
        if k == "root":
            continue
        q = [idx(records[r["parent"]]["q"])] + [idx(x) for x in r["trail"]]
        assert q[-1] == idx(r["q"])
        links.extend(zip(q, q[1:]))
    if name in archive:
        seq = [idx(x["q"]) for x in archive[name]["path"]]
        links.extend(zip(seq, seq[1:]))
    n = len(vertices)
    p = np.array(vertices)
    r = np.linalg.norm(s[0][:2, ::2], axis=1).max()
    dx = p[:, None] - p
    cost = np.maximum(
        np.linalg.norm(dx[:, :, :3], axis=2) + r * abs(dx[:, :, 3]),
        np.abs(dx[:, :, 3]) * 3 * 180 / np.pi,
    )
    W = np.full((n, n), np.inf)
    np.fill_diagonal(W, 0.0)
    routes = {}

    def store(a, b, trail):
        full = [vertices[a]] + list(trail)
        assert np.linalg.norm(full[-1] - vertices[b]) < 1.0e-6
        W[a, b] = W[b, a] = distance(s, full)
        routes[a, b] = full[1:]
        routes[b, a] = list(reversed(full[:-1]))

    for i, j in links:
        store(i, j, [vertices[j]])
    tried = set()

    def solve(d):
        return [pts[j] for j in cycle(d[np.ix_(pts, pts)])]

    def total(seq, d):
        return sum(d[i, j] for i, j in zip(seq, seq[1:]))

    for _ in range(refine):
        d, nx = closure(W)
        a = solve(cost)
        b = solve(d)
        choices = {}
        for q in (a, b):
            for u, v in zip(q, q[1:]):
                i, j = sorted([u, v])
                if d[i, j] > cost[i, j] + 0.15:
                    choices[i, j] = d[i, j] - cost[i, j]
        for (i, j), benefit in sorted(choices.items(), key=lambda r: -r[1]):
            if (i, j) in tried:
                continue
            tried.add((i, j))
            path0 = path(G, s, vertices[i], vertices[j], depth=5)
            if path0:
                store(i, j, path0)
    d, nx = closure(W)
    assert np.isfinite(d).all()
    seq = cycle(d[np.ix_(pts, pts)])
    smooth = [dict(q=vertices[pts[0]].tolist())]
    for n1, n2 in zip(seq, seq[1:]):
        a = pts[n1]
        b = pts[n2]
        for _ in range(n + 1):
            if a == b:
                break
            h = nx[a, b]
            smooth.extend(dict(q=np.asarray(r).tolist()) for r in routes[a, h])
            a = h
        assert a == b
        if n2:
            if "id" in smooth[-1]:
                smooth.append(dict(q=smooth[-1]["q"]))
            smooth[-1]["id"] = groups[n2]
    obj = dict(name=name, entry=e, path=smooth)
    times = estimate(obj)
    print(
        name,
        len(keys),
        len(smooth),
        "move",
        round(times[:2].sum(), 2),
        "tour graph mm",
        round(total([pts[q] for q in seq], d), 1),
        "edges",
        len(links) + len(tried),
    )
    return obj


def packs():
    # Contiguous groups. Evaluate every feasible changeover in each longitudinal row.
    def group(panel, ids):
        return [panel + "-%03d" % i for i in ids]

    targets = {
        "A1-020_blend_joined": group("A1", [3] + list(range(4, 39, 2))),
        "A1-020_mirrorMin_joined": group("A1", range(40, 77, 2)),
        "A1-020_f1_mirror_right": group("A1", range(5, 43, 2)),
        "A1-020_f1_right": group("A1", list(range(43, 78, 2)) + [78]),
        "A1-002_steer_pair": ["A1-001", "A1-002"],
        "A1-079_fixture_pair": ["A1-079", "A1-080"],
        "A2-036_smooth_fl_short": group("A2", range(3, 25, 3)),
        "A2-027_smooth_short": group("A2", range(27, 31, 3)),
        "A2-027_smooth_fl_short": group("A2", range(33, 40, 3)),
        "A2-036_east_short": group("A2", range(42, 61, 3)),
        "A2-063_bend": ["A2-063"],
        "A3-007_axial_pair": group("A3", range(1, 26)),
    }
    for k in [8, 9, 10, 12]:
        j = read(OLD / "balanced" / "sweeps.json")[k]
        targets[j["name"]] = [r["id"] for r in j["path"] if "id" in r]
    return targets


def main():
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    archive = {r["name"]: r for r in read(OUT / "first" / "sweeps.json")}
    pks = packs()
    plan = []
    for k, ids in pks.items():
        cache = L / "reroute" / (k + ".json")
        if cache.exists():
            q = read(cache)
        else:
            q = collect(G, g, k, ids, archive, refine=1)
            save(cache, q)
        assert set(ids) == {e["id"] for e in q["path"] if "id" in e}
        plan.append(q)
    plan.sort(key=lambda j: (j["name"][:2], -sum("id" in v for v in j["path"]), j["name"]))
    folder = OUT / "grouped"
    prepare(plan, folder)
    print("nominal", sum(estimate(q).sum() for q in plan))
    if "--audit" in sys.argv:
        compile_plan(folder)


if __name__ == "__main__":
    main()
