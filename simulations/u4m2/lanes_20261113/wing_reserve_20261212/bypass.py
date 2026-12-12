"""Add a winch-controlled excursion to the lower-skin tour at the tight rib."""

from lift import *
from timing import estimate
from cast import standard


def combine(env, base, branch, start, visit, sub, q):
    # Splice a closed excursion into the tour. Each change of winch state
    # occurs under exactly the same yaw/translation at both ends.
    job = deepcopy(base)
    src = job["entry"]["source"]
    d = dict(np.load(H / "profiles" / (src + ".npz")))
    for k in ["base", "z", "rest", "root"]:
        np.testing.assert_allclose(d[k][0], sub[k][0], atol=1.0e-7)
    alt = stacked_row([state(d, i) for i in range(len(d["z"]))] + [state(sub, 1)], d)
    added = len(d["z"])
    new = branch["name"] + "_joined"
    job.update(name=new)
    job["entry"].update(source=new, access_count=added)
    i = next(i for i, v in enumerate(job["path"]) if v.get("id") == start)
    tour = branch["path"]
    assert tour[0]["id"] == start
    steps = []
    for w in tour:
        at = w["q"]
        steps.append(dict(q=at, idx=added))
        if w.get("id") == visit:
            steps.extend([dict(q=at, id=visit), dict(q=at, idx=added)])
    steps.append(dict(q=job["path"][i]["q"]))
    job["path"][i + 1 : i + 1] = steps
    np.savez_compressed(H / "profiles" / (new + ".npz"), **alt)
    save(H / "reach" / (new + ".json"), job)
    return job


def assemble(env, label, choices=(46, 44, 50)):
    s, q, meta, d = load_pass(env, label)
    visit = "A1-042"
    common = route(
        env, label, ids=sorted(k for k in q if k != visit), tag="_ex", verbose=0
    )
    if common is None:
        return
    for pick in choices:
        start = "A1-%03d" % pick
        key = "l" + str(pick)
        src = label + "_" + key
        f = H / "stages" / (src + ".npz")
        if not f.exists():
            continue
        sub = dict(np.load(f))
        route_layer(env, label, key, sub, {k: q[k] for k in [start, visit]}, meta)
        result = H / "reach" / (src + ".json")
        if not result.exists():
            continue
        job = combine(env, common, read(result), start, visit, sub, q)
        print("JOINED", job["name"], sum("id" in v for v in job["path"]), flush=True)


if __name__ == "__main__":
    env = Scene()
    for label in sys.argv[1:]:
        try:
            assemble(env, label)
        except Exception:
            traceback.print_exc()
