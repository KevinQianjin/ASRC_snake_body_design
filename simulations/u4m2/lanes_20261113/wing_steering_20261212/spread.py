"""Carry the same final feed detour to existing, gravity-equivalent fixtures."""

from setup_study import np, J
from mirror import reflect
import argparse


def propagate(name, inputs):
    src = dict(np.load(J / "proposals" / (name + ".npz")))
    for pattern in inputs:
        for path in sorted((J / "proposals").glob(pattern + ".npz")):
            d = dict(np.load(path))
            used = reflect(src) if "_mirror_" in path.stem else src
            np.testing.assert_allclose(d["base"][1], used["base"][1], atol=1.0e-12, rtol=0.0)
            keep = np.r_[0, 2 : len(used["z"])]
            for k in ("z", "tension", "rest", "depth"):
                np.testing.assert_allclose(used[k][keep], d[k], atol=1.0e-10, rtol=0.0)
            out = dict(d, **{k: used[k] for k in ("z", "rest", "tension", "depth")})
            out["root"] = d["root"][0] + used["depth"][:, None] * d["base"][:, 0]
            np.testing.assert_allclose(out["root"][keep], d["root"], atol=1.0e-8, rtol=0.0)
            np.savez_compressed(path.with_name(path.stem + "_detour.npz"), **out)
            print(path.stem)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("inputs", nargs="+")
    args = p.parse_args()
    propagate(args.name, args.inputs)
