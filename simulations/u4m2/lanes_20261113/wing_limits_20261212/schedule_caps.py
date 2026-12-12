"""Construct the initial complete schedule from the certified entry trees."""

from fast_port import trees, distance
from shots import *
from audit_caps import compile_plan, locked_shapes
from schedule_bay import route, arrange, to_root
import sys, shutil
from pathlib import Path


def tasks():
    jobs = read(OLD / "balanced/sweeps.json")
    keep = [4, 5, 6, 8, 9, 10, 12, 15, 16]
    items = {jobs[i]["name"]: [e["id"] for e in jobs[i]["path"] if "id" in e] for i in keep}
    used = set(sum(items.values(), []))
    for key in [
        "A1-020_blend_joined",
        "A1-020_mirrorMin_joined",
        "A1-020_f1_mirror_right",
        "A1-020_f1_right",
        "A1-080_f1",
        "A2-036_smooth_fl_ext",
        "A2-027_smooth_ext",
        "A2-027_smooth_fl_ext",
        "A2-036_east_rrt",
        "A2-063_bend",
    ]:
        tree = trees(key)
        take = sorted(set(tree["cloud"]) - used - {"root"})
        used.update(take)
        items[key] = take
    assert len(used) == 168
    return {k: t for k, t in items.items() if t}


def prepare(plan, folder):
    folder.mkdir(exist_ok=True, parents=True)
    (OUT / "states").mkdir(exist_ok=True, parents=True)
    x = set()
    for i, job in enumerate(plan, 1):
        job["run"] = "Run %02d" % i
        if job["entry"]["source"] == "A1-080_f1":
            # Restore the staging depth after re-solving the corner shape.
            q = job["entry"]["q"]
            if q[-1][1] > -240.0:
                q.append([q[-1][0], -241.0, q[-1][2], q[-1][3]])
        for v in job["path"]:
            if "id" in v:
                assert v["id"] not in x
                x.add(v["id"])
        name = job["entry"]["source"] + ".npz"
        source = next(
            h / name
            for h in [L / "profiles", OLD / "states", J / "profiles", J / "holds"]
            if (h / name).exists()
        )
        dst = OUT / "states" / name
        if dst.exists():
            assert dst.read_bytes() == source.read_bytes()
        else:
            shutil.copyfile(source, dst)
    assert len(x) == 168
    save(folder / "sweeps.json", plan)


def standard_plan():
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    archive = {u["name"]: u for u in read(OLD / "balanced/sweeps.json")}
    planned = []
    folder = OUT / "first"
    for key, targets in tasks().items():
        if key in archive:
            q = archive[key]
        else:
            print(key, len(targets))
            tree = trees(key)
            d = load_profile(tree["entry"]["source"])
            s = shapes(g, d)[0]
            f = L / "cache" / (key + "_route.json")
            if f.exists():
                q = read(f)
            else:
                q = route(G, s, tree, targets)
                q["name"] = key
                save(f, q)
        planned.append(q)
    planned.sort(key=lambda d: (d["name"][:2], -sum("id" in p for p in d["path"]), d["name"]))
    prepare(planned, folder)
    compile_plan(folder)


if __name__ == "__main__":
    standard_plan()
