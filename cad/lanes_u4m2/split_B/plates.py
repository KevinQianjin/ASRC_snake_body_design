"""Numbered geometry-only build plates for an A1 mini. No G-code or profiles."""

import json
import zipfile
from collections import Counter
from functools import lru_cache
from itertools import combinations
from pathlib import Path

import lib3mf
import numpy as np
import trimesh as tm

from geometry import BASE, IDS, NAMES, OUT, hfile, plan, rotation, stl_path

STL = {k: stl_path(name) for k, name in NAMES.items()}
STL.update(
    {
        "N01": BASE / "guides_v2/base_interface.stl",
        "N06": BASE / "guides_v2/head_adapter.stl",
        "P": BASE
        / "u_leaf_mechanical_joint/recessed_backstop/results/U1_proximal_recessed_coupon.stl",
        "D": BASE
        / "u_leaf_mechanical_joint/recessed_backstop/results/U1_distal_coupon.stl",
        "P3": BASE / "m5_seat_bench_20261119/parts/web_coupon.stl",
        "T6": BASE / "end_bellmouth_v1/M6_lane_anchorC.stl",
        "J": BASE
        / "u_leaf_mechanical_joint/recessed_backstop/results/U1_one_leaf_trial_body.stl",
        "W0": OUT / "W0_Dimensional_Witness.stl",
    }
)
for i, stem in enumerate(
    ["fork_-12", "gate_-12", "fork_+12", "gate_+12", "rope_arm"], 7
):
    STL[f"N{i:02d}"] = BASE / ("retained_seat_20261118/parts/" + stem + ".stl")
for n, (spec, z) in enumerate(
    [("M5", -24), ("M5", 24), ("M6", -24), ("M6", -12), ("M6", 12), ("M6", 24)]
):
    for j, suffix in enumerate(["guide", "caps"]):
        route = "m6_bond_gap_20261119" if abs(z) == 12 else "guides_v3"
        STL[f"N{12 + 2 * n + j}"] = BASE / route / f"{spec}_z{z:+d}_{suffix}.stl"


def name(k):
    return ("" if k in NAMES else k + "_") + STL[k].name.replace("+", "plus").replace(
        "-", "minus"
    )


def u_set(p, d):
    return (
        [(p, 40, 56), (d, 40, 132)]
        + [("B04", 125.5, 48 + i * 35) for i in range(4)]
        + [("B05", 89 + 24 * i, 18) for i in range(4)]
    )


def m_end(p, d):
    return [(p, 50, 101), (d, 130, 101)] + [("B12", 45 + i * 30, 43) for i in range(4)]


def m_ribs(pin):
    a = "B11" if pin else "B10"
    # Pin-seat ribs horizontal, plain ribs vertical on the M5 bed.
    return [
        (a, 56, 157),
        (a, 56, 123),
        (a, 124, 57),
        (a, 124, 23),
        ("B10", 23, 56, 90),
        ("B10", 57, 56, 90),
        ("B10", 123, 124, 90),
        ("B10", 157, 124, 90),
    ]


BEDS = {
    "P01_Fit_U_M_8": [
        ("B15", 34, 119),
        ("B04", 98, 119),
        ("B05", 159, 119),
        ("B16", 34, 61),
        ("B11", 98, 61),
        ("B12", 159, 61),
        ("B17", 75, 90),
        ("B18", 115, 90),
    ],
    "P02_U2_10": u_set("B01", "B02"),
    "P03_U3_10": u_set("B01", "B02"),
    "P04_U1_10": u_set("B01", "B02"),
    "P05_U4_10": u_set("B01", "B03"),
    "P06_M5_End_Ring_6": m_end("B06", "B07"),
    "P07_M5_Ribs_8": m_ribs(True),
    "P08_M6_End_Ring_6": m_end("B08", "B09"),
    "P09_M6_Ribs_8": m_ribs(False),
    "P10_Base_Head_2": [("N01", 50, 90), ("N06", 130, 90)],
    "P11_M5_Micro_24": [
        (k, 33 + 38 * x, 140 - 20 * i)
        for i, k in enumerate(["N07", "N08", "N09", "N10", "N11", "N11"])
        for x in range(4)
    ],
    "T01_Leaf_P_D_2": [("P", 72, 90), ("D", 108, 90)],
    "T02_Leaf_Spares_5": [
        ("P", 58, 110),
        ("P", 90, 110),
        ("P", 122, 110),
        ("D", 74, 70),
        ("D", 106, 70),
    ],
    "T03_U1_Leaf02_B_10": u_set("B13", "B14"),
    "T04_Web_P3_1": [("P3", 90, 90)],
    "T05_M6_Ref_W0_4": [
        ("T6", 50, 50),
        ("T6", 130, 50),
        ("T6", 50, 130),
        ("W0", 130, 130),
    ],
    "T06_W0_Only_1": [("W0", 90, 90)],
    "T07_U1_Ref_1": [("J", 90, 90)],
}
HOLD = {f"H{n + 1:02d}": [f"N{12 + 2 * n + j}" for j in range(2)] for n in range(6)}


@lru_cache(None)
def mesh(k):
    return tm.load_mesh(STL[k])


def render_model(label, specs):
    resources = []
    placed = []
    items = []
    for i, spec in enumerate(specs, 1):
        k, x, y, *turn = spec
        serial = f"{label[:3]}-{i:02d}"
        short = serial + "_" + Path(name(k)).stem
        ob = mesh(k)
        # 3MF row-vector convention. Keep vertices in their local frame.
        mat = rotation(
            x=180 if k in ("N09", "N10", "N11") else 0, z=turn[0] if turn else 0
        )
        mat[:3, :3] = mat[:3, :3].round(9)
        v = ob.vertices @ mat[:3, :3].T
        lo, hi = v.min(0), v.max(0)
        mat[:3, 3] = [x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, -lo[2]]
        bounds = np.array([lo, hi]) + mat[:3, 3]
        assert (
            bounds[0, :2].min() > 8 and bounds[1, :2].max() < 172 and bounds[1, 2] < 180
        )
        text = f'<object id="{i}" type="model" name="{short}" partnumber="{serial}"><mesh><vertices>\n'
        text += "".join(
            f'<vertex x="{x:.9g}" y="{y:.9g}" z="{z:.9g}"/>\n'
            for x, y, z in ob.vertices
        )
        text += "</vertices><triangles>\n" + "".join(
            f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in ob.faces
        )
        resources.append(text + "</triangles></mesh></object>\n")
        transform = " ".join(f"{x:.11g}" for x in mat[:3, :].T.ravel())
        items.append(
            f'<item objectid="{i}" partnumber="{serial}" transform="{transform}"/>'
        )
        placed.append(
            {
                "id": serial,
                "part": k,
                "file": name(k),
                "center_mm": [x, y],
                "bounds_mm": bounds.round(6).tolist(),
                "transform": mat.tolist(),
            }
        )
    data = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Title">ASRC B '
        + label
        + "</metadata><resources>"
        + "".join(resources)
        + "</resources><build>"
        + "".join(items)
        + "</build></model>"
    )
    return data, placed


def make(label, specs, min_gap_mm=6.0):
    root = OUT / "Plates"
    root.mkdir(exist_ok=True, parents=True)
    data, placed = render_model(label, specs)
    path = root / (label + ".3mf")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
        )
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        )
        z.writestr("3D/3dmodel.model", data)
    wrapper = lib3mf.get_wrapper()
    model = wrapper.CreateModel()
    reader = model.QueryReader("3mf")
    reader.SetStrictModeActive(True)
    reader.ReadFromFile(str(path))
    assert (
        model.GetUnit() == lib3mf.ModelUnit.MilliMeter and reader.GetWarningCount() == 0
    )
    it = model.GetBuildItems()
    n = 0
    while it.MoveNext():
        bi = it.GetCurrent()
        bx = bi.GetOutbox()
        row = placed[n]
        assert np.allclose(
            [list(bx.MinCoordinate), list(bx.MaxCoordinate)],
            row["bounds_mm"],
            atol=0.00005,
        )
        obj = model.GetMeshObjectByID(bi.GetObjectResourceID())
        assert obj.GetTriangleCount() == len(mesh(row["part"]).faces)
        assert obj.IsManifoldAndOriented() and obj.GetName().startswith(row["id"] + "_")
        n += 1
    assert n == len(placed)
    gap = 180.0
    for a, b in combinations(placed, 2):
        x, y = np.array(a["bounds_mm"]), np.array(b["bounds_mm"])
        gap = min(
            gap, float(np.maximum(x[0, :2] - y[1, :2], y[0, :2] - x[1, :2]).max())
        )
    assert gap >= min_gap_mm, (label, gap)
    print(label, n, "min box gap", round(gap, 3), flush=True)
    return {
        "filename": path.name,
        "sha256": hfile(path),
        "items": placed,
        "box_gap_mm": round(gap, 4) if n > 1 else None,
    }


def main():
    if not STL["W0"].is_file():
        import cadquery as cq

        coupon = cq.Workplane("XY").box(28, 16, 4, centered=(True, True, False))
        for x, y, d in [
            (-5.15, -3.5, 3.2),
            (5.15, -3.5, 3.2),
            (-8, 3.5, 2.5),
            (-5, 3.5, 2.5),
            (0, 3.5, 2.6),
            (5, 3.5, 1.8),
            (10, 3.5, 0.64),
        ]:
            coupon = coupon.cut(
                cq.Workplane("XY")
                .workplane(offset=-1)
                .moveTo(x, y)
                .circle(d / 2)
                .extrude(6)
            )
        cq.exporters.export(
            coupon, str(STL["W0"]), tolerance=0.003, angularTolerance=0.05
        )
    for v, nums in [
        ("U", [2]),
        ("U", [3]),
        ("U", [4]),
        ("U4", [5]),
        ("M5", [6, 7]),
        ("M6", [8, 9]),
        ("J", [14]),
    ]:
        need = Counter(IDS[k] for k, _, _ in plan(v))
        have = Counter(item[0] for i in nums for item in list(BEDS.values())[i - 1])
        assert need == have, (v, need, have)
    info = {key[:3]: make(key, rows) for key, rows in BEDS.items()}
    assert sum(len(info[f"P{i:02d}"]["items"]) for i in range(2, 10)) == 68
    assert sum(len(info[f"P{i:02d}"]["items"]) for i in range(2, 12)) == 94
    (OUT / "beds.json").write_text(json.dumps(info, indent=1) + "\n")


if __name__ == "__main__":
    main()
