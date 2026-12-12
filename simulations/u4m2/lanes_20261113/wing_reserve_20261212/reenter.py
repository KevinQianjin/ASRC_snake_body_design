"""Rebuild low-load exposures as verified multi-stop excursions."""

from refine_links import *
from refine_train import seeds
from kinematics import get, batch
from sequence import duration
from splice import attach, adapt, pose
from guards import save
import re

HARD = [26.28, 98.29, 24.145]


def inspect(
    env,
    p,
    src,
    j,
    anchor=None,
    tag="r",
    hard=HARD,
    skip=4.0,
    gap=0.58,
    turns=50,
    cap=None,
    net=True,
    verbose=False,
    bias=0.0,
    advance=1.0,
    low=2.58,
):
    rec = read(H / "holds" / (src + ".json"))
    d = dict(np.load(H / "holds" / (src + ".npz")))
    lo, high, m5, m6 = quality(d)
    print(
        "STATION",
        src,
        np.round([lo, high, m5, m6], 4),
        len(rec["keys"]) - len(rec["failed"]),
        flush=True,
    )
    assert max(high - hard[0], m5 - hard[1], m6 - hard[2]) < 1.0e-6
    if anchor is not None and isinstance(anchor, int):
        anchor = next(k for k in rec["keys"] if int(k[-3:]) == anchor)
    if cap is None:
        cap = list(np.asarray(hard) - [0.30, 0.31, 0.27])
    name = follow(
        env,
        p,
        src,
        tag,
        anchor,
        skip,
        turns,
        cap,
        low,
        gap,
        bias,
        advance,
        j,
        verbose,
        hard,
    )
    if name and net:
        job = route(env, name, level=1, verbose=verbose)
        if job:
            print("PREDICT", name, duration(job).round(2), flush=True)
    return name


CASE = [
    ("p04_middle_main", 4, 16),
    ("p03_far_bal_outer", 3, 56),
    ("p11_slim_bal", 11, 63),
    ("p12_pack_bal", 112, 42),
    ("p12_pack3_bal", 12, 21),
    ("p02_new_bal", 2, 2),
    ("p05_bal", 5, None),
    ("p06_bal", 6, None),
    ("p08_bal", 8, 79),
    ("p10_safe", 10, 17),
    ("p10_mirror", 10, 17),
    ("p10_main", 10, 17),
    ("p04_middle_bal", 4, 16),
    ("p03_far_bal", 3, 56),
    ("p12_mirror", 12, 21),
    ("p12_m8", 12, 21),
    ("p12_m9", 12, 21),
    ("p12_m10", 12, 21),
    ("p12_m11", 112, 42),
]


def main():
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    ap = argparse.ArgumentParser()
    ap.add_argument("indices", nargs="+", type=int)
    ap.add_argument("--tag", default="r")
    ap.add_argument("--max", nargs=3, type=float, default=HARD)
    ap.add_argument("--cap", nargs=3, type=float)
    ap.add_argument("--skip", type=float, default=4.0)
    ap.add_argument("--gap", type=float, default=0.58)
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    for i in args.indices:
        try:
            inspect(
                env,
                p,
                *CASE[i],
                tag=args.tag,
                hard=args.max,
                skip=args.skip,
                gap=args.gap,
                cap=args.cap,
                verbose=args.verbose,
            )
        except Exception:
            traceback.print_exc()


if __name__ == "__main__":
    main()
