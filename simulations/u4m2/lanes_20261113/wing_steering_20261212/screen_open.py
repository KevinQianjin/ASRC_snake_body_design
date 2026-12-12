"""Apply a new complete approach as a placement screen to every prior open ID."""

from setup_study import J, scene, P, np
from fixtures import test
import csv, json

if __name__ == "__main__":
    w, g, t = scene()
    with (P / "results/open_targets.csv").open() as f:
        goals = list(csv.DictReader(f))
    assert len(goals) == 54
    src = ["A1-064", "A1-073", "A2-001"]
    sources = {}
    for i in src:
        (f,) = (J / "verified").glob(i + "*.json")
        assert json.loads(f.read_text())["id"] == i
        data = dict(np.load(J / "proposals" / (f.stem + ".npz")))
        np.savez_compressed(J / "proposals" / ("screen_" + i + ".npz"), **data)
        sources[i] = "screen_" + i
    buckets = {}
    for row in goals:
        i = row["id"]
        if i in src:
            continue
        y, z = float(row["native_y_mm"]), float(row["native_z_mm"])
        source = "A2-001" if row["area"] == "2" else "A1-064" if y < -310 else "A1-073"
        mirror = source == "A1-064" and z > 84.0
        buckets.setdefault((source, mirror), []).append(i)
    for (source, mirror), ids in buckets.items():
        test(w, g, t, sources[source], ids, 10, mirror)
