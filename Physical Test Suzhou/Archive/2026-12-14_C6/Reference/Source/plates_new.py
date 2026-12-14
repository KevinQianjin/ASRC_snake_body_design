"""Single Suzhou build queue. Repeat counts are plate copies, not part copies."""

from modm import *
from beds_c6 import screen
import plates as pl
import four_leaf as u


def gen():
    pl.OUT = OUT
    for k in [
        "B04",
        "B05",
        "B06",
        "B07",
        "B08",
        "B09",
        "B10",
        "B12",
        "A",
        "B",
        "Q1",
        "Q2",
        "Q3",
        "W",
        "S",
        "D",
        "E",
        "K2",
        "K3",
        "V",
    ]:
        pl.STL[k] = modelpath(k)
    for k in ["B19", "B20", "B21", "B22"]:
        pl.STL[k] = next((R / "03_Trials" / "STL").glob(k + "_*.stl"))
    pl.STL["B23"] = OUT / "STL" / "B23_U4_B_anchor_A.stl"
    pl.name = lambda k: pl.STL[k].name

    def tray(code, xx):
        return pl.make(code, xx, min_gap_mm=3.95)

    def ubody(k):
        x = pl.u_set("B19", k)
        x[:2] = [("B19", 40, 40), (k, 40, 140)]
        x += [("B20", 15.4 + 17.6 * i, y, 90) for y in [83, 97] for i in range(4)]
        return x

    def mbody(k):
        return [(k if j < 4 else "B10", *r[1:]) for j, r in enumerate(pl.m_ribs(True))]

    opts = {}
    opts["C01"] = tray(
        "C01_Inner_trial",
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
    opts["C04"] = tray(
        "C04_Outer_trial",
        [
            ("D", 49, 132),
            ("E", 131, 132),
            ("V", 90, 78),
            *[("S", x, y) for y in [49, 26] for x in [26, 68, 110, 152]],
        ],
    )
    opts["T01"] = tray(
        "T01_U_leaf_trial",
        [("B21", 67, 90), ("B22", 94, 90, 180), ("B20", 115, 90), ("B20", 130, 90)],
    )
    opts["T08"] = tray("T08_U1_U2_U3", ubody("B19"))
    opts["T09"] = tray("T09_U4_anchor_A", ubody("B23"))
    opts["P06"] = tray("P06_M5_disks_rings", pl.m_end("B06", "B07"))
    opts["P08"] = tray("P08_M6_disks_rings", pl.m_end("B08", "B09"))
    opts["C05"] = tray(
        "C05_Inner_outer_pair",
        [("A", 50, 130), ("B", 130, 130), ("D", 50, 50), ("E", 130, 50)],
    )
    opts["K02"] = tray("K02_M_blades_118", mbody("K2"))
    opts["K03"] = tray("K03_M_blades_124", mbody("K3"))
    for k in sorted({v["part"] for d in opts.values() for v in d["items"]}):
        dest = OUT / "STL" / pl.name(k)
        if dest != pl.STL[k]:
            shutil.copy2(pl.STL[k], dest)
        t = tm.load_mesh(dest)
        assert t.is_watertight and t.is_volume and t.body_count == 1
    save("plates", opts)
    return opts


if __name__ == "__main__":
    beds = gen()
    screen(beds)
