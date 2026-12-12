"""Can another fastener be imaged by sliding a fixed pose from the circular path?"""

from restore import R, scene, read_gz, np
from rear_bound import DenseGuard
from aim_windows import optical
from common import ev
from place_routes import FAILURES
from collections import Counter
from assemble import table


def run():
    w, gates, t = scene()
    r = read_gz(R / "refined_receipt.json.gz")["trace"]
    g = gates[r["entry_label"]]
    a = np.array(r["root_frame"])[:, 0]
    s = np.array(r["support_mm"])
    guard = DenseGuard(g, a, s)
    allpoints = [e["knots"][-1] for e in [r["entry"], *r["steering"]]]
    records = []
    for m in range(3, 64, 3):
        key = f"A2-{m:03d}"
        target = t[key]
        centre = np.array(target["center_mm"])
        limit = 980.0
        count = Counter()
        choices = []
        for k, q in enumerate(allpoints):
            n = np.array(q["nodes_mm"])
            f = np.array(q["head_frame"])
            origin = (n[0] - s) @ a
            z = (centre - n[-1]) @ a
            shifts = np.arange(
                max(-origin, np.floor(z - 125)), min(limit - origin + 1.0e-8, np.ceil(z + 125)), 0.25
            )
            if not len(shifts):
                continue
            heads = n[-1] + shifts[:, None] * a
            frames = np.broadcast_to(f, (len(shifts), 3, 3))
            count["tried"] += len(shifts)
            ok, _ = optical(w, g.probe, target["owner"], heads, frames, count)
            if not len(ok):
                continue
            count["image"] += len(ok)
            for j in ok:
                y = n + shifts[j] * a
                try:
                    ev(w, g, target, y, f)
                    gaps = guard.static(w, y, f)
                    if min(gaps) < 5:
                        continue
                    choices.append((min(gaps), k, shifts[j]))
                except FAILURES as e:
                    count[str(e)] += 1
        best = max(choices, default=None)
        row = dict(
            id=key,
            translations=count["tried"],
            optical_hits=count["image"],
            static_hits=len(choices),
            best_static_mm=best[0] if best else "",
            base_index=best[1] if best else "",
            shift_mm=best[2] if best else "",
            scope="Pose screen only",
        )
        print(row, flush=True)
        records.append(row)
    assert records[0]["static_hits"] > 0
    table(R / "axial_windows.csv", records)


if __name__ == "__main__":
    run()
