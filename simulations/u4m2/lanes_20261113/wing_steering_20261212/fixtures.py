"""Check shifted fixtures for difficult steering endpoints without changing load."""

import argparse
from setup_study import J, np, scene
from borrow import check_windows
from mirror import reflect


def test(w, ports, t, name, goals, power, mirror):
    raw = dict(np.load(J / "proposals" / (name + ".npz")))
    if mirror:
        out = reflect(raw)
        delta = np.r_[0.0, 0.0, 2.0 * t[str(raw["id"])]["center_mm"][2]]
        out["root"] += delta
        out["support"] += delta
        name += "_mirror"
        np.savez_compressed(J / "proposals" / (name + ".npz"), **out)
    for goal in goals:
        check_windows(w, ports[str(raw["port"])], t[goal], name, power, -1, 3)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("requests", nargs="+")
    a.add_argument("--power", type=int, default=13)
    a.add_argument("--mirror", action="store_true")
    opt = a.parse_args()
    w, ports, t = scene()
    for r in opt.requests:
        name, goals = r.split("=")
        test(w, ports, t, name, goals.split(","), opt.power, opt.mirror)
