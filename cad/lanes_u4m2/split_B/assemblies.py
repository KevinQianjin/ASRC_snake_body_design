"""Cross-reference every moving and fixed member to its actual plate position."""

import json
from collections import defaultdict, deque

import numpy as np
import trimesh as tm

from geometry import AXES, OPEN, OUT, STATIONS, family, offset, plan, rotation
from plates import IDS, mesh, name

UNITS = {
    "U2": ("U", ["P02"]),
    "U3": ("U", ["P03"]),
    "U1": ("U", ["P04"]),
    "U4": ("U4", ["P05"]),
    "M5": ("M5", ["P06", "P07"]),
    "M6": ("M6", ["P08", "P09"]),
    "U1_Leaf02": ("J", ["T03"]),
}


def rgb(k):
    if k in ["B11"]:
        return (132, 85, 184)
    if k in ["B04", "B10"]:
        return (12, 157, 134)
    if k in ["B05", "B12"]:
        return (242, 154, 35)
    if k in ["B02", "B03", "B07", "B09", "B14", "D", "N06"]:
        return (50, 107, 177)
    if k in ["B17", "B18"]:
        return (193, 92, 47)
    if k in ["N08", "N10", "W0"]:
        return (45, 157, 164)
    if k in ["N11"]:
        return (195, 116, 46)
    return (92, 137, 157)


def register(unit, info):
    v, beds = UNITS[unit]
    f = family(v)
    slots = defaultdict(deque)
    for b in beds:
        for row in info[b]["items"]:
            slots[row["part"]].append(row["id"])
    assignment = []
    for i, (kind, T, dr) in enumerate(plan(v)):
        k = IDS[kind]
        angle = None
        opening = None
        if i < 2:
            feature = ["proximal", "distal"][i]
        elif "rib" in kind:
            angle = AXES[f][i - 2]
            feature = f"blade at {angle:g} deg"
        else:
            j = i - 2 - len(AXES[f])
            feature = f"R{j + 1} z={STATIONS[f][j]:.5f} mm"
            opening = "proximal" if OPEN[j] < 0 else "distal"
        assignment.append(
            {
                "part": k,
                "stl": name(k),
                "position": slots[k].popleft(),
                "feature": feature,
                "blade_deg": angle,
                "slot_open_towards": opening,
                "assembly_from_stl": T.tolist(),
                "explode": dr,
            }
        )
    assert not any(slots.values())
    return assignment


def pose(row, exploded):
    d = np.array(row["explode"])
    return offset(
        *(d * (24 if abs(d[2]) else 19) if exploded else [0, 0, 0])
    ) @ np.array(row["assembly_from_stl"])


def glb(unit, regs, exp):
    root = OUT / "Models"
    root.mkdir(exist_ok=True)
    scene = tm.Scene()
    # glTF uses metres, +Y up.
    axes = rotation(x=-90)
    for i, r in enumerate(regs):
        k = r["part"]
        label = r["position"] + "_" + k
        obj = mesh(k).copy()
        obj.apply_transform(axes @ pose(r, exp))
        obj.apply_scale(0.001)
        obj.visual.face_colors = (*rgb(k), 255)
        scene.add_geometry(obj, geom_name=label, node_name=label)
    path = root / (unit + ("_exploded" if exp else "_assembled") + ".glb")
    scene.export(path)
    check = tm.load_scene(path)
    assert len(check.geometry) == len(regs)
    assert abs(check.extents[1] - (0.144 if exp else 0.096)) < 1e-6
    assert set(check.graph.nodes_geometry) == {
        r["position"] + "_" + r["part"] for r in regs
    }


if __name__ == "__main__":
    info = json.loads((OUT / "beds.json").read_text())
    reg = {u: register(u, info) for u in UNITS}
    for u in ["U2", "U4", "M5", "M6", "U1_Leaf02"]:
        for exp in [False, True]:
            glb(u, reg[u], exp)
    (OUT / "assembly.json").write_text(json.dumps(reg, indent=1) + "\n")
