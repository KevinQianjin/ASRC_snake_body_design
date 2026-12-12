"""Screen links between tours. Open the closed pose cycles at optional cuts."""

from pathlib import Path
from itertools import pairwise
import numpy as np
import sys, traceback, csv
from kinematics import shape, link_time, frame_rule, so3, get, batch, rear, equilibrium
from mission import Q
from sequence import profile, view, duration, read, save, H, deepcopy
from guards import Scene, distances
from cast import bridge
from exterior import candidate, metrics, cap
from cross import cloud
from rod_catalog import InspectionPlant, HEAD_COM_MM

CAP = (26.0, 98.0, 24.0)


def catalogue(parent=H / "rank26", row=0):
    bank = read(parent / "bank.json")
    with open(parent / "rank.csv") as f:
        ix = list(map(int, list(csv.DictReader(f))[row]["indices"].split()))
    return [bank[i] for i in ix]


def scan(job, base=None):
    d = profile(job["entry"]["source"], base)
    s = []
    for i, v in enumerate(job["path"]):
        if (
            i
            and v.get("idx", 0) == s[-1]["idx"]
            and np.linalg.norm(np.subtract(v["q"], s[-1]["q"])) < 1.0e-7
        ):
            if "id" in v:
                assert not s[-1].get("id")
                s[-1]["id"] = v["id"]
            continue
        s.append(
            dict(
                id=v.get("id"),
                idx=v.get("idx", 0),
                q=np.asarray(v["q"]),
                r=get(d, v.get("idx", 0), v["q"]),
            )
        )
    assert (
        len(s) >= 3
        and s[-1]["idx"] == s[0]["idx"] == 0
        and np.linalg.norm(s[0]["q"] - s[-1]["q"]) < 1.0e-7
    )
    if s[-1]["id"]:
        assert not s[0]["id"]
        s[0]["id"] = s[-1]["id"]
    return s[:-1]


def edge_time(a, b):
    if a["idx"] != b["idx"]:
        return link_time(a["r"], b["r"])
    dt = b["q"] - a["q"]
    angle = dt[3]
    v = dt[:3]
    u = a["r"]
    start = np.stack([rear(u), u["root"]]) - a["q"][:3]
    # v(t) = v + theta * ( e_y x (R_y(t*theta) p)).
    # The cross term is A cos(t theta) + B sin(t theta).
    xx = start[:, 0]
    zz = start[:, 2]
    A = angle * (v[0] * zz - v[2] * xx)
    B = -angle * (v[0] * xx + v[2] * zz)
    high = np.maximum(A, A * np.cos(angle) + B * np.sin(angle))
    peak = np.sign(angle) * np.arctan2(B, A)
    high = np.where(np.mod(peak, 2 * np.pi) <= abs(angle), np.hypot(A, B), high)
    speed = np.sqrt(np.maximum(0.0, v @ v + angle**2 * (xx**2 + zz**2) + 2 * high))
    return max(speed.max() / 30.0, abs(np.rad2deg(angle)) / 10.0, 0.001)


def lower_estimate(a, b):
    return max(
        np.linalg.norm(a["root"] - b["root"]) / 30.0,
        np.linalg.norm(rear(a) - rear(b)) / 30.0,
        abs(a["rest"] - b["rest"]).max() / 12.0,
        np.rad2deg(np.linalg.norm(so3(a["base"], b["base"]))) / 10.0,
        0.001,
    )


def coarse(i, j, S, ids=True):
    out = []
    for k, u in enumerate(S[i]):
        for l, v in enumerate(S[j]):
            if ids and not (u["id"] and v["id"]):
                continue
            a, b = u["r"], v["r"]
            x = shape(a)[0][-1]
            y = shape(b)[0][-1]
            dt = lower_estimate(a, b)
            out.append((dt + 0.004 * np.linalg.norm(x - y), k, l, u["id"], v["id"]))
    return sorted(out)


def summary(env, p, a, b, n=0):
    ix = np.max(abs(np.subtract(a["rest"], b["rest"])))
    s, t = shape(a), shape(b)
    basic = dict(
        time=link_time(a, b),
        rc=bridge(env.G, s, t)[0],
        angle=frame_rule(a, b)[1],
        feed=frame_rule(a, b)[2],
        winch=ix,
        head_mm=np.linalg.norm(s[0][-1] - t[0][-1]),
    )
    print(
        "    floor rc turn shaft winch head",
        np.round(list(basic.values()), 2),
        flush=True,
    )
    for f in [0.5] if n == 0 else [0.25, 0.5, 0.75]:
        try:
            m = equilibrium(p, a, b, f, False)
        except Exception as ex:
            print("    FAIL", str(ex)[:60])
            continue
        print(
            "    check",
            f,
            metrics(m)[:4].round(2),
            distances(env.G, cloud(m)).round(2),
            "head",
            cloud(m)[49].round(2),
            cap(m, CAP),
            flush=True,
        )


def label(v):
    return v["id"] or "free"


def explore(which, basic=False, n=0):
    jobs = catalogue()
    S = [scan(j) for j in jobs]
    if not basic:
        env = Scene()
        p = InspectionPlant(HEAD_COM_MM)
    for i, row in enumerate(S):
        print(
            "family",
            i,
            len(row),
            jobs[i]["name"],
            round(duration(jobs[i])[1], 3),
            "->",
            round(sum(edge_time(u, v) for u, v in pairwise(row + row[:1])), 3),
        )
    for q in which:
        y = tuple(map(int, q.split(",")))
        i, j = y[:2]
        x = coarse(i, j, S)
        k, l = x[0][1:3] if len(y) == 2 else y[2:]
        a, b = S[i][k], S[j][l]
        print("LINK", i, j, k, l, label(a), label(b), round(x[0][0], 2), flush=True)
        if not basic:
            summary(env, p, a["r"], b["r"], n)


if __name__ == "__main__":
    args = [u for u in sys.argv[1:] if not u.startswith("--")]
    explore(
        args or [str(i) + "," + str((i + 1) % 12) for i in range(12)],
        "--basic" in sys.argv,
        int("--extra" in sys.argv),
    )
