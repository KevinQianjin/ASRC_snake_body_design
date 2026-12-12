"""Choose a small set of entries, sequence scans, and prove inserted connector segments."""

import json, os
import numpy as np
from pathlib import Path
from itertools import combinations

J = Path(os.environ["J"])
OUT = Path(__file__).parent / "results"


def read(p):
    return json.loads(p.read_text())


def assign(files, region):
    options = {f.stem: read(f) for f in sorted(files) if f.stem.startswith(region + "-")}
    sets = {name: set(o["cloud"]) - {"root"} for name, o in options.items()}
    options = {i: v for i, v in options.items() if sets[i]}
    goal = set.union(*sets.values())
    assert len(goal) == dict(A1=80, A2=63, A3=25)[region], (region, len(goal))
    candidates = []
    fixed = {next(iter(v)) for k in goal if len(v := [i for i in options if k in sets[i]]) == 1}
    ordered = sorted(set(options) - fixed)
    for size in range(len(ordered) + 1):
        for subset in combinations(ordered, size):
            keys = sorted(set(subset) | fixed)
            if not keys or len(set.union(*(sets[i] for i in keys))) != len(goal):
                continue
            chosen = {i: [] for i in keys}
            price = 0.0
            for k in sorted(goal):

                def metric(n):
                    tree = options[n]
                    a = np.asarray(tree["cloud"][k]["q"])
                    b = np.asarray(tree["cloud"]["root"]["q"])
                    return np.linalg.norm(a[:3] - b[:3]) + 215 * abs(a[3] - b[3])

                ix = min((i for i in keys if k in sets[i]), key=metric)
                chosen[ix].append(k)
                price += metric(ix)
            active = sum(
                len(targets) for i, targets in chosen.items() if options[i]["entry"]["mode"] == "steer"
            )
            single = sum(len(ks) == 1 for ks in chosen.values())
            candidates.append(((single, -active, price), chosen))
        if candidates:
            break
    best = min(candidates, key=lambda x: x[0])[1]
    print(
        region,
        "available",
        len(options),
        "sets",
        len(candidates),
        "chosen",
        [(i, len(v)) for i, v in best.items()],
    )
    return best


def cluster():
    files = sorted((J / "trees").glob("A*.json"))
    return {n: v for area in ("A1", "A2", "A3") for n, v in assign(files, area).items()}


def arc(a, b, base):
    def rotate(q):
        t = q[3]
        c = np.cos(t)
        s = np.sin(t)
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ base + q[:3]

    return max(
        np.linalg.norm(rotate(a) - rotate(b)), np.linalg.norm(a[:3] - b[:3]), abs(a[3] - b[3]) * 260
    )


def arrange(keys, cloud, base):
    order = ["root", "root"]
    Q = {k: np.array(v["q"]) for k, v in cloud.items()}

    def cost(i, j):
        return arc(Q[i], Q[j], base)

    costs = {(a, b): cost(a, b) for a in Q for b in Q}
    for k in sorted(keys, key=lambda v: -costs[v, "root"]):
        i = min(
            range(1, len(order)),
            key=lambda p: costs[k, order[p - 1]] + costs[k, order[p]] - costs[order[p - 1], order[p]],
        )
        order.insert(i, k)
    for it in range(30):

        def trip(seq):
            return sum(costs[i, j] for i, j in zip(seq, seq[1:]))

        old = trip(order)
        take = [order]
        for i in range(1, len(order) - 2):
            for j in range(i + 1, len(order) - 1):
                take.append(order[:i] + order[i : j + 1][::-1] + order[j + 1 :])
        order = min(take, key=trip)
        if trip(order) >= old - 1.0e-6:
            break
    return order


def to_root(k, cloud):
    if k == "root":
        return [cloud["root"]["q"]]
    return cloud[k]["trail"][::-1] + to_root(cloud[k]["parent"], cloud)


def route(G, s, tree, targets):
    from connect import join

    cloud = tree["cloud"]
    order = arrange(targets, cloud, s[0][0])
    q0 = cloud["root"]["q"]
    p = [dict(q=q0)]
    for i, j in zip(order, order[1:]):
        v = join(G, s, np.array(cloud[i]["q"]), np.array(cloud[j]["q"]), True)
        if v is None:
            v = to_root(i, cloud)[1:] + to_root(j, cloud)[::-1][1:]
        for u in v:
            if np.linalg.norm(np.array(u) - p[-1]["q"]) > 1e-8:
                p.append(dict(q=list(u)))
        if j != "root":
            if p[-1].get("id"):
                p.append(dict(q=p[-1]["q"]))
            p[-1]["id"] = j
    assert np.linalg.norm(np.array(p[-1]["q"]) - p[0]["q"]) < 1e-7
    assert sorted(item["id"] for item in p if "id" in item) == sorted(targets)
    if len(p) > 1:
        assert G.proof(s, [v["q"] for v in p])[0] == 0
    return dict(entry=tree["entry"], path=p)


def assemble():
    from connect import scene, Geometry, data, make_shapes, save

    w, ports, t = scene()
    g = ports["oval"]
    G = Geometry(w)
    groups = cluster()
    plan = []
    seen = set()
    for key, members in groups.items():
        tree = read(J / "trees" / (key + ".json"))
        d = data(tree["entry"]["source"])
        s = make_shapes(g, d)[0]
        item = route(G, s, tree, members)
        assert not seen.intersection(members)
        seen.update(members)
        item.update(name=key)
        plan.append(item)
    assert seen == set(t) and len(t) == 168
    plan.sort(key=lambda d: (d["name"][:2], -sum("id" in p for p in d["path"]), d["name"]))
    for r, q in enumerate(plan):
        q["run"] = "Run %02d" % (r + 1)
    save(OUT / "sweeps.json", plan)
    print("runs", len(plan), "targets", len(seen))


if __name__ == "__main__":
    import sys

    if "--preview" in sys.argv:
        cluster()
    else:
        assemble()
