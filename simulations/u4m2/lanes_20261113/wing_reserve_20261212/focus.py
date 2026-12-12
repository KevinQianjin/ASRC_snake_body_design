"""Train alternate stations for subsets that set the global bottleneck."""

from refine_train import *


def studies():
    for tag, ids in [
        ("inner", range(42, 49, 2)),
        ("outer", range(50, 77, 2)),
        ("ends", range(68, 77, 2)),
        ("long", range(42, 67, 2)),
        ("span", range(46, 77, 2)),
        ("short", [42, 44]),
    ]:
        yield "p03_far_bal", tag, dict(ids=ids)
    for src, tag, ids in [
        ("p04_trio", "tip", [40]),
        ("p04_trio", "double", [36, 38]),
        ("p04_trio", "end2", [38, 40]),
        ("p04_middle", "main", [3] + list(range(4, 29, 2))),
        ("p04_middle", "end", range(30, 35, 2)),
        ("p03_far", "zone", range(50, 67, 2)),
        ("p03_far", "midder", range(46, 69, 2)),
        ("p04_trio", "one36", [36]),
        ("p04_trio", "one38", [38]),
        ("p03_far", "one42", [42]),
        ("p03_far", "one76", [76]),
        ("p03_far", "one46", [46]),
        ("p03_far", "one44", [44]),
    ]:
        yield src, tag, dict(ids=ids)
    for k in ("p03_far", "p04_trio", "p04_middle"):
        yield k, "force", dict(pressure=(1.0, 0.125, 0.08), low=2.52, res=0.035)
        yield k, "turn", dict(pressure=(0.15, 1.0, 0.45), low=2.52, res=0.035)
        yield k, "free", dict(pressure=(1.0, 1.0, 0.45), low=2.515, res=0.023)


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    cases = list(studies())
    for idx in map(int, sys.argv[1:]):
        key, tag, kw = cases[idx]
        try:
            improve(
                env,
                p,
                key,
                tag,
                steps=16,
                fixture=0.002,
                center=0.006,
                reg=0.04,
                tw=0.045,
                **kw,
            )
        except Exception:
            traceback.print_exc()
