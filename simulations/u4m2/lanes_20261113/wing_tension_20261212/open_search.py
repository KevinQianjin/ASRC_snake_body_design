"""One independently ranked load continuation per target, with no force ceiling.

Only the large round port supplies a start. A full-volume replay still
has to succeed. Failure at one start says nothing about global infeasibility.
"""

from limits import J, PRE, read_gz, np
from limits import FREE_BEND
from underside import scene, read, transform
from upfit import search, InspectionPlant, HEAD_COM_MM
import csv
import argparse


def run(opt):
    w, ports, t = scene()
    R = transform()
    bank = dict(np.load(J / "upward/poses.npz"))
    windows = {v["id"]: v["poses"] for v in read_gz(J / "prev/inputs/optical-windows.json.gz")}
    source = {r["id"]: r for r in csv.DictReader((PRE / "fasteners.csv").open())}
    queue = []
    for i in t:
        opts = []
        for key in ("rib-1",):
            if opt.port and key != opt.port:
                continue
            for rec in read(J / "upward" / f"{i}_{key}.json"):
                opts.append((rec["score"], key, rec))
        if not opts:
            print("No ranked starts", i)
            continue
        if len(opts) <= opt.rank:
            continue
        score, port, trial = sorted(opts, key=lambda e: e[0])[opt.rank]
        priority = int(source[i]["evidence"] == "Verified round trip") + int(
            source[i]["new_pass"] == "0" and source[i]["evidence"] == "Verified round trip"
        )
        if FREE_BEND:
            cases = list((J / "free").glob(i + "_infN_rank0*.json"))
            first = read(cases[0]) if cases else {}
            priority = {"M6_above_limit": 0, "loaded": 3}.get(first.get("result"), 2)
            if i == "A2-045":
                priority = -1
        if not opt.ids or i in opt.ids:
            queue.append((priority, score, i, port, trial))
    plant = InspectionPlant(HEAD_COM_MM)
    for _, score, i, port, trial in sorted(queue):
        m = trial["index"]
        assert bank["names"][m] == trial["source"]
        seed = dict(root_frame=bank["bases"][m], z=bank["z"][m], tension=bank["tension"][m])
        pose = windows[i][trial["window"]]
        F = R @ pose["frame"] @ np.diag([1, trial["flip"], trial["flip"]])
        name = f"{i}_infN_rank{opt.rank}p{port[-1]}m{opt.mode}"
        if FREE_BEND:
            name = name.replace("_rank", "_unb")
        search(
            w,
            ports[port],
            t[i],
            plant,
            seed,
            F,
            R @ pose["head_mm"],
            name,
            np.inf,
            opt.mode,
            opt.rate,
            opt.steps,
        )


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--rank", type=int, default=0)
    a.add_argument("--port", default="rib-1", choices=["rib-1"])
    a.add_argument("--mode", type=int, default=1)
    a.add_argument("--rate", type=float, default=0.62)
    a.add_argument("--steps", type=int, default=9)
    a.add_argument("ids", nargs="*")
    run(a.parse_args())
