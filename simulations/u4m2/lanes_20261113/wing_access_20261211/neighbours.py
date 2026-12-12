"""Use a solved neighbouring route to initialise a different camera orientation."""

import json
import numpy as np
from common import J, scene
from aperture_motion import body_margin
from free_pose import solve_free
from native_clearance import centerline_segments, for_rims
from place_routes import FAILURES
from port_study import read_gz, save
from rod_catalog import HEAD_COM_MM, InspectionPlant
import argparse


def study(ids, n):
    w, ports, t = scene()
    family = []
    g = ports["oval"]
    plant = InspectionPlant(HEAD_COM_MM)
    for key in ("A1-006", "A1-074", "A1-054", "A1-037", "A1-053", "A2-007", "A3-001"):
        (file,) = (J / "verified").glob(key + "*.json")
        (item,) = read_gz(J / "receipts" / (file.stem + ".json.gz"))
        route = item["trace"]
        s = route["steering"][-1]["knots"][-1]
        family.append(
            (
                key,
                np.array(route["root_frame"]),
                np.asarray(s["nodes_mm"]),
                np.asarray(s["head_frame"]),
                np.array(s["z"]),
                np.array(s["tensions_N"]),
            )
        )
    windows = {r["id"]: r["poses"] for r in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    for i in ids:
        choices = []
        for key, b, ns, F, z, f in family:
            for k, window in enumerate(windows[i]):
                R = np.array(window["frame"])
                Q = R @ F.T
                y = Q @ b
                if y[:, 0] @ g.normal > -0.12:
                    continue
                p = (ns - ns[-1]) @ Q.T + window["head_mm"]
                if (p[0] - y[:, 0] * 1020) @ g.normal <= g.x + 5.0:
                    continue
                cap = for_rims(g, centerline_segments(p), 31.5)
                walk = body_margin(w, p)
                up = np.linalg.norm((y - b)[1])
                loss = 90 * up + max(0, 8 - cap) + max(0, 8 - walk) + 0.13 * np.linalg.norm(p[0] - ns[0])
                choices.append((loss, key, k))
        done = set()
        for loss, key, k in sorted(choices):
            if key in done:
                continue
            done.add(key)
            b, ns, F, z, f = next(x[1:] for x in family if x[0] == key)
            seed = dict(root_frame=b, z=z, tension=f)
            label = i + "_near_" + key + "_" + str(k)
            file = J / "free" / (label + ".json")
            if file.exists():
                result = json.loads(file.read_text())
            else:
                try:
                    result = solve_free(
                        w, g, t[i], plant, seed, windows[i][k], label, rate=0.36, limit=20
                    )
                except FAILURES as exc:
                    result = dict(id=i, port="oval", name=label, result=str(exc))
                    save(file, result)
            if result["result"] == "loaded" or len(done) >= n:
                break


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("ids", nargs="+")
    a.add_argument("--sources", type=int, default=2)
    args = a.parse_args()
    study(args.ids, args.sources)
