"""Pull each registered equilibrium back toward a certified straight entry."""

from bay import scene, J, read, np, save
from limits import limit
from uncapped import walk
from withdraw import solve_step
from escape import update
from passage import gradient
from place_routes import FAILURES
from retrieval import rankfeed, store_path, candidate
from refined import Refined
from rod_catalog import InspectionPlant, HEAD_COM_MM, FixedWinch
from unittest.mock import patch
import retrieval, sys, time, argparse


def attempt(w, g, t, file, tag, opt, plant):
    d = dict(np.load(file))
    b = d["base"]
    x = d["root"]
    name = file.stem + "_" + tag
    assert b[1, 0] > 0 and str(d["port"]) == "oval" and g.label == "oval"
    s = x - 1020 * b[:, 0]
    rec = dict(id=t["id"], name=name, access=g.label)
    try:
        with (
            limit(np.inf, True),
            patch.object(retrieval, "constraints", gradient),
            patch.object(retrieval, "solve_step", update if opt.qp else solve_step),
        ):
            plant.orient(b)
            p = candidate(plant, FixedWinch(plant), g, b, x, d["z"], d["tension"].ravel(), 0.0)
            gu = Refined(g, b[:, 0], s)
            ok, gaps, why = rankfeed(w, gu, p)
            if ok:
                store_path(name, t, g, b, s, [p])
                print(name, "direct", gaps)
                rec.update(result="direct", steps=0, projection=gaps)
            elif not opt.direct:
                walk(
                    w,
                    g,
                    t,
                    b,
                    x,
                    d,
                    name,
                    limit=opt.steps,
                    base_step=opt.step,
                    retreat=opt.retreat,
                    refresh=opt.refresh,
                    clear=opt.clear,
                    horizon=opt.horizon,
                    feed_weight=opt.feed,
                    refined=True,
                    locked=True,
                )
                rec.update(result="walk" if (J / "proposals" / (name + ".npz")).exists() else "open")
            else:
                rec.update(result="miss", projection=gaps, why=why)
    except FAILURES as exc:
        rec.update(result="rejected", reason=str(exc))
        print(name, exc)
    save(J / "departures" / (name + ".json"), rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--step", type=float, default=3.8)
    ap.add_argument("--retreat", type=float, default=9.0)
    ap.add_argument("--clear", type=float, default=7.7)
    ap.add_argument("--horizon", type=float, default=700.0)
    ap.add_argument("--feed", type=float, default=0.75)
    ap.add_argument("--refresh", type=int, default=3)
    ap.add_argument("--qp", action="store_true")
    ap.add_argument("--direct", action="store_true")
    ap.add_argument("--tag", default="pull")
    ap.add_argument("ids", nargs="*")
    opt = ap.parse_args()
    w, gs, ts = scene()
    g = gs["oval"]
    (J / "departures").mkdir(exist_ok=True)
    model = InspectionPlant(HEAD_COM_MM)
    for key in opt.ids or sorted(ts):
        for file in sorted((J / "holds").glob(key + "*.npz")):
            if (J / "departures" / (file.stem + "_" + opt.tag + ".json")).exists():
                continue
            if any((J / "proposals").glob(key[:6] + "*.npz")):
                break
            attempt(w, g, ts[key[:6]], file, opt.tag, opt, model)


if __name__ == "__main__":
    main()
