"""Compare rolling look-ahead with full-shape alignment from difficult captures."""

import argparse
import numpy as np
from common import J, loaded, scene
from place_routes import FAILURES
from port_study import save
from retrieval import IDS, walk

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("ids", nargs="+")
    a.add_argument("--horizon", type=float, default=185.0)
    a.add_argument("--weight", type=float, default=2.6)
    a.add_argument("--retreat", type=float, default=15.0)
    a.add_argument("--suffix", default="look")
    a.add_argument("--refresh", type=int, default=2)
    a.add_argument("--limit", type=int, default=55)
    a.add_argument("--bend", type=float, default=1.0)
    a.add_argument("--circle", action="store_true")
    a.add_argument("--refined", action="store_true")
    a.add_argument("--locked", action="store_true")
    a.add_argument("--bias", type=float, default=0.0)
    a.add_argument("--resume", default=None)
    a.add_argument("--wall", type=float, default=1.0)
    args = a.parse_args()
    w, ports, t = scene()
    for src in args.ids:
        if src in IDS:
            d, s, b, x = loaded(src)
            port = d["entry"]
            i = src
        else:
            s = dict(np.load(J / "holds" / (src + ".npz")))
            i = str(s["id"])
            b = s["base"]
            x = s["root"]
            port = str(s["port"])
        name = src + "_" + args.suffix
        try:
            walk(
                w,
                ports[port],
                t[i],
                b,
                x,
                s,
                name,
                limit=args.limit,
                base_step=2.0,
                clear=8.0,
                refresh=args.refresh,
                retreat=args.retreat,
                horizon=args.horizon,
                feed_weight=args.weight,
                bend_weight=args.bend,
                circle=args.circle,
                refined=args.refined,
                locked=args.locked,
                bias=args.bias,
                resume=args.resume,
                wall_weight=args.wall,
            )
        except FAILURES as e:
            save(J / "failures" / (name + ".json"), dict(name=name, reason=str(e)))
            print(name, "failed", e)
