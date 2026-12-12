"""Resolve the best window seeds under full gravity and native box clearance."""

import argparse, json
from unittest.mock import patch
from restore import J, scene, read_gz, np, save
from windows import catalog
from fit_window import fixture, lens, InspectionPlant, HEAD_COM_MM, FAILURES
import free_pose


def run(a):
    w, ports, t = scene()
    plant = InspectionPlant(HEAD_COM_MM)
    bank = catalog(w)[0]
    windows = {r["id"]: r["poses"] for r in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    for i in a.ids:
        ranked = json.loads((J / "ranks" / (i + ".json")).read_text())
        rows = [
            x for x in sorted(ranked, key=lambda x: x["price"]) if a.port is None or x["port"] == a.port
        ]
        for rank, q in enumerate(rows[a.first : a.first + a.count], a.first):
            g = ports[q["port"]]
            name = f"{i}_{a.tag}_{q['port']}_{rank}"
            if (J / "free" / (name + ".json")).exists():
                continue
            key, b, n, frame, z, f = bank[q["seed_index"]]
            assert q["seed"] == key
            window = windows[i][q["window"]].copy()
            if q["half_turn"]:
                window["frame"] = np.asarray(window["frame"]) @ np.diag([1.0, -1.0, -1.0])
            seed = dict(z=z, tension=f, root_frame=b)
            try:
                with patch.object(free_pose, "vision", lens), patch.object(free_pose, "shaft", fixture):
                    result = free_pose.solve_free(
                        w,
                        g,
                        t[i],
                        plant,
                        seed,
                        window,
                        name,
                        rate=a.rate,
                        limit=a.limit,
                        align=(q["port"] != "oval" and a.center),
                    )
                if result["result"] == "loaded":
                    break
            except FAILURES as e:
                print(name, str(e))
                save(J / "free" / (name + ".json"), dict(id=i, name=name, port=g.label, result=str(e)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--port")
    ap.add_argument("--tag", default="rotate")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--rate", type=float, default=0.45)
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--center", action="store_true")
    run(ap.parse_args())
