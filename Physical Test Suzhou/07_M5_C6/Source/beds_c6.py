"""Generate geometry-only 3MF plates. Slice in an isolated non-printer workspace."""

from common_c6 import *
import subprocess as sp
import plates as pl, preflight as pf


def builds():
    pl.OUT = OUT
    pl.STL.update({k: path(k) for k in KEYS})
    pl.name = lambda k: path(k).name
    # No supports. All normal exterior faces point down.
    kits = {
        "C01": (
            "C01_Trial_plus_first_AB",
            [
                ("A", 49, 132),
                ("B", 131, 132),
                ("Q1", 24, 78),
                ("Q2", 49, 78),
                ("Q3", 74, 78),
                ("W", 132, 78),
                *[("S", x, y) for y in [49, 26] for x in [26, 68, 110, 152]],
            ],
        )
    }
    for i in [2, 3]:
        kits["C0" + str(i)] = (
            f"C0{i}_F{i}_D{round(HOLES[i - 1] * 100)}_plus_second_AB",
            [("F" + str(i), 55, y) for y in [32, 70, 108, 146]]
            + [("A", 139.5, 130), ("B", 139.5, 50)],
        )
    return {k: pl.make(*v) for k, v in kits.items()}


def screen(beds):
    tmp = Path("slices").resolve()
    tmp.mkdir(exist_ok=True)
    args = pf.SETTINGS[:]
    for kind in [
        "external-perimeter",
        "perimeter",
        "infill",
        "solid-infill",
        "top-infill",
        "first-layer",
    ]:
        args += ["--" + kind + "-extrusion-width", "0.40"]
    args += [
        "--infill-overlap",
        "15%",
        "--gap-fill-enabled",
        "--no-support-material",
        "--threads",
        "2",
    ]
    out = {}
    save("slicer_options", args)
    for k, bed in beds.items():
        name = tmp / (k + ".gcode")
        cmd = [
            os.environ.get("C6_SLICER", "prusa-slicer"),
            *args,
            "-o",
            str(name),
            str(OUT / "Plates" / bed["filename"]),
        ]
        with (tmp / (k + ".log")).open("w") as log:
            sp.run(cmd, stdout=log, stderr=sp.STDOUT, check=True, timeout=140)
        res = pf.check(k, bed["items"], tmp)
        res.pop("min_apparent_radial_clearance_mm", None)
        out[k] = res
        save("first_layer", out)


if __name__ == "__main__":
    beds = builds()
    save("plates", beds)
    screen(beds)
