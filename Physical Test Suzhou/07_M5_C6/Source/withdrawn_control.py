"""Optional reproduction of the tight 1.12 mm F1 diagnostic, never a release plate."""

from beds_c6 import *

if __name__ == "__main__":
    import os, runpy

    base = OUT
    os.environ["F"] = str(REJECT)
    pl.OUT = REJECT
    pl.STL.update({k: path(k) for k in KEYS})
    pl.name = lambda k: path(k).name
    d = pl.make(
        "F01_tight_control",
        [("F1", 55, y) for y in [32, 70, 108, 146]]
        + [("A", 139.5, 130), ("B", 139.5, 50)],
    )
    params = json.loads((OUT / "Checks/slicer_options.json").read_text())
    local = Path("slices").resolve()
    local.mkdir(exist_ok=True)
    with (local / "F01.log").open("w") as ff:
        sp.run(
            [
                os.environ.get("C6_SLICER", "prusa-slicer"),
                *params,
                "-o",
                str(local / "F01.gcode"),
                str(REJECT / "Plates" / d["filename"]),
            ],
            check=True,
            stdout=ff,
            stderr=sp.STDOUT,
        )
    ns = runpy.run_path("gcode_check.py")
    p = ns["analyze"]("F01", d)
    print("Control only, do not print", p)
