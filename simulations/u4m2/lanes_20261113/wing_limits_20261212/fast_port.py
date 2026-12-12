"""Reduce translation and yaw through the access. Verify proposals in the unmodified sweep library."""

import subprocess, ctypes as c
from shots import *
from cast import lib, dbl, ptr
from pathlib import Path
import sys


def build():
    core = OLD.parent / "swept.cpp"
    cpp = (
        core.read_text()
        .replace("int search(", "int slow_turn(")
        .replace(
            "int budget,double margin,Cfg *out", "int budget,double ratioYaw,double margin,Cfg *out"
        )
    )
    cpp = cpp.replace(
        "Cfg objective=body.guide(h,r,rand(66),rand(167));",
        "r*=ratioYaw; Cfg objective=body.guide(h,r,rand(60),rand(130));",
    )
    cpp = cpp.replace("a.r+rand(radius/150)", "a.r+ratioYaw*rand(radius/150)")
    cpp = cpp.replace(
        "if(k==4)u=body.guide(goal,p.r,rand(38.),rand(125.));",
        "if(k==4)u=body.guide(goal,p.r,rand(24.),rand(50.));",
    )
    filename = L / "flat.cpp"
    filename.write_text(cpp)
    out = L / "flat.so"
    subprocess.run(
        [
            "g++",
            "-I",
            str(core.parent),
            "-std=c++17",
            "-O3",
            "-fPIC",
            "-shared",
            str(filename),
            "-o",
            str(out),
        ],
        check=True,
    )
    return out


def distance(s, q):
    p = np.asarray(q)
    r = np.linalg.norm(s[0][:2, ::2], axis=1).max()
    d = np.diff(p, axis=0)
    return np.maximum(
        np.linalg.norm(d[:, :3], axis=1) + np.abs(d[:, 3]) * r, np.abs(np.rad2deg(d[:, 3])) * 3
    ).sum()


def trees(name):
    for base in [L, J]:
        f = base / "trees" / (name + ".json")
        if f.exists():
            return read(f)
    raise KeyError(name)


def fast(fun, G, s, budget=380, seed=4400, yawlim=0.0):
    out = np.zeros((512, 4))
    stats = np.zeros(3, dtype=np.int32)
    rc = fun(G.geo, *map(ptr, s), seed, budget, yawlim, 5.0, ptr(out), ptr(stats))
    if rc > 0:
        q, mg = G.densify(s, out[:rc])
        if q is not None:
            return q


def optimize(G, g, fun, key, seeds):
    tree = trees(key)
    e = tree["entry"]
    if not e["mode"] == "fixture":
        return
    d = load_profile(e["source"])
    s = qs(shapes(g, d)[0], Q(e))
    f = L / "stages" / (key + ".json")
    old = distance(s, e["q"])
    if f.exists() and f.stat().st_size:
        v = read(f)
        if distance(s, v) < old:
            e["q"] = v
    val = distance(s, e["q"])
    for i in range(seeds):
        a = [0.0, 0.015, 0.08, 0.0, 0.025, 0.12][i % 6]
        new = fast(fun, G, s, 235, 674 + i, a)
        if new is None:
            print("skip", key, i)
            continue
        u = distance(s, new)
        if u < val:
            assert G.proof(s, new)[0] == 0
            val = u
            save(f, new.tolist())
        print(key, i, "old", round(old, 1), "trial", round(u, 1), "best", round(val, 1))
        if val < np.abs(new[-1, 1]) * 1.08:
            break


def engine():
    file = L / "flat.so"
    if not file.exists():
        build()
    fun = c.CDLL(str(file)).slow_turn
    fun.restype = c.c_int
    fun.argtypes = lib.search.argtypes[:6] + [c.c_double] + lib.search.argtypes[6:]
    return fun


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    f = engine()
    for key in sys.argv[2:]:
        optimize(G, g, f, key, int(sys.argv[1]))
