"""Allow active lifts across isolated rib pockets while keeping all camera stations."""

from reroute import *
from kinematics import batch, get, link_time
from sequence import duration
from splice import attach
from fast_port import distance
from itertools import pairwise
from cross import adapt
from refine_links import clearance_move


def sid(n):
    return "A1-%03d" % n


def segment(env, p, source, dest, name, gap=0.64, debug=0, force=False):
    u, i = source
    v, j = dest
    a, b = pose(u, i), pose(v, j)
    if not force and u == v and (H / "holds" / (u + ".json")).exists():
        d, q = start_from(env, 4, u)
        s = shape(get(d, 0))
        path = clearance_move(env.G, s, q[i], q[j])
        if path is not None:
            # Each rigid segment must be expressed in the original body frame.
            nodes = [(get(d, 0), w) for w in [q[i]] + path]
            return distance(s, np.array([w for x, w in nodes])) / 30.0, nodes
    seq = (u, i, v, j)
    f = make_link(env, p, name, seq, gap=gap, debug=debug)
    if not f:
        return
    d = dict(np.load(f))
    records = [get(d, k) for k in range(len(d["z"]))]
    return sum(link_time(x, y) for x, y in pairwise(records)), [
        (x, np.zeros(4)) for x in records
    ]


def head(env, p, src="p04_middle_bal_trim2_g", omit=(34,)):
    s, q, meta, d = load_pass(env, src)
    targets = sorted(k for k in q if k not in {sid(i) for i in omit})
    job = route(env, src, ids=targets, tag="_head", verbose=False)
    assert job
    return job["name"]


def itinerary(
    env, p, src, first, others, tag, kind="forward", gap=0.64, debug=0, force=False
):
    # Connect consecutive exposures and backtrack inside the bay.
    stops = [(src, sid(first))] + [(k, sid(n)) for k, n in others]
    base = deepcopy(view(src))
    d = profile(base["entry"]["source"])
    pos = next(i for i, w in enumerate(base["path"]) if w.get("id") == sid(first))
    origin = base["path"][pos]
    records = [get(d, j) for j in range(len(d["z"]))]
    step = [dict(q=origin["q"], idx=origin.get("idx", 0))]
    cost = 0.0
    for i, (x, y) in enumerate(pairwise(stops)):
        key = "x_" + x[0] + x[1] + "_" + y[0] + y[1] + ("_active" if force else "")
        edge = segment(env, p, x, y, key, gap, debug, force)
        if not edge:
            return
        delta, nodes = edge
        cost += delta
        # Convert the previous state to an equivalent index with the next
        # coordinates only if the first segment is a rigid rotation. Otherwise
        # the first point already coincides and must not be repeated.
        if not np.all(nodes[0][1] == 0.0) or any(
            np.linalg.norm(q) > 1.0e-9 for _, q in nodes
        ):
            current = step[-1]
            old = records[current["idx"]]
            t = np.array(current["q"])
            # Normalize the new segment around the exact start pose.
            from withdraw import around

            u = nodes[0][1]
            for rec, w in nodes[1:]:
                adj = around(w, u)
                v = off(adj) @ t[:3] + adj[:3]
                step.append(
                    dict(q=np.r_[v, t[3] + adj[3]].tolist(), idx=current["idx"])
                )
        else:
            for row, w in nodes[1:]:
                step.append(dict(q=w.tolist(), idx=len(records)))
                records.append(row)
        step[-1].update(id=y[1])
        curr = step[-1]
        end = get(batch([records[curr["idx"]]], "match"), 0, curr["q"])
        target = pose(*y)
        for field in ("root", "base", "rest", "z"):
            np.testing.assert_allclose(end[field], target[field], atol=1.0e-6, rtol=0.0)
    back = [dict(q=v["q"], idx=v["idx"]) for v in reversed(step[:-1])]
    old_count = base["entry"].get("access_count", len(d["z"]))
    base["entry"].update(access_count=old_count, source=tag)
    base["name"] = tag
    base["path"][pos + 1 : pos + 1] = step[1:] + back
    np.savez_compressed(H / "profiles" / (tag + ".npz"), **batch(records, tag))
    save(H / "reach" / (tag + ".json"), base)
    print(
        "ROUTED",
        tag,
        len(records),
        len(step),
        round(2 * cost, 3),
        duration(base).round(3),
        flush=True,
    )
    return base


def jobs(env, p):
    start = head(env, p)
    for first in (32, 30, 28, 26):
        for src in ("p04_middle_end", "p04_central"):
            yield (
                start,
                first,
                [(src, 34), ("p04_trio_double", 36), ("p04_trio_double", 38)],
                "west_" + str(first) + "_" + src,
            )
    for first in (32, 30):
        yield (
            start,
            first,
            [("p04_central", 34), ("p04_central", 36), ("p04_central", 38)],
            "west_s" + str(first),
        )


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    variants = list(jobs(env, p))
    for key in map(int, sys.argv[1:]):
        try:
            itinerary(env, p, *variants[key])
        except Exception:
            traceback.print_exc()
