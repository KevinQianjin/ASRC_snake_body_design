"""Compose complete multi-station missions with active in-bay transfers."""

from joins import *
from cast import standard
from sequence import (
    view,
    profile,
    duration,
    arrange,
    export,
    CENTRE,
    BASE,
    LEFT,
    RIGHT,
    UPPER,
)
from kinematics import batch, get, shape, link_time
from guards import save, read
from cross import adapt


def auxiliary(env, label, start):
    if isinstance(label, int) or (H / "reach" / (label + ".json")).is_file():
        return view(label)
    d, q = start_from(env, 12, label)
    assert not verify(env, d, q)[0]
    key = label + "_station"
    sub = kin.batch([get(d, 0)], key)
    np.savez_compressed(H / "profiles" / (key + ".npz"), **sub)
    trial = dict(
        entry=dict(source=key),
        anchor=start,
        other={k: v.tolist() for k, v in q.items()},
    )
    save(H / "optimized" / (key + ".json"), trial)
    return route(env, key, verbose=True)


def around_id(path, first):
    # A closed route can be started at any capture. The zero capture
    # at the seam is credited once even if it has two representations.
    p = deepcopy(path)
    assert np.linalg.norm(np.subtract(p[-1]["q"], p[0]["q"])) < 1.0e-6
    if "id" in p[-1]:
        assert "id" not in p[0]
        p[0]["id"] = p[-1]["id"]
    p = p[:-1]
    k = next(i for i, v in enumerate(p) if v.get("id") == first)
    return p[k:] + p[:k] + [dict(q=p[k]["q"])]


def attach(env, main, key, extra, first, file, reverse=False, label=None):
    tag = label or "route_" + file
    job = deepcopy(view(main))
    aux = auxiliary(env, extra, first)
    src = job["entry"]["source"]
    a = profile(src)
    b = profile(aux["entry"]["source"])
    crossing = standard(dict(np.load(H / "extra" / (file + ".npz"))))
    sub = around_id(aux["path"], first)
    k = next(i for i, v in enumerate(job["path"]) if v.get("id") == key)
    pivot = job["path"][k]
    orig = get(a, pivot.get("idx", 0), pivot["q"])
    last = get(b, sub[0].get("idx", 0), sub[0]["q"])
    maybe = [get(crossing, j) for j in range(len(crossing["z"]))]
    if reverse:
        maybe.reverse()
    for r, t in ((orig, maybe[0]), (last, maybe[-1])):
        for k0 in ("base", "rest", "root", "tension", "length", "z"):
            np.testing.assert_allclose(r[k0], t[k0], atol=1.0e-6, rtol=0.0)
    records = [get(a, j) for j in range(len(a["z"]))]
    old_count = job["entry"].get("access_count", len(records))
    inserted = []
    for u in maybe[1:-1]:
        inserted.append(dict(q=[0.0] * 4, idx=len(records)))
        records.append(u)
    refs = {}
    for v in sub:
        idx = v.get("idx", 0)
        if idx not in refs:
            refs[idx] = len(records)
            records.append(get(b, idx))
        v["idx"] = refs[idx]
    back = dict(q=pivot["q"], idx=pivot.get("idx", 0))
    job["path"][k + 1 : k + 1] = inserted + sub + list(reversed(inserted)) + [back]
    job["entry"].update(source=tag, access_count=old_count)
    job.update(name=tag)
    np.savez_compressed(H / "profiles" / (tag + ".npz"), **batch(records, tag))
    save(H / "reach" / (tag + ".json"), job)
    print(
        "JOIN",
        tag,
        "time",
        duration(job).round(3),
        sum("id" in v for v in job["path"]),
        flush=True,
    )
    return job


def config():
    return {
        "joinB3": ("p04_middle_e1", "A1-034", "p04_trio_e1", "A1-038"),
        "joinB": ("p04_middle_e1", "A1-034", "p04_trio_e1", "A1-036"),
        "joinB2": ("p04_middle_e1", "A1-032", "p04_trio_e1", "A1-036"),
        "joinT": ("p12_dual_e1", "A2-021", "p12_next", "A2-024"),
        "joinT2": ("p12_pack_e1", "A2-042", "p12_head", "A2-039"),
        "corner": (9, "A1-001", 8, "A1-079"),
        "corner2": (9, "A1-002", 8, "A1-080"),
    }


def join_set(env, keys):
    for key in keys:
        try:
            attach(env, *config()[key], key, reverse=key.startswith("corner"))
        except Exception:
            traceback.print_exc()


def candidate(
    b="route_joinB3",
    l="p03_far_e1_l46_joined",
    r="route_joinT",
    t="route_joinT2",
    c=None,
):
    return (BASE if c is None else BASE[:-2] + (c,)) + (l, b) + RIGHT + CENTRE + (r, t)


if __name__ == "__main__":
    env = Scene()
    join_set(env, sys.argv[1:] or list(config())[:5])
