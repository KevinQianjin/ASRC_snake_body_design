"""Per-sector continuation with measured bottleneck and reference force limits."""

from refine_train import *


def cases():
    yield (
        8,
        "pair",
        dict(
            pressure=None,
            low=2.62,
            res=0.039,
            reg=1.4,
            tw=0.38,
            caps=[24.9, 93.0, 23.65],
        ),
    )
    yield (
        8,
        "pairB",
        dict(
            pressure=None,
            low=2.62,
            res=0.035,
            reg=0.35,
            tw=0.23,
            caps=[23.0, 93.0, 23.3],
        ),
    )
    yield (
        8,
        "pairC",
        dict(
            pressure=(1.0, 0.1, 0.42), goal=2.6, res=0.05, reg=0.6, tw=0.35, center=0.01
        ),
    )
    yield (
        "p03_five",
        "trim",
        dict(res=0.024, low=2.512, goal=3.0, tw=0.046, fixture=0.002, center=0.008),
    )
    yield (
        "p03_new40",
        "trim",
        dict(res=0.025, low=2.52, goal=3.0, fixture=0.002, center=0.008),
    )
    yield (
        "p04_middle_main",
        "trim",
        dict(res=0.031, low=2.52, goal=2.3, fixture=0.002, center=0.01),
    )
    yield (
        "p10_safe",
        "trim",
        dict(res=0.06, low=2.53, goal=2.25, fixture=0.004, center=0.01),
    )
    yield (
        "p10_safe",
        "firm",
        dict(pressure=None, res=0.08, low=2.55, caps=[25.74, 97.8, 23.83], reg=0.085),
    )
    yield (
        "p03_five",
        "firm",
        dict(
            pressure=None,
            res=0.035,
            low=2.52,
            caps=[25.89, 97.93, 23.92],
            reg=0.035,
            tw=0.036,
        ),
    )
    yield (
        "p04_middle_main",
        "firm",
        dict(
            pressure=None,
            res=0.04,
            low=2.525,
            caps=[25.89, 97.94, 23.92],
            reg=0.05,
            tw=0.10,
        ),
    )
    yield (
        8,
        "pairD",
        dict(
            pressure=None,
            low=2.62,
            res=0.02,
            reg=2.0,
            tw=0.44,
            tilt=False,
            caps=[25.74, 94.0, 23.84],
        ),
    )
    yield "p04_middle_main", "first", dict(ids=[3, 4, 6, 8, 10], res=0.08, goal=3.5)
    yield "p04_middle_main", "mid", dict(ids=range(12, 29, 2), res=0.075, goal=3.5)
    yield (
        "p03_five",
        "last",
        dict(ids=[40, 42, 44], res=0.035, low=2.526, goal=3.2, fixture=0.002),
    )
    yield (
        "p04_middle_main",
        "low",
        dict(ids=[3] + list(range(4, 25, 2)), res=0.059, goal=3.0),
    )
    yield "p04_middle_bal", "bridge", dict(ids=range(26, 35, 2), res=0.055, goal=3.25)
    yield (
        "p03_new40",
        "press",
        dict(pressure=(1.0, 0.6, 0.2), res=0.06, low=2.55, goal=3.0, center=0.007),
    )
    yield (
        "p04_middle_bal",
        "press",
        dict(pressure=(1.0, 0.6, 0.2), res=0.06, low=2.55, goal=3.0, center=0.007),
    )


if __name__ == "__main__":
    p = InspectionPlant(HEAD_COM_MM)
    env = Scene()
    for idx in map(int, sys.argv[1:]):
        src, tag, kw = list(cases())[idx]
        try:
            improve(env, p, src, tag, steps=15, **kw)
        except Exception:
            traceback.print_exc()
