"""Screen shorter locked-command approaches and retime axial feed."""

from setup_study import np, J, scene, save
from common import ev, inject, new_model
from port_study import NativeClearance
from place_routes import FAILURES
import argparse


def links(w, ports, targets, name, max_offset=5.0):
    raw = dict(np.load(J / "proposals" / (name + ".npz")))
    src, k = name.rsplit("_", 2)[-2:]
    seed = dict(np.load(J / "proposals" / ("base_" + src + ".npz")))
    b = raw["base"]
    axis = b[:, 0]
    g = ports[str(raw["port"])]
    t = targets[str(raw["id"])]
    guard = NativeClearance(g, axis, raw["support"])
    m = new_model(guard)
    m.plant.orient(b)
    n = len(raw["root"]) - len(seed["root"]) + int(k)
    keys = {}

    def samples(i, j, r):
        for ix in (i, j):
            if ix not in keys:
                z = raw["z"][ix]
                f = raw["tension"][ix].reshape(3, 4)
                rest = raw["rest"][ix].reshape(3, 4)
                stiff = m.winch.drive.stability(z, rest / 1000.0, f)
                keys[ix] = inject(m, b, z, rest, stiff)[0]
        return m.get(keys[i], keys[j], r)[1]

    offsets = np.r_[0.0, np.arange(-max_offset, max_offset + 0.1, 0.25)]
    offsets = np.unique(offsets)

    def margin(s, x, view=False):
        nodes = x + s.nodes @ b.T
        F = b @ s.frames[-1]
        try:
            if view:
                ev(w, g, t, nodes, F)
            gaps = guard.static(w, nodes, F)
            return min(gaps[0], gaps[1], gaps[2] + 0.06)
        except FAILURES:
            return 0.0

    q = samples(0, 0, 0.0)
    caps = np.array([margin(q, raw["root"][0] + u * axis, True) for u in offsets])
    print(name, "end offsets", [(d, x) for d, x in zip(offsets.tolist(), caps.tolist()) if x >= 5.27])
    good = np.where(caps >= 5.27)[0]
    data = []
    best = None
    for i in list(dict.fromkeys([n + 1, n, n + 2, n + 4, n + 6, 1, 2, 3])):
        if i >= len(raw["root"]):
            continue
        x = raw["root"][i]
        rec = dict(i=i)
        data.append(rec)
        try:
            m0 = margin(samples(i, 0, 0.0), x)
            mins = np.minimum(caps[good], m0)
            for u in [0.5, 0.25, 0.75, 0.125, 0.375, 0.625, 0.875]:
                s = samples(i, 0, u)
                center = (1 - u) * x + u * raw["root"][0]
                bound = np.array([margin(s, center + u * offsets[j] * axis) for j in good])
                mins = np.minimum(mins, bound)
                if mins.max(initial=0.0) < 5.27:
                    break
            rec.update(best=float(mins.max(initial=0.0)))
            if rec["best"] >= 5.27:
                # Prefer a single link with no perturbation if clearance allows.
                scores = mins - 0.028 * abs(offsets[good])
                v = np.argmax(scores)
                rec.update(offset=float(offsets[good[v]]))
                merit = (0.0 if i >= n else -1.0) + scores[v] - 0.02 * abs(i - n)
                if best is None or merit > best[0]:
                    best = (merit, i, rec["offset"])
        except FAILURES as e:
            rec["flag"] = str(e)
        print(name, rec)
        if best is not None and best[0] >= 5.75:
            break
    output = {"name": name, "trials": data, "status": "no link"}
    if best is not None:
        _, i, offset = best
        rows = np.r_[0, np.arange(i, len(raw["root"]))]
        d = {
            key: v[rows] if key in ("rest", "tension", "depth", "root", "z") else v
            for key, v in raw.items()
        }
        d["root"][0] += offset * axis
        d["depth"] = (d["root"] - d["root"][0]) @ axis
        label = name.split("_")[0] + "_link_base_" + src + "_" + str(int(k) + max(i - n, 0))
        np.savez_compressed(J / "proposals" / (label + ".npz"), **d)
        output.update(status="proposal", label=label, index=i, offset=offset)
        print("shortlist", label, i, offset)
    save(J / "links" / (name + ".json"), output)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="+")
    args = a.parse_args()
    w, g, t = scene()
    for name in args.names:
        links(w, g, t, name)
