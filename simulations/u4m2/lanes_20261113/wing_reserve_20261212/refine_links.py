"""Route between inspection stops, validating arcs only as the tour solver needs them."""

from clearpath import *
from bay import save, read
from guards import OUT
import json, hashlib
from itertools import pairwise
from copy import deepcopy


def walk(G, s, a, b, mode=1, depth=0):
    if abs(a[-1] - b[-1]) < 0.25 and G.proof(s, [a, b])[0] == 0:
        return [b]
    if depth >= 7 or np.linalg.norm((a - b) / SCALE) < 0.04:
        return
    u = (a + b) * 0.5
    if mode == 0 and not quick(G, qs(s, u)):
        return
    if mode:
        q, r = open_space(G, s, u, spare=max(0.028, 0.26 * 0.75**depth), steps=5)
        if r.min() < 0.001:
            if quick(G, qs(s, u)):
                q = u
            else:
                return
        if (
            np.linalg.norm((q - u) / SCALE) > 0.69 * np.linalg.norm((a - b) / SCALE)
            and depth > 2
        ):
            return
        u = q
    p = walk(G, s, a, u, mode, depth + 1)
    if p is not None:
        t = walk(G, s, u, b, mode, depth + 1)
        if t is not None:
            return p + t


def clearance_move(G, s, a, b, more=1):
    if abs(a[-1] - b[-1]) < 0.25 and not G.proof(s, [a, b])[0]:
        return [b]
    if more < 0:
        return
    # Try the original chord with smaller angle increments.
    if quick(G, qs(s, (a + b) / 2)):
        w = path(G, s, a, b)
        if w is not None:
            return w
    if not more:
        return
    w = walk(G, s, a, b)
    if w is not None:
        return w
    for res in [1.3, 0.45, 2.6][: more + 1]:
        w = []
        for q in (a, b):
            u, r = open_space(G, s, q, spare=res)
            if min(r) < 0.01:
                break
            t = path(G, s, q, u)
            if t is None:
                t = walk(G, s, q, u)
            if t is None:
                break
            w.append([q] + t)
        if len(w) != 2:
            continue
        u, v = w[0][-1], w[1][-1]
        mid = walk(G, s, u, v)
        if mid is not None:
            return w[0][1:] + mid + list(reversed(w[1][:-1]))


from cast import quick


def index_pair(i, j):
    return (i, j) if i < j else (j, i)


def route(env, label, ids=None, level=1, tag="", budget=70, verbose=0):
    s, q, m, d = load_pass(env, label)
    start = m["anchor"]
    keys = [start] + [k for k in sorted(q) if k != start and (ids is None or k in ids)]
    target = set(keys if ids is None else ids)
    assert target <= set(keys)
    points = np.array([q[k] for k in keys])
    n = len(keys)
    D = np.zeros((n, n))
    for i, j in combinations(range(n), 2):
        D[i, j] = D[j, i] = distance(s, points[[i, j]])
    W = D.copy()
    paths = {}
    src = str(
        (
            m,
            keys,
            hashlib.sha256(
                (H / "profiles" / (label + ".npz")).read_bytes()
            ).hexdigest(),
        )
    )
    log = (
        H
        / "trees"
        / (label + "_" + hashlib.sha256(src.encode()).hexdigest()[:10] + ".json")
    )
    bank = read(log) if log.exists() else {}

    def direct(i, j, compute=False):
        if (i, j) in paths:
            return True
        k, l = index_pair(i, j)
        key = str(k) + "/" + str(l)
        v = bank.get(key)
        if v is None or v["path"] is None and v["level"] < level:
            if not compute:
                return False
            t = time.monotonic()
            val = clearance_move(env.G, s, points[k], points[l], level)
            v = bank[key] = dict(
                level=level, path=None if val is None else np.asarray(val).tolist()
            )
            save(log, bank)
            if verbose:
                print(
                    "edge",
                    label,
                    keys[k],
                    keys[l],
                    0 if val is None else len(val),
                    round(time.monotonic() - t, 2),
                    flush=True,
                )
        if v["path"] is not None:
            full = np.array([points[k]] + v["path"])
            W[k, l] = W[l, k] = distance(s, full)
            paths[k, l] = full[1:]
            paths[l, k] = full[-2::-1]
        else:
            W[k, l] = W[l, k] = 1.0e6
        return True

    for i, j in combinations(range(n), 2):
        direct(i, j)
    for step in range(budget):
        L, nxt = closure(W)
        if L.max() > 1.0e5:
            print(
                label,
                "unconnected",
                [
                    (keys[i], keys[j])
                    for i, j in combinations(range(n), 2)
                    if L[i, j] > 1.0e5
                ][:3],
            )
            return
        seq = cycle(L)
        needed = []
        for i, j in pairwise(seq):
            while i != j:
                k = nxt[i, j]
                assert i != k
                if (i, k) not in paths:
                    needed.append(index_pair(i, k))
                i = k
        if not needed:
            break
        for i, j in sorted(set(needed)):
            direct(i, j, True)
    else:
        print("unresolved", label)
        return
    plan = [dict(q=points[0].tolist())]
    if start in target:
        plan[0]["id"] = start
    for i, j in pairwise(seq):
        while i != j:
            k = nxt[i, j]
            for v in paths[i, k]:
                plan.append(dict(q=v.tolist()))
            i = k
        if j:
            plan[-1]["id"] = keys[j]
    job = dict(name=label + tag, entry=m["entry"], path=plan)
    t = sum(L[i, j] for i, j in pairwise(seq)) / 30
    print(
        "path",
        label,
        len(target),
        "views",
        len(plan) - 1,
        "edges",
        round(t, 3),
        "sec",
        len(bank),
        "checks",
        flush=True,
    )
    assert set(v["id"] for v in plan if "id" in v) == target
    save(H / "reach" / (label + tag + ".json"), job)
    return job


if __name__ == "__main__":
    env = Scene()
    parser = argparse.ArgumentParser()
    parser.add_argument("labels", nargs="+")
    parser.add_argument("--level", type=int, default=1)
    parser.add_argument("--verbose", action="store_true")
    opt = parser.parse_args()
    for key in opt.labels:
        try:
            route(env, key, level=opt.level, verbose=opt.verbose)
        except Exception:
            traceback.print_exc()
