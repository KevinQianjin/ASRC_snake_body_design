"""Test a 26 N, 98 degree and 24 degree mission from the trained families."""

from reenter import *
from splice import auxiliary
from joins import stats
from sector import trial
from refine_train import improve
from sequence import profile, point, arrange, export, view, read
from kinematics import get, check, shape, link_time, frame_rule
from cross import repair
from itertools import product
import os

STRICT = [25.99, 97.99, 23.99]


def unit(
    env,
    p,
    src,
    j,
    anchor,
    tag="s",
    skip=4.0,
    gap=0.58,
    hard=STRICT,
    cap=None,
    net=True,
    bias=0.0,
    verbose=False,
    advance=1.0,
):
    return inspect(
        env,
        p,
        src,
        j,
        anchor,
        tag,
        hard,
        skip,
        gap,
        55,
        cap,
        net,
        verbose,
        bias,
        advance,
    )


def fit_group(env, p, src, extra):
    return improve(
        env,
        p,
        src,
        extra,
        pressure=(1.0, 1.0, 0.5),
        steps=18,
        fixture=0.002,
        low=2.52,
        res=0.035,
        goal=2.65,
        center=0.01,
        reg=0.043,
        tw=0.052,
    )


def batch(env, p, ids):
    for i in ids:
        try:
            if i == 0:
                unit(env, p, "p04_middle_main_trim", 4, 16)
            if i == 1:
                unit(env, p, "p10_safe_firm", 10, 17)
            if i == 2:
                unit(env, p, "p10_main", 10, 17)
            if i == 3:
                unit(
                    env,
                    p,
                    "p03_far_bal_outer",
                    3,
                    56,
                    tag="calm",
                    cap=[25.35, 97.6, 23.65],
                )
            if i == 4:
                unit(
                    env, p, "p11_slim_bal", 11, 63, tag="calm", cap=[24.56, 97.0, 23.45]
                )
            if i == 5:
                unit(env, p, "p08_pairB", 8, 79)
            if i == 6:
                unit(env, p, "p10_safe_trim2", 10, 17)
            if i == 7:
                unit(env, p, "p04_middle_bal_trim2", 4, 16)
            if i == 8:
                unit(env, p, "p04_middle_main_low", 4, 16)
            if i == 9:
                unit(env, p, "p10_safe_trim", 10, 17, hard=[26.08, 98.1, 24.05])
            if i == 10:
                fit_group(env, p, "p10_end", "trim2")
            if i == 11:
                fit_group(env, p, "p10_safe_trim", "trim2")
            if i == 12:
                fit_group(env, p, "p04_middle_bal", "trim2")
            if i == 13:
                fit_group(env, p, "p03_five_trim", "trim2")
            if i == 14:
                fit_group(env, p, "p03_five", "trim3")
            if i == 15:
                unit(env, p, "p04_middle_main_firm", 4, 16)
            if i == 16:
                unit(
                    env,
                    p,
                    "p04_middle_main_trim",
                    4,
                    20,
                    tag="c",
                    cap=[25.2, 97.31, 23.54],
                )
            if i == 17:
                unit(env, p, "p08_pair", 8, 79)
            if i == 18:
                unit(
                    env,
                    p,
                    "p04_middle_main_trim",
                    4,
                    12,
                    tag="d",
                    cap=[25.3, 97.45, 23.50],
                )
            if i == 19:
                unit(env, p, "p10_safe_trim_trim2", 10, 17)
        except Exception:
            traceback.print_exc()


def bridge_cases():
    return {
        "tail": ("p04_middle_end", "A1-034", "p04_trio_double", "A1-036"),
        "tail2": ("p04_middle_end", "A1-034", "p04_trio_double", "A1-038"),
        "tail3": ("p04_middle_end", "A1-032", "p04_trio_double", "A1-036"),
        "back": ("p03_far_bal_outer_r", "A1-050", "p03_five_trim", "A1-046"),
        "back2": ("p03_far_bal_outer_r", "A1-050", "p03_five_trim", "A1-048"),
        "back3": ("p03_far_bal_outer_r", "A1-052", "p03_five_trim", "A1-048"),
        "rear": ("p12_pack_bal_r", "A2-042", "p12_head_bal", "A2-039"),
        "rear2": ("p12_pack_bal_r", "A2-042", "p12_head_bal", "A2-036"),
        "rear3": ("p12_pack_bal_r", "A2-045", "p12_head_bal", "A2-039"),
        "port": (9, "A1-002", "p08_pairB", "A1-080"),
        "port2": (9, "A1-001", "p08_pairB", "A1-079"),
        "port3": (9, "A1-002", "p08_pair", "A1-080"),
        "edge": ("p04_middle_main_trim_s", "A1-028", "p04_middle_end", "A1-030"),
        "edge2": ("p04_middle_main_trim_s", "A1-028", "p04_middle_end", "A1-032"),
        "edge3": ("p04_middle_main_trim_s", "A1-026", "p04_middle_end", "A1-030"),
        "right": ("p10_main_s", "A1-033", "p10_end_trim2", "A1-035"),
    }


def make_link(
    env, p, name, info, gap=0.7, tag="", caps=STRICT, from_cache=True, debug=0, cap=7
):
    left, i, right, j = info
    a, b = pose(left, i), pose(right, j)
    k = name + tag
    store = H / "extra" / (k + ".npz")
    if not (from_cache and store.exists()):
        print("CROSS", k, left, i, right, j, round(link_time(a, b), 2), flush=True)
        out = adapt(env, p, name, tag, gap, debug, cap, (a, b), caps)
        if out is None:
            return
    return store


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for key in sys.argv[1:]:
        if key.isdigit():
            batch(env, p, [int(key)])
        else:
            try:
                make_link(env, p, key, bridge_cases()[key])
            except Exception:
                traceback.print_exc()
