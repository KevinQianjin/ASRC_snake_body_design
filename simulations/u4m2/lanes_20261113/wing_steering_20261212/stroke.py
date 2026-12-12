"""Shorten the articulation stroke while preserving the final camera pose."""

from setup_study import J, np, scene, save
from retrieval import InspectionPlant, HEAD_COM_MM, NativeClearance, FAILURES, local, rankfeed
from types import SimpleNamespace
import sys


def change(w, g, name, d):
    b = d["base"]
    a = b[:, 0]
    x = d["root"][0]
    plant = InspectionPlant(HEAD_COM_MM)
    plant.orient(b)
    shapes = [local(plant, z, g) for z in d["z"]]
    frames = [b @ s[2] for s in shapes]
    pts = [x + s[0] @ b.T for s in shapes]
    proxy = SimpleNamespace(
        vertices=np.array([w.vertices.min(axis=0), w.vertices.max(axis=0)]), point_gap=w.point_gap
    )
    lo = min(d["depth"])
    hi = max(d["depth"])
    initial = NativeClearance(g, a, d["support"])
    tested = []
    for stop in np.arange(3.0, lo, -1.0):
        trial = np.maximum(stop, d["depth"])
        trial[0] = 0.0
        if stop > 0:
            trial[:4] = d["depth"][:4]
        try:
            ok, _, reason = rankfeed(w, initial, dict(points=pts[-1] + trial[-1] * a, frame=frames[-1]))
            if not ok:
                continue
            bound = min(
                min(initial.static(w, p[:50] + z * a, r)[:2]) for p, z, r in zip(pts, trial, frames)
            )
            if bound < 5.26:
                continue
            nearest = min(min(pts[-1][:50] @ g.normal) - 31.5, min(pts[-1][50:58] @ g.normal))
            need = int(np.ceil((g.x + 30.0 - nearest) / (-a @ g.normal) + 1.0))
            options = []
            for L in range(need, int(1084.0 - hi), 4):
                guard = NativeClearance(g, a, x - L * a)
                grid = np.linspace(trial.min(), hi, 31)
                low = 100.0
                for pos in grid:
                    low = min(low, guard.rear_gap(proxy, x + pos * a))
                    if low < 5.95:
                        break
                if low > 5.95:
                    options.append((low, L))
                if low > 11.0:
                    break
            if not options:
                continue
            low, L = max(options)
        except FAILURES:
            continue
        tested.append(dict(floor_mm=stop, body_probe_mm=bound, length_mm=L, shaft_mm=low))
        print("POSSIBLE", tested[-1])
        if len(tested) > 3:
            break
    if tested:
        p = max(tested, key=lambda y: y["shaft_mm"] - 0.03 * y["floor_mm"])
        stop = p["floor_mm"]
        trial = np.maximum(stop, d["depth"])
        if stop > 0:
            trial[:4] = d["depth"][:4]
        out = dict(d, depth=trial, support=x - p["length_mm"] * a, root=x + trial[:, None] * a)
        np.savez_compressed(J / "proposals" / (name + "_short.npz"), **out)
    save(J / "stroke" / (name + ".json"), dict(id=str(d["id"]), candidates=tested))


if __name__ == "__main__":
    w, ports, t = scene()
    for name in sys.argv[1:]:
        data = dict(np.load(J / "proposals" / (name + ".npz")))
        change(w, ports[str(data["port"])], name, data)
