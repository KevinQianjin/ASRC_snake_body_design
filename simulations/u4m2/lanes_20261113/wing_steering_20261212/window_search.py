"""Re-solve candidate camera orientations from the closest recovered captures."""

import argparse
from setup_study import J, scene, np, read_gz
from retrieval import InspectionPlant, HEAD_COM_MM, local, FAILURES
from port_study import save
from free_pose import solve_free, shaft
from aperture_motion import body_margin
from native_clearance import centerline_segments, for_rims


def run(args):
    w, ports, ts = scene()
    wins = {r["id"]: r["poses"] for r in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    plant = InspectionPlant(HEAD_COM_MM)
    g = ports[args.port]
    for name in args.pairs:
        goal, src = name.split("=")
        seed = dict(np.load(J / "proposals" / (src + ".npz")))
        b = seed["base"]
        k = args.start
        plant.orient(b)
        nodes, ang, F = local(plant, seed["z"][k], g)
        ns = nodes[:50] @ b.T + seed["root"][k]
        F = b @ F
        scores = []
        for i, v in enumerate(wins[goal]):
            R = np.asarray(v["frame"])
            Q = R @ F.T
            y = Q @ b
            p = (ns - ns[-1]) @ Q.T + v["head_mm"]
            cap = for_rims(g, centerline_segments(p), 31.5)
            wall = body_margin(w, p)
            axis = shaft(g, p, y, args.center)
            base = 90 * np.linalg.norm((y - b)[1]) + 0.11 * np.linalg.norm(p[0] - ns[0])
            scores.append(
                (base + max(0.0, 7 - cap) + max(0.0, 7 - wall) + 0.35 * max(0.0, -axis.min()), i)
            )
        state = dict(root_frame=b, z=seed["z"][k], tension=seed["tension"][k])
        for score, i in sorted(scores)[args.skip : args.skip + args.limit]:
            label = goal + "_" + args.tag + "_" + src + "_" + str(k) + "_" + str(i)
            dest = J / "free" / (label + ".json")
            if dest.exists():
                continue
            try:
                result = solve_free(
                    w,
                    g,
                    ts[goal],
                    plant,
                    state,
                    wins[goal][i],
                    label,
                    rate=args.rate,
                    limit=24,
                    align=args.center,
                )
            except FAILURES as e:
                save(dest, dict(id=goal, name=label, result=str(e)))
                print(label, e)
                continue
            if result["result"] == "loaded" and not args.keep:
                break


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("pairs", nargs="+")
    a.add_argument("--start", type=int, default=0)
    a.add_argument("--limit", type=int, default=4)
    a.add_argument("--skip", type=int, default=0)
    a.add_argument("--rate", type=float, default=0.38)
    a.add_argument("--tag", default="win")
    a.add_argument("--center", action="store_true")
    a.add_argument("--keep", action="store_true")
    a.add_argument("--port", default="oval")
    run(a.parse_args())
