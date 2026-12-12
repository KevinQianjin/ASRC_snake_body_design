"""Select whole passes, optimize the open setup order, then audit an exact partition."""

from mission import *
from guards import PRE, read
from tour import cycle
from setup_order import move
from cast import yaw, standard
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from functools import lru_cache
from fast_port import distance
import sys, shutil, json, csv, time

fake = SimpleNamespace(
    probe=SimpleNamespace(height=24.0, width=32.0, span=np.array([24.0, 32.0]))
)


@lru_cache(None)
def profile(key, base=None):
    root = Path(base) if base else H / "profiles"
    if not (root / (key + ".npz")).is_file():
        assert base is None
        root = PRE / "states"
    return standard(dict(np.load(root / (key + ".npz"))))


def view(key, slide=True):
    if isinstance(key, int):
        j = read(PRE / "sweeps.json")[key - 1]
    else:
        j = read(H / "reach" / (key + ".json"))
    e = j["entry"]
    if slide and "port_q" in e:
        e["slide"] = True
    if slide and e["mode"] == "fixture" and len(e["q"]) == 2 and not e["q"][-1][3]:
        e["mode"] = "axial"
        e["slide"] = True
        e["port_q"] = e.pop("q")
    return j


def point(job, d=None):
    e = job["entry"]
    d = profile(e["source"]) if d is None else d
    seq = locked_shapes(fake, d)
    i = 0 if e["mode"] == "fixture" else e.get("access_count", len(seq)) - 1
    a = qs(seq[i], Q(e))
    ang = e["rot_deg"]
    if e["mode"] == "fixture":
        a = qs(a, e["q"][-1])
        ang += np.rad2deg(e["q"][-1][3])
    else:
        a = outside_pose(a, e)
    assert max(a[0][1:, 1].max() + 31.5, a[1][:, 1].max()) <= -30.999
    return a[0][0], a[0][1], yaw(ang) @ kin.base_at(d, i), d["rest"][i]


def duration(job, d=None):
    e = job["entry"]
    d = profile(e["source"]) if d is None else d
    sh = locked_shapes(fake, d)

    def link(i, j):
        return max(
            np.linalg.norm((sh[i][0] - sh[j][0])[:2], axis=1).max() / 30.0,
            abs(d["rest"][i] - d["rest"][j]).max() / 12.0,
            0.001,
        )

    if e["mode"] == "fixture":
        base = distance(qs(sh[0], Q(e)), e["q"]) / 30
    else:
        count = e.get("access_count", len(sh))
        a = qs(sh[count - 1], Q(e))
        b = outside_pose(a, e)
        base = np.linalg.norm((a[0] - b[0])[:2], axis=1).max() / 30.0
        base += sum(
            kin.link_time(kin.get(d, i - 1), kin.get(d, i)) for i in range(1, count)
        )
    prev = np.asarray(job["path"][0]["q"])
    current = 0
    scan = 0.0
    for v in job["path"]:
        q = np.asarray(v["q"])
        i = v.get("idx", 0)
        if i != current:
            scan += kin.link_time(kin.get(d, current, prev), kin.get(d, i, q))
        elif np.linalg.norm(q - prev) > 1.0e-8:
            scan += max(distance(sh[i], [prev, q]) / 30.0, 0.001)
        prev, current = q, i
    return np.array([base * 2, scan, 11.5 * sum("id" in v for v in job["path"])])


def arrange(jobs, base=None):
    ids = [v["id"] for j in jobs for v in j["path"] if "id" in v]
    assert len(ids) == len(set(ids)) == 168, (len(ids), len(set(ids)))
    s = [point(j, profile(j["entry"]["source"], base)) for j in jobs]
    mat = np.array([[move(a, b)["scenario_s"] for b in s] for a in s])
    seq = [k - 1 for k in cycle(np.pad(mat, ((1, 0), (1, 0))))[1:-1]]
    if jobs[seq[0]]["name"] > jobs[seq[-1]]["name"]:
        seq.reverse()
    nxt = [dict(jobs[k], run=f"Run {i + 1:02d}") for i, k in enumerate(seq)]
    rows = [
        dict(from_pass=a["run"], to_pass=b["run"], **move(s[i], s[k]))
        for a, b, i, k in zip(nxt, nxt[1:], seq, seq[1:])
    ]
    return nxt, rows


def csvout(p, rows):
    assert len(rows) > 0
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def export(folder, jobs, check=True):
    folder.mkdir(exist_ok=True, parents=True)
    state = folder / "states"
    state.mkdir(exist_ok=True)
    for j in jobs:
        key = j["entry"]["source"]
        p = H / "profiles" / (key + ".npz")
        if not p.exists():
            p = PRE / "states" / p.name
        assert p.is_file()
        shutil.copyfile(p, state / p.name)
    arranged, setup = arrange(jobs)
    save(folder / "sweeps.json", arranged)
    csvout(folder / "changeovers.csv", setup)
    sec = sum(duration(j) for j in arranged)
    sec2 = sum(r["scenario_s"] for r in setup)
    print(
        "Nominal + exterior estimate",
        len(jobs),
        sec,
        sec.sum(),
        sec2,
        sec.sum() + sec2,
        flush=True,
    )
    if check:
        compile_plan(folder)
        assert abs(read(folder / "metrics.json")["duration_s"] - sec.sum()) < 1.0e-5


BASE = (1, 5, 6, 7, 8, 9)
LEFT = ("p03_far_e1_l46_joined", "p04_middle_e1", "p04_trio_e1")
RIGHT = ("p10_rot_e1", "p11_slim_e1")
CENTRE = ("p02_new_e1",)
UPPER = ("p12_dual_e1", "p12_mid_e1", "p12_pack_e1")
INITIAL = BASE + LEFT + RIGHT + CENTRE + UPPER
if __name__ == "__main__":
    folder = H / "trial15"
    export(folder, [view(v) for v in INITIAL], "--rank-only" not in sys.argv)
