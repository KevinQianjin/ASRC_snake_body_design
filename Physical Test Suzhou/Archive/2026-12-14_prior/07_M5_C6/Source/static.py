"""Final position checks. Nominal hard parts, no interference fits or torque."""

from links import *
from inspect_fit import guides


def main():
    ob = objs()
    names = list(ob)
    guideParts = [n for n in names if n[0] in "NP"]
    # include the old outer stations at their final locations only
    for name, k in guides("M5"):
        if "24_" in name:
            ob[name] = k
    allparts = list(ob)
    report = {}
    for sel in (2, 3):
        hits = []
        checks = 0
        vmax = 0.0
        largest = ""
        near = []
        for n in range(4):
            a = HINGES[n]
            ob["blade%02d" % (2 * n + 1)] = loc(m("F" + str(sel)), leaf_tf(a))
        for x, y in itertools.combinations(allparts, 2):
            if not (
                {x, y} & set(guideParts)
                or any(n.startswith("blade") and int(n[5:]) % 2 for n in (x, y))
            ):
                continue
            if sel == 3 and not any(
                n.startswith("blade") and int(n[5:]) % 2 for n in (x, y)
            ):
                continue
            checks += 1
            p = ob[x]
            q = ob[y]
            if bounds(p, q) > 1.0e-6:
                continue
            ov = touch(p, q)
            if ov > vmax:
                vmax = ov
                largest = x + "_" + y
            if ov > 1.0e-4:
                hits.append([x, y, ov])
        print(sel, checks, "hits", hits[:20], vmax, largest, flush=True)
        report["F" + str(sel)] = dict(
            pair_screen=checks,
            positive=hits,
            maximum_volume_mm3=vmax,
            maximum_pair=largest,
        )
    report["definition"] = (
        "Final nominal straight M5. F2 against unchanged parts, end disks, rings, rod, eight 2 mm ropes, assembled external guides, screws, nuts and pins. F3 repeats changed pairs only. Through nut engagement is represented with a clearance envelope, no threads. AABB pruning, interference threshold 1.e-4 mm3."
    )
    report["old_outer"] = allparts[len(names) :]
    report["installed_new_dry_parts"] = guideParts
    save("static", report)


if __name__ == "__main__":
    main()
