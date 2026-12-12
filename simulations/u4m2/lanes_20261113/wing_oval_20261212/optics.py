"""Re-evaluate every target in the assembled bay. A local shot is not a route."""

import csv, time, sys
from collections import Counter
from scipy.stats import qmc
from bay import J, OUT, read, save, scene, read_gz, np
from aim_windows import propose, optical, box_margin, novel, stroke
from assemble import table


def fit(w, g, t, poses, more=0):
    i = t["owner"]
    flags = Counter()
    out = []
    c = w.evidence["panels"][t["area"] - 1]
    B = np.array(c["R"])
    d = c["offset_mm"]

    def batch(h, f, origin, limit):
        flags["trials"] += len(h)
        ids, gaps = optical(w, g.probe, i, h, f, flags)
        seq = np.argsort(abs(gaps.mean(axis=1) - 16) + 0.25 * np.ptp(gaps, axis=1))
        for j in seq:
            k = ids[j]
            center, F = h[k], f[k]
            if not g.keeps_inboard(center, F) or not novel(out, center, F):
                continue
            if w.point_gap(center[None])[0] < 37:
                continue
            guard = box_margin(w, g.probe, center, F, np.zeros(3))
            if guard is None:
                continue
            move = stroke(w, g.probe, center, F) if len(out) == 0 else None
            out.append(
                dict(
                    head_mm=center.tolist(),
                    frame=F.tolist(),
                    coil_mm=gaps[j].tolist(),
                    probe_gap_mm=guard,
                    approach=move,
                    origin=origin,
                )
            )
            if len(out) >= limit:
                break

    if poses:
        batch(
            np.array([B @ p["head_mm"] + d for p in poses]),
            np.array([B @ p["frame"] for p in poses]),
            "registered_seed",
            14,
        )
    if len(out) < 6 or more:
        seq = qmc.Sobol(d=6, scramble=True, seed=6800 + i + 1000 * more)
        for j in range(32 if more else 6):
            a = seq.random(4096)
            h, f = propose(t, g.probe, a)
            batch(h, f, "bay_sobol", 16)
            if len(out) >= 12 or (len(out) >= 3 and j >= 2):
                break
    return dict(id=t["id"], area=t["area"], owner=i, stats=dict(flags), poses=out)


def main():
    w, ports, ts = scene()
    g = ports["oval"]
    src = {s["id"]: s["poses"] for s in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    folder = J / "images"
    folder.mkdir(exist_ok=True)
    todo = list(sys.argv[1:])
    for t in ts.values():
        i = t["id"]
        p = folder / (i + ".json")
        if todo and i not in todo:
            continue
        if p.exists() and not todo:
            continue
        v = fit(w, g, t, src[i], int(bool(todo)))
        save(p, v)
        print(i, len(v["poses"]), v["stats"]["trials"], flush=True)
    output = [read(folder / (i + ".json")) for i in ts]
    save(OUT / "optical_windows.json.gz", output)
    table(
        OUT / "optical_screen.csv",
        [
            dict(
                id=q["id"],
                area=q["area"],
                poses=len(q["poses"]),
                tested=q["stats"]["trials"],
                thermal_and_camera_hits=q["stats"].get("all_five_native_owner_passes", 0),
                local_25mm=bool(q["poses"] and q["poses"][0]["approach"]),
            )
            for q in output
        ],
    )
    print("no pose", [q["id"] for q in output if not q["poses"]])


if __name__ == "__main__":
    main()
