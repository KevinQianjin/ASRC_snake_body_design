"""Optional plate of four unmodified B10s, only for users without P07-05 to P07-08."""

from beds_c6 import *
import shutil


def run():
    pl.OUT = OUT
    orig = next((R / "02_STL").glob("B10_*.stl"))
    pl.STL["B10"] = orig
    d = pl.make(
        "C10_Only_if_missing_B10_4", [("B10", 90, y) for y in [32, 70, 108, 146]]
    )
    args = json.loads((OUT / "Checks/slicer_options.json").read_text())
    tmp = Path("slices").resolve()
    name = tmp / "C10.gcode"
    cmd = [
        os.environ.get("C6_SLICER", "prusa-slicer"),
        *args,
        "-o",
        str(name),
        str(OUT / "Plates" / d["filename"]),
    ]
    with (tmp / "C10.log").open("w") as log:
        sp.run(cmd, stdout=log, stderr=sp.STDOUT, check=True, timeout=150)
    d["slice"] = pf.check("C10", d["items"], tmp)
    d["original_sha256"] = old.hfile(orig)
    save("optional_plate", d)


if __name__ == "__main__":
    run()
