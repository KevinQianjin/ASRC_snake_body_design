"""Convert refitted capture candidates into independently tested return attempts."""

import argparse
import numpy as np
from common import J, scene
from track import process

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="+")
    a.add_argument("--step", type=float, default=2.0)
    a.add_argument("--retreat", type=float, default=24.0)
    a.add_argument("--refresh", type=int, default=1)
    a.add_argument("--suffix", default="exit")
    a.add_argument("--rebalance", action="store_true")
    opt = a.parse_args()
    w, ports, t = scene()
    for name in opt.names:
        data = dict(np.load(J / "holds" / (name + ".npz")))
        i = str(data["id"])
        process(
            w,
            ports,
            t,
            i,
            ports[str(data["port"])],
            name + "_" + opt.suffix,
            data["base"],
            data["root"],
            data,
            opt.step,
            opt.retreat,
            opt.refresh,
            opt.rebalance,
        )
