"""Choose staged axial motion from the last locked-winch segment."""

import argparse
from setup_study import J, np, scene, save
from steer import limiting_faces, NativeClearance, FAILURES
from common import inject, new_model
from active_motion import Rejected


def bridge(w, g, d, tag, label, profile=False):
    b = d["base"]
    x = d["root"]
    guard = NativeClearance(g, b[:, 0], d["support"])
    m = new_model(guard)
    m.plant.orient(b)
    keys = []
    for k in [1, 0]:
        z = d["z"][k]
        rest = d["rest"][k].reshape(3, 4)
        stiff = m.winch.drive.stability(z, rest / 1000.0, d["tension"][k].reshape(3, 4))
        keys.append(inject(m, b, z, rest, stiff)[0])
    records = []
    states = {}
    for v in [i / 16 for i in range(17)]:
        s = m.get(*keys, v)[1]
        R = b @ s.frames[-1]
        loc = x[1] * (1 - v) + x[0] * v
        nodes = loc + s.nodes @ b.T
        states[v] = (s, loc)
        offsets = np.arange(-4.0, 8.1, 0.5)
        gaps = [
            float(limiting_faces(w, g, nodes[-1] + u * b[:, 0], R)[2].min(initial=30.0)) for u in offsets
        ]
        if profile:
            print(str(d["id"]), v, np.round(gaps[::4], 3))
        records.append(dict(v=v, delta=offsets.tolist(), clearance=gaps))
    results = []
    locs = np.array([r["v"] for r in records])
    for frac in [0.5, 0.625, 0.75, 0.875, 0.9375, 0.375, 0.25]:
        for amp in np.arange(-4.0, 8.1, 0.25):
            move = amp * np.minimum(locs / frac, (1.0 - locs) / (1.0 - frac))
            values = np.array([np.interp(u, r["delta"], r["clearance"]) for r, u in zip(records, move)])
            if values.min() < 5.29:
                continue
            # Lower scores indicate a short, more uniformly clear approach.
            score = np.sum(1.0 / (values[1:-1] - 5.0) ** 1.4) + 0.17 * amp**2
            results.append((score, frac, amp, float(values.min())))
    options = []
    for score, frac, amp, gap in sorted(results):
        s, pt = states[frac]
        knot = pt + amp * b[:, 0]
        try:
            for v in [frac, 0.5 * frac, 0.5 * (1.0 + frac)]:
                if v in states:
                    state, p = states[v]
                else:
                    state, p = m.get(*keys, v)[1], x[1] * (1.0 - v) + x[0] * v
                offset = amp * min(v / frac, (1.0 - v) / (1.0 - frac))
                actual = guard.static(w, p + offset * b[:, 0] + state.nodes @ b.T, b @ state.frames[-1])
                if min(actual) < 5.28:
                    raise Rejected("reserve")
        except FAILURES:
            continue
        data = dict(d)
        for key, value in dict(z=s.z, root=knot, tension=s.force, rest=s.rest).items():
            data[key] = np.insert(d[key], 1, np.reshape(value, d[key].shape[1:]), axis=0)
        data["depth"] = (data["root"] - data["root"][0]) @ b[:, 0]
        key = label + "_" + tag
        np.savez_compressed(J / "proposals" / (key + ".npz"), **data)
        options.append(dict(label=key, interval_fraction=frac, offset_mm=amp, min_mm=gap))
        print("FOUND", key, frac, amp, gap)
        break
    save(
        J / "terminal" / (label + "_" + tag + ".json"),
        dict(id=str(d["id"]), samples=records, settings=options),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--tag", default="ramp")
    ap.add_argument("--profile", action="store_true")
    opt = ap.parse_args()
    w, ports, t = scene()
    for pattern in opt.names:
        for f in sorted((J / "proposals").glob(pattern + ".npz")):
            d = dict(np.load(f))
            try:
                bridge(w, ports[str(d["port"])], d, opt.tag, f.stem, opt.profile)
            except FAILURES as exc:
                print("failed", f.stem, exc)
