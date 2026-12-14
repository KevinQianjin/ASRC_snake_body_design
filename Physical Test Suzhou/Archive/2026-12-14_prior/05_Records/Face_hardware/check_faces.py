"""Screen nominal flat bearing envelopes on the actual Revision B printed disks.

Run with Python 3.12, NumPy 2.5.4, Shapely 2.2.0 and trimesh 5.2.1.
The section is parallel to the print bed. Positive thickness is inward.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh as tm

OUT = Path(__file__).resolve().parent
SUZHOU = OUT.parents[1]
IDS = ["B01", "B02", "B03", "B06", "B07", "B08", "B09", "B19"]
SEAT_Z = 3.00
CHECK_Z = 3.20
HEAD_R = 1.90
NUT_R = 2.00  # Inscribed circle of an ideal sharp M2 nut with 4.0 mm flats.


def material_at(mesh, z):
    section = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    assert section is not None and section.is_closed
    material = sh.Polygon()
    for loop in section.discrete:
        profile = sh.Polygon(loop[:, :2])
        assert profile.is_valid
        material = material.symmetric_difference(profile)
    return material


def screen(key):
    path, = (SUZHOU / ("03_Trials/STL" if key == "B19" else "02_STL")).glob(key + "_*.stl")
    mesh = tm.load_mesh(path)
    assert mesh.is_watertight
    web = material_at(mesh, 1.50)
    pads = material_at(mesh, CHECK_Z)
    results = []
    for y in (-12.5, 12.5):
        axis = sh.Point(0.0, y)
        radial = axis.distance(pads)
        hole = axis.distance(web)
        assert 1.07 < hole < 1.12
        results.append({
            "y_mm": y,
            "sampled_hole_radius_mm": round(hole, 6),
            "axis_to_raised_material_mm": round(radial, 6),
            "head_radial_clearance_mm": round(radial - HEAD_R, 6),
            "nut_incircle_radial_clearance_mm": round(radial - NUT_R, 6),
            "head_section_overlap_mm2": round(axis.buffer(HEAD_R, quad_segs=256).intersection(pads).area, 6),
            "nut_incircle_section_overlap_mm2": round(axis.buffer(NUT_R, quad_segs=256).intersection(pads).area, 6)
        })
    return {"file": path.relative_to(SUZHOU).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "sites": results}


if __name__ == "__main__":
    report = {
        "basis": "Split B disks at d7ba8cf. Two centred stack screws per face, x = 0.",
        "units": "mm unless marked otherwise",
        "nominal_bearing_plane_z_mm": SEAT_Z,
        "section_z_mm": CHECK_Z,
        "nominal_head_diameter_mm": HEAD_R * 2,
        "nominal_nut_across_flats_mm": NUT_R * 2,
        "scope": "Ideal flat envelopes only. Negative clearance means overlap at this plane. No tool, thread, chamfer, offset, preload or physical fit verification.",
        "versions": {"numpy": np.__version__, "trimesh": tm.__version__, "shapely": sh.__version__},
        "disks": {k: screen(k) for k in IDS}
    }
    print(json.dumps(report, indent=2))
