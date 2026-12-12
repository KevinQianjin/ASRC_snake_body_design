"""Exact open sequence over a finite catalogue of loaded passes.

Each group covers the same ID set. Choose one whole pass per group and
minimize total scan time plus estimated exterior travel between its endpoints.
The finite-catalogue optimum is conditional on the bank and on the clock.
"""

from rail import *
from kinematics import base_at, shaft_at, frame_rule, get, rear, batch
from exterior import stage
from itertools import pairwise
from pathlib import Path
from functools import lru_cache
from scipy.spatial.transform import Rotation
import numpy as np, hashlib


def names(
    west="west_32_p04_middle_end",
    back="route_back2_calm",
    east="p10_safe_trim_bare_s",
    other="p11_slim_bal_calm",
    roof="route_rear2",
    corner="route_port",
    end="p12_pack3_bal_r",
):
    return (
        1,
        "p05_bal_r",
        "p02_new_bal_r",
        "p06_bal_r",
        7,
        corner,
        roof,
        end,
        east,
        other,
        back,
        west,
    )


def shape_time(job, base=None):
    d = profile(job["entry"]["source"], base)
    return duration(job, d)


def trim(job, tag, root=H / "profiles"):
    # Discard unused reference states from a shortened *copy* of a profile.
    e = job["entry"]
    d = profile(e["source"])
    m = e.get("access_count", len(d["z"]))
    used = sorted(set(range(m)) | set(v.get("idx", 0) for v in job["path"]))
    if len(used) == len(d["z"]):
        return job
    index = {j: i for i, j in enumerate(used)}
    adj = deepcopy(job)
    for v in adj["path"]:
        if "idx" in v:
            v["idx"] = index[v["idx"]]
    key = e["source"] + "_" + tag
    adj["entry"]["source"] = key
    np.savez_compressed(root / (key + ".npz"), **batch([get(d, i) for i in used], key))
    return adj


def open_path(groups, intrinsic, distance):
    # dp[visited mask,last variant] including that last pass.
    n = len(groups)
    k = len(intrinsic)
    codes = np.zeros(k, dtype=np.int32)
    for i, g in enumerate(groups):
        codes[g] = 1 << i
    assert np.all(codes)
    price = np.full((1 << n, k), np.inf)
    prev = np.full(price.shape, -1, dtype=np.int32)
    price[codes, np.arange(k)] = intrinsic
    for mask in range(1, (1 << n) - 1):
        known = np.flatnonzero((codes & mask) > 0)
        unknown = np.flatnonzero((codes & mask) == 0)
        Y = price[mask, known, None] + distance[np.ix_(known, unknown)]
        z = Y.argmin(axis=0)
        dest = codes[unknown] | mask
        price[dest, unknown] = Y[z, np.arange(len(z))] + intrinsic[unknown]
        prev[dest, unknown] = known[z]
    mask = (1 << n) - 1
    v = int(price[mask].argmin())
    value = price[mask, v]
    seq = []
    while mask:
        assert v >= 0
        seq.append(int(v))
        mask, v = mask ^ codes[v], int(prev[mask, v])
    seq.reverse()
    assert (
        len(seq) == n
        and abs(
            sum(intrinsic[seq]) + sum(distance[i, j] for i, j in pairwise(seq)) - value
        )
        < 2.0e-6
    )
    return seq, value


def travel(job, base=None):
    d = profile(job["entry"]["source"], base)
    e = job["entry"]
    n = e.get("access_count", len(d["z"]))
    u = stage(job, base)
    seq = [rear(u)] + [rear(get(d, i, Q(e))) for i in reversed(range(n))]
    if e["mode"] == "fixture":
        seq = [
            qs(qs(locked_shapes(fake, d)[0], Q(e)), q)[0][0] for q in reversed(e["q"])
        ]
    mm = 2 * np.linalg.norm(np.diff(seq, axis=0), axis=1).sum()
    v = job["path"]
    for a, b in pairwise(v):
        i, j = a.get("idx", 0), b.get("idx", 0)
        ca, cb = map(np.asarray, (a["q"], b["q"]))
        if i != j or abs(ca[3] - cb[3]) < 1.0e-6:
            mm += np.linalg.norm(rear(get(d, i, ca)) - rear(get(d, j, cb)))
        else:
            k = int(np.ceil(abs(ca[3] - cb[3]) * 1000.0))
            x = rear(get(d, i))
            points = np.linspace(ca, cb, k + 1)
            co, si = np.cos(points[:, 3]), np.sin(points[:, 3])
            tr = (
                points[:, :3]
                + np.c_[
                    x[0] * co + x[2] * si, np.full(len(co), x[1]), x[2] * co - x[0] * si
                ]
            )
            mm += np.linalg.norm(np.diff(tr, axis=0), axis=1).sum()
    return float(mm)


def acquire(env, rim, key, depth=4, refresh=False, choices=6):
    j = view(key)
    f = H / "grid" / (j["name"] + ".json")
    if f.exists() and not refresh:
        variants = read(f)
        assert variants[0] == j
        return variants
    variants = variations(env, rim, j, depth=depth, debug=0, max_ok=choices, budget=70)
    save(f, variants)
    return variants


def groups_for(bank):
    sets = {}
    for i, j in enumerate(bank):
        ids = tuple(sorted(v["id"] for v in j["path"] if "id" in v))
        sets.setdefault(ids, []).append(i)
    flat = [k for u in sets for k in u]
    assert len(set(flat)) == len(flat) == 168
    return list(sets.values())


def score(bank, base=None, estimate_motion=True):
    stamps = [point(j, profile(j["entry"]["source"], base)) for j in bank]
    times = np.array([shape_time(j, base) for j in bank])
    legs = np.array([[move(a, b)["scenario_s"] for b in stamps] for a in stamps])
    rear = np.array([[np.linalg.norm(a[0] - b[0]) for b in stamps] for a in stamps])
    local = (
        np.array([travel(j, base) for j in bank])
        if estimate_motion
        else np.zeros(len(bank))
    )
    return times, legs, local, rear


def alternatives(
    bank, metrics, weights=(0.0, 0.001, 0.003, 0.006, 0.012, 0.02, 0.05, 0.1)
):
    times, legs, local, rear = metrics
    choices = []
    for weight in weights:
        seq, value = open_path(
            groups_for(bank), times.sum(axis=1) + weight * local, legs + weight * rear
        )
        trip = times[seq].sum(axis=0)
        exchange = sum(legs[i, j] for i, j in pairwise(seq))
        platform = sum(rear[i, j] for i, j in pairwise(seq))
        choices.append(
            dict(
                mm_weight_s=weight,
                total_s=trip.sum() + exchange,
                passes_s=trip.sum(),
                entry_exit_s=trip[0],
                between_views_s=trip[1],
                exposures_s=trip[2],
                outside_estimate_s=exchange,
                carriage_mm=local[seq].sum() + platform,
                pass_travel_mm=local[seq].sum(),
                setup_travel_mm=platform,
                indices=" ".join(map(str, seq)),
            )
        )
    return choices


def plan(which, extra=(), folder=None):
    env = Scene()
    rim = Rim(env)
    folder = folder or H / "rank26"
    folder.mkdir(exist_ok=True)
    bank = []
    for key in tuple(which) + tuple(extra):
        bank.extend(acquire(env, rim, key))
    save(folder / "bank.json", bank)
    metrics = score(bank)
    rows = alternatives(bank, metrics)
    csvout(folder / "rank.csv", rows)
    for row in rows:
        print(
            "TRADE",
            row["mm_weight_s"],
            *(round(row[y], 2) for y in ["total_s", "passes_s", "carriage_mm"]),
            flush=True,
        )
    return bank, rows


if __name__ == "__main__":
    if "--first" in sys.argv:
        export(H / "initial26", [view(k) for k in names()])
    else:
        plan(names(), extra=sys.argv[1:])
