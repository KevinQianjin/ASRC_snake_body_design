"""Build lower-load variants and keep bridge failures as search diagnostics."""

from balanced import *
from splice import around_id
from joins import pose


def tests():
    c = bridge_cases()
    c.update(
        {
            "short": ("p04_middle_main_trim_s", "A1-028", "p04_central", "A1-030"),
            "short2": ("p04_middle_main_trim_s", "A1-026", "p04_central", "A1-030"),
            "short3": ("p04_middle_main_trim_s", "A1-028", "p04_central", "A1-032"),
            "short4": ("p04_middle_main_trim_s", "A1-026", "p04_central", "A1-032"),
            "short5": ("p04_middle_main_trim_s", "A1-024", "p04_central", "A1-032"),
            "back4": ("p03_far_bal_outer_r", "A1-050", "p03_five_firm", "A1-046"),
            "back5": ("p03_far_bal_outer_r", "A1-052", "p03_five_firm", "A1-048"),
            "back6": ("p03_far_bal_outer_r", "A1-050", "p03_five_firm", "A1-048"),
            "back7": ("p03_far_bal_outer_r", "A1-052", "p03_five_trim", "A1-046"),
            "back8": ("p03_far_bal_outer_r", "A1-050", "p03_five_trim", "A1-044"),
        }
    )
    return c


def run(env, p, name, case=None, debug=0, tag="", gap=0.7):
    v = case or tests()[name]
    path = make_link(env, p, name, v, gap=gap, tag=tag, debug=debug)
    if path is None:
        return
    return attach(env, *v, name + tag)


def review(env, p, k):
    try:
        run(env, p, k)
    except Exception:
        traceback.print_exc()


if __name__ == "__main__":
    env = Scene()
    p = InspectionPlant(HEAD_COM_MM)
    for key in sys.argv[1:]:
        review(env, p, key)
