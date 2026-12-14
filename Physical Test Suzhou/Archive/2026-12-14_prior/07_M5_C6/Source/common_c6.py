"""ASRC C6 dry-fit rig. Coordinates and dimensions are in mm, angles in degrees."""

import os, sys, math, json, hashlib, itertools
from pathlib import Path
import numpy as np
import trimesh as tm
import shapely as sh
import shapely.affinity as sa
from shapely.geometry import Polygon, Point
from functools import lru_cache

ROOT = Path(os.environ["G"]).resolve()
OUT = Path(os.environ["F"]).resolve()
REJECT = Path("excluded-F1").resolve()
B = ROOT / "cad/lanes_u4m2/split_B"
sys.path.insert(0, str(B))
import geometry as old
from geometry import M, FLAT, rotation, offset, plan, rot, pivot

R = ROOT / "Physical Test Suzhou"
RP = pivot.j.R_PIVOT
Z0 = 12.0
HINGES = tuple(old.AXES["M"][::2])
LANES = (24.0, 28.0)
ANG = (0, 90, 180, 270)
H = 1.60
BOSS = 3.20
STOCK = 6.0
PIN_R = 0.50
GROOVE = 0.62
ROOT_R = 10.65
CAV = 3.15
CHANNEL = 1.79
XSC = 15.65
YSC = 5.72
FAST_R = 1.15
HOLES = [1.12, 1.18, 1.24]
PINS = [(x, y, s * 1.0) for s in (-1, 1) for x, y in [(XSC, YSC * s)]]
KEYS = "A B Q1 Q2 Q3 W F1 F2 F3 S".split()
FILES = [
    "C6_A_lower",
    "C6_B_upper",
    "C6_Q1_ID112",
    "C6_Q2_ID118",
    "C6_Q3_ID124",
    "C6_W_nut_holder",
    "C6_F1_ID112",
    "C6_F2_ID118",
    "C6_F3_ID124",
    "C6_S_assembly_spacer",
]
STEM = dict(zip(KEYS, FILES))


def path(k):
    return (REJECT if k == "F1" else OUT) / "STL" / (STEM[k] + ".stl")


def save(name, data):
    p = OUT / "Checks" / (name + ".json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(data, indent=2, default=lambda z: z.tolist(), allow_nan=False) + "\n"
    )


def Rot(a):
    return rotation(z=a)


def T(x=0.0, y=0.0, z=0.0):
    return offset(x, y, z)


def loc(ob, P):
    return ob.transform(P[:3])


def mesh2m(mesh):
    import manifold3d as md

    assert mesh.is_volume and mesh.body_count == 1
    a = M(
        md.Mesh64(
            np.ascontiguousarray(mesh.vertices),
            np.ascontiguousarray(mesh.faces, dtype=np.uint64),
        )
    )
    assert a.volume() > 0 and a.status() == md.Error.NoError
    return a


@lru_cache(None)
def raw(k):
    if k in STEM:
        return tm.load_mesh(path(k))
    return tm.load_mesh(next((R / "02_STL").glob(k + "_*.stl")))


@lru_cache(None)
def m(k):
    return mesh2m(raw(k))


def cylinder(r, zlo, zhi, n=80):
    return M.cylinder(zhi - zlo, r, r, n).translate([0, 0, zlo])


def tang_pin():
    return (
        cylinder(PIN_R, -STOCK / 2, STOCK / 2).rotate((-90, 0, 0)).translate((RP, 0, 0))
    )


def guidepose(k, z):
    return T(z=z - H) if k == "A" else T(z=z + H) @ rotation(x=180)


def fast_pose(z, angle, side):
    return T(z=z) @ Rot(angle) @ T(XSC, side * YSC) @ rotation(x=180 if z < 0 else 0)


def pin_pose(z, angle):
    return T(z=z) @ Rot(angle)


def fast():
    # Plain conservative external envelopes. Threads are not represented.
    screw = cylinder(1.9, H, H + 2.0) + cylinder(1.0, H - 6.0, H + 0.01)
    nut = cylinder(4.0 / np.sqrt(3), -H - 1.60, -H, 6) - cylinder(1.001, -H - 2, -H + 1)
    return screw, nut


def leaf_tf(a):
    return Rot(a) @ np.linalg.inv(FLAT)


def rmat(n):
    return np.stack(
        (
            np.array([math.copysign(1, n), 1.4706]),
            np.array([-1.4706, math.copysign(1, n)]),
        ),
        axis=1,
    ) / math.hypot(1, 1.4706)


def pad(n):
    # In the flat leaf print plane (Z_module, radius), along the inclined arm.
    # Cosine blend continues 3.8 mm each way. The last few points overlap stock.
    x = np.linspace(-3.80, 3.80, 77)
    y = 0.749 + (BOSS / 2 - 0.749) * 0.5 * (1 + np.cos(np.pi * x / 3.8))
    pts = np.vstack((np.c_[x, y], np.c_[x[::-1], -y[::-1]]))
    return Polygon(pts @ rmat(n).T + [n, RP])


def extra_dirs():
    for f in ["STL", "STEP", "Plates", "Checks", "Source", "Views"]:
        (OUT / f).mkdir(exist_ok=True, parents=True)
