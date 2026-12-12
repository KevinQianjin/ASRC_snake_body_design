"""Search the edge cases, reusing contact-matched seeds without altering the target locations."""

from train_stations import *
from sweep_rows import roof_seed


def extend(
    env,
    plant,
    name,
    label,
    ids,
    mirror=False,
    gap=0.07,
    c=0.94,
    steps=18,
    reg=0.10,
    tweight=0.29,
    fixture=0.01,
    winch=27.94,
    locked=False,
    tilt=True,
):
    d, q = roof_seed(env, name, ids, mirror)
    return solve_views(
        env,
        plant,
        12,
        d,
        q,
        "p12_" + label,
        steps=steps,
        caps=[winch, 99.88, 24 + c],
        low=2.53,
        body_res=gap,
        box_res=gap,
        view_res=gap,
        reg=reg,
        fixture=fixture,
        tweight=tweight,
        remodel=not locked,
        tilt=tilt,
    )


def main():
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    families = [
        ("p112_bend", "rear", [42, 45, 48, 51, 54, 57]),
        ("p12_line", "long", [6, 9, 12, 15, 18, 21, 24, 27, 30]),
        ("p13_bend", "mid", [24, 27, 30, 33, 36, 39, 42, 45]),
        ("p14_rot", "start", [3, 6], True),
        ("p111_bend", "lo", [3, 6, 9, 12, 15, 18]),
        ("p12_line", "loose", [3, 6, 9, 12, 15, 18, 21]),
        ("p112_bend", "dual", [3, 6, 9, 12, 15, 18, 21], True),
        ("p14_rot", "tail", [57, 60, 63]),
        ("p112_bend", "mid2", [33, 36, 39, 42, 45, 48, 51, 54, 57]),
    ]
    for idx in map(int, sys.argv[1:]):
        try:
            extend(env, p, *families[idx])
        except Exception:
            traceback.print_exc()


if __name__ == "__main__":
    main()
