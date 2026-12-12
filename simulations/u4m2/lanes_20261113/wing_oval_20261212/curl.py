"""Reach lower skin by unfolding a fully loaded arm using actual locked winch profiles."""

from cast import (
    scene,
    np,
    J,
    Geometry,
    make_shapes,
    spin,
    bridge,
    optical_test,
    feed,
    save,
    quick,
    yaw,
    pos,
)
from profiles import DIR
import argparse
from collections import Counter
from scipy.spatial.transform import Rotation


def check(G, stages, fast=True):
    end = feed(stages[-1])
    if end is None:
        return "short"
    if bridge(G, stages[-1], end)[0]:
        return "entry"
    ct = len(stages) - 1
    seq = (
        list(range(0, ct, 8)) + [k for k in range(ct - 1, -1, -1) if k % 8] if fast else list(range(ct))
    )
    for i in seq:
        rc, _ = bridge(G, stages[i], stages[i + 1])
        if rc:
            return str(i) + "/" + str(rc)
    return "ok"


def centers(p, m, t):
    c = np.asarray(t[str(p["id"])]["center_mm"])
    return c * np.array([1, 1, -1 if m else 1])


def single(w, g, t, G, inputs, wide):
    folder = J / "curl"
    folder.mkdir(exist_ok=True)
    for k, r in t.items():
        if r["area"] != 1 or k in ["A1-001", "A1-002", "A1-079", "A1-080"]:
            continue
        dst = folder / (k + ".json")
        if dst.exists():
            continue
        center = np.array(r["center_mm"])
        options = []
        for name, src, stack in inputs:
            turn = 0 if src[0] * center[0] > 0 else 180
            for deg in (
                [0, -1, 1, -3, 3, -5, 5] if not wide else [0, -0.5, 0.5, -2, 2, -4, 4, -8, 8, -12, 12]
            ):
                R = yaw(turn + deg)
                offset = center - R @ src
                for mod in (
                    [[0, 0, 0]]
                    if not wide
                    else [
                        [x, y, z]
                        for x, y, z in [
                            (0, 0, 0),
                            (0, 0.5, 0),
                            (0, -0.5, 0),
                            (1, 0, 0),
                            (-1, 0, 0),
                            (0, 0, 2),
                            (0, 0, -2),
                            (2, 0, 1),
                            (-2, 0, -1),
                        ]
                    ]
                ):
                    delta = offset + mod
                    options.append(
                        (
                            np.linalg.norm(delta) + abs(deg) * 6 + np.linalg.norm(mod) * 5,
                            name,
                            turn + deg,
                            R,
                            delta,
                            stack,
                        )
                    )
        why = Counter()
        for _, name, a, R, d, frames in sorted(options, key=lambda o: o[0]):
            s = spin(frames[0], R, d)
            if not quick(G, s):
                why["blocked"] += 1
                continue
            coil = optical_test(w, g, r, s)
            if coil is None:
                why["optics"] += 1
                continue
            final = spin(frames[-1], R, d)
            if not quick(G, final):
                why["b_entry"] += 1
                continue
            stages = [spin(f, R, d) for f in frames]
            ans = check(G, stages)
            why[ans] += 1
            if ans == "ok":
                save(
                    dst,
                    dict(
                        id=k,
                        source=name,
                        rot_deg=a,
                        shift_mm=d.tolist(),
                        coil_mm=coil.tolist(),
                        n=len(stages),
                        mode="steer",
                    ),
                )
                print(k, "PASS", name, a, d.round(2))
                break
        if not dst.exists():
            print(k, "open", why.most_common(4))


def masters(w, g, t, G):
    out = []
    for file in sorted(DIR.glob("A1*.npz")):
        p = dict(np.load(file))
        out.append((file.stem, centers(p, file.stem.endswith("_mirror"), t), make_shapes(g, p)))
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--wide", action="store_true")
    z = a.parse_args()
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    single(w, g, t, G, masters(w, g, t, G), z.wide)
