"""Choose among the tested row splits. Perform the final geometric and load audit on the winning schedule."""

from tour import *
from setup_order import best_order
from audit_caps import audit
from timing import estimate
from itertools import product


def examine(write=True):
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    old = read(OUT / "grouped/sweeps.json")
    archive = {r["name"]: r for r in old}
    choices = []

    def item(k, lo, hi):
        ids = ["A2-%03d" % j for j in range(lo, hi + 1, 3)]
        f = L / "reroute" / (k + "_%d_%d.json" % (lo, hi))
        if not f.exists():
            save(f, collect(G, g, k, ids, archive, refine=1))
        return read(f)

    fixed = [
        r
        for r in old
        if r["name"]
        not in [
            "A2-036_smooth_fl_short",
            "A2-036_east_short",
            "A2-027_smooth_fl_short",
            "A2-027_smooth_short",
            "A2-063_bend",
        ]
    ]
    rows = [item("A2-036_wide_fl_short", 3, 27), item("A2-027_wide_short", 3, 30)]
    for anchor in rows:
        low = 30 if "036" in anchor["name"] else 33
        for cutoff in [36, 39, 42, 45, 48, 51]:
            choices.append(
                [
                    anchor,
                    item("A2-027_smooth_fl_short", low, cutoff),
                    item("A2-036_east_short", cutoff + 3, 57),
                    item("A2-063_bend", 60, 63),
                ]
            )
    for k in ["A2-027_wideS1_fl_short", "A2-027_wideS2_fl_short"]:
        choices.append([rows[1], item(k, 33, 57), item("A2-063_bend", 60, 63)])
    candidates = []
    for v in choices:
        plan = fixed + v
        seconds = np.array([estimate(j) for j in plan]).sum(axis=0)
        order, extra = best_order(plan)
        candidates.append(
            dict(
                passes=len(plan),
                nominal_s=float(sum(seconds)),
                load_and_exit_s=seconds[0],
                moves_s=seconds[1],
                dwell_s=seconds[2],
                exterior_scenario_s=extra,
                signature=" | ".join(
                    j["name"] + " " + ",".join(sorted(e["id"][3:] for e in j["path"] if "id" in e))
                    for j in v
                ),
                jobs=order,
            )
        )
    candidates.sort(key=lambda d: (d["nominal_s"], d["exterior_scenario_s"]))
    for i, x in enumerate(candidates):
        print(
            i,
            x["passes"],
            round(x["nominal_s"], 3),
            round(x["exterior_scenario_s"], 3),
            x["signature"][:83],
        )
    if write:
        audit.OUT = OUT
        audit.table("candidates.csv", [{k: v for k, v in r.items() if k != "jobs"} for r in candidates])
    return candidates


if __name__ == "__main__":
    options = examine()
    ix = 0 if "--second" not in sys.argv else 1
    winner = options[ix]["jobs"]
    prepare(winner, OUT)
    if "--audit" in sys.argv:
        compile_plan(OUT)
