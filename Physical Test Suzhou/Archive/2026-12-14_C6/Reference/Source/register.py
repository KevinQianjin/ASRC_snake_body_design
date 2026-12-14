"""Bind printed objects to their installed coordinates. Keep setup pieces in the count."""

from modm import *
import csv

jobs = [
    ("C01", "M5", -12),
    ("C04", "M5", -24),
    ("T01", "Trial", 0),
    ("T08", "U1", 0),
    ("T08", "U2", 0),
    ("T08", "U3", 0),
    ("T09", "U4", 0),
    ("P06", "M5", 0),
    ("K02", "M5", 0),
    ("C05", "M5", 12),
    ("P08", "M6", 0),
    ("K02", "M6", 0),
    ("C05", "M6", -12),
    ("C05", "M6", 12),
]


def make_index():
    beds = json.loads((OUT / "Checks/plates.json").read_text())
    studio = json.loads((OUT / "Checks/studio.json").read_text())
    urows = json.loads((R / "05_Records/M2/assembly.json").read_text())
    assemblies = {k: positions(k) for k in ["M5", "M6"]}
    registered = {}
    labels = []
    folder = OUT / "Lists"
    folder.mkdir(exist_ok=True)
    samples = [
        [
            "run",
            "module",
            "plate",
            "project",
            "pieces",
            "grams_est",
            "seconds_est",
            "spool",
            "result",
            "notes",
        ]
    ]
    gauges = [
        [
            "module",
            "station_z_mm",
            "blade_angle_deg",
            "run",
            "blade_ID",
            "pin_ID",
            "diameter_mm",
            "length_mm",
            "coupon",
            "free_fit",
            "both_ends_captured",
            "ten_reversals",
            "damage_or_play",
            "notes",
        ]
    ]
    for run, (code, mod, z) in enumerate(jobs, 1):

        def slot(i, k):
            if code == "T01":
                return [
                    "Leaf 02 coupon base",
                    "Leaf 02 coupon head",
                    "Leaf 02 coupon base tab",
                    "Leaf 02 coupon head tab",
                ][i - 1], None
            if mod.startswith("U"):
                row = urows[i - 1]
                f = (
                    "distal A anchor and four tab pads"
                    if k == "B23"
                    else row["feature"]
                )
                assert k == row["part"] or (i == 2 and mod == "U4" and k == "B23")
                return f, row["assembly_from_stl"]
            body = assemblies[mod]
            if k in ("A", "B", "D", "E"):
                pos = z if k in ("A", "B") else int(math.copysign(24, z))
                label = str(pos) + ("/A" if k in ("A", "D") else "/B")
                desc = f"guide at Z = {pos:+} mm, " + (
                    "base half" if k in ("A", "D") else "head half"
                )
            elif k in ("K2", "B10"):
                n = 2 * (i - 1) if i < 5 else 1 + 2 * (i - 5)
                label = "rib" + str(n)
                desc = f"blade at {old.AXES['M'][n]} deg"
                if k == "K2":
                    for pos in UNITS:
                        gauges.append(
                            [mod, pos, old.AXES["M"][n], run, "K02-" + str(i).zfill(2)]
                            + [""] * 9
                        )
            elif k == "B12":
                label = "ring" + str(i - 3)
                desc = f"R{i - 2} z={old.STATIONS['M'][i - 3]} mm"
            elif k.startswith("B"):
                label = k
                desc = {
                    1: "proximal disk",
                    2: "distal disk, " + ("B" if mod == "M5" else "C") + " anchor",
                }[i]
            else:
                return {
                    "S": "spacer, remove and reuse",
                    "W": "wide nut holder, inner only",
                    "V": "narrow nut holder",
                    "Q1": "tight control",
                    "Q2": "primary gauge",
                    "Q3": "larger gauge",
                }[k], None
            assert body[label][0] == k
            return desc, body[label][1].tolist()

        data = beds[code]
        t = studio[code]
        samples.append(
            [
                run,
                mod,
                code,
                data["filename"],
                len(data["items"]),
                t["estimated_g"],
                t["estimated_s"],
                "",
                "",
                "",
            ]
        )
        for i, ob in enumerate(data["items"], 1):
            k = ob["part"]
            note, P = slot(i, k)
            bag = f"{run:02d}/" + ob["id"]
            target = (
                mod if P is not None else "Tools" if k in ("V", "W", "S") else "Trial"
            )
            alt = beds["K03"]["items"][i - 1] if code == "K02" else None
            labels.append(
                [
                    bag,
                    run,
                    target,
                    ob["id"],
                    k,
                    note,
                    data["filename"],
                    ob["file"],
                    alt["id"] if alt else "",
                    alt["file"] if alt else "",
                ]
            )
            if P is not None:
                registered[bag] = dict(
                    module=mod,
                    item=ob["id"],
                    STL=ob["file"],
                    feature=note,
                    assembly_from_stl=P,
                )

    def write(name, items):
        with (folder / name).open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(items)

    write("Plate_runs.csv", samples)
    write(
        "Part_index.csv",
        [
            [
                "bag",
                "run",
                "location",
                "object",
                "part",
                "function",
                "project",
                "spare_STL",
                "only_if_K03_object",
                "only_if_K03_STL",
            ]
        ]
        + labels,
    )
    write("Pin_fit.csv", gauges)
    assert (
        len(gauges) == 33
        and len(labels) == 141
        and len(set(it[0] for it in labels)) == 141
        and len(registered) == 116
    )
    for m in ["U1", "U2", "U3", "U4", "M5", "M6"]:
        items = [v for v in registered.values() if v["module"] == m]
        assert len(items) == (18 if m.startswith("U") else 22)
        if m.startswith("M"):
            assert len({v["feature"] for v in items}) == 22
            for z in UNITS:
                assert len([v for v in items if f"Z = {z:+} mm" in v["feature"]]) == 2
    save("placement", registered)
    print(
        len(labels),
        len(registered),
        len(gauges) - 1,
        sum(a[5] for a in samples[1:]),
        sum(a[6] for a in samples[1:]),
    )


if __name__ == "__main__":
    make_index()
