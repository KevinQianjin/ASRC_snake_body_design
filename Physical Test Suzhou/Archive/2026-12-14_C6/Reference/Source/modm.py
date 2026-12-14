"""Extend the split pin guide to the second pair of stations. Input CAD in mm."""

from common_c6 import *
from links import bounds, touch
from make_c6 import extrude, drill, Rz, cy, rev, cq
import shutil
import manifold3d as md

ROW = 13.6425
RC = 11.85
WINDOW = 2.22
UNITS = [-24, -12, 12, 24]
IKEY = {"A": "A", "B": "B"}
OKEY = {"A": "D", "B": "E"}
NEW = dict(
    D="D_Outer_lower",
    E="E_Outer_upper",
    K2="K2_Four_seats_118",
    K3="K3_Four_seats_124",
    V="V_Outer_nut_holder",
)


def pinpos(z):
    return ROW if abs(z) == 24 else RP


def frame(z, ix):
    ang = HINGES[ix // 2]
    sign = -1 if ix % 2 == 0 else 1
    if abs(z) == 12:
        return fast_pose(z, ang, sign)
    return T(z=z) @ Rot(ang + sign * 22.5) @ T(x=RC) @ rotation(x=180 if z < 0 else 0)


def lobe(z):
    R0 = pinpos(z)
    slope = math.copysign(0.81758 if abs(z) == 24 else 1.4706, z)
    x = np.linspace(-3.8, 3.8, 77)
    y = 0.749 + (0.851) * 0.5 * (1 + np.cos(np.pi * x / 3.8))
    pts = np.vstack((np.c_[x, y], np.c_[x[::-1], -y[::-1]]))
    q = np.array([[1, slope], [-slope, 1]]) / math.hypot(1, slope)
    return Polygon(pts @ q + [z, R0])


def four_seat_blade(index):
    g = sh.transform(old.section("M"), lambda xy: xy[:, ::-1])
    outline = sh.union_all([g] + [lobe(z) for z in UNITS]).simplify(0.00005)
    assert outline.is_valid and not outline.interiors
    d = drill(HOLES[index - 1])
    return extrude(outline, 3.0).cut(*[d.translate((z, pinpos(z), 0)) for z in UNITS])


def outer():
    # All eight folded blades cross the plane three times. Leave all radial paths open.
    body = Point(0, 0).buffer(19.9, quad_segs=60)
    arm = Polygon(
        [
            (17.3, -3.9),
            (19.8, -3.0),
            (30.6, -3.0),
            (30.6, 3.0),
            (19.8, 3.0),
            (17.3, 3.9),
        ]
    )

    def turn(g, a):
        return sa.rotate(g, a, origin=(0, 0))

    body = sh.union_all([body] + [turn(arm, a) for a in ANG])
    slot = sh.box(5.21, -1.79, 36, 1.79)
    slot = slot.buffer(-0.45, quad_segs=5).buffer(0.45, quad_segs=5)
    body = body.difference(sh.union_all([turn(slot, a) for a in old.AXES["M"]]))
    body = body.buffer(-0.35, quad_segs=5).buffer(0.35, quad_segs=5).simplify(0.006)
    assert body.is_valid and body.geom_type == "Polygon" and not body.interiors
    g = extrude(body, H)
    bore = rev(
        [
            (0, -0.2),
            (1.54, -0.2),
            (1.5, 0),
            (1.43, 0.1),
            (1.37, 0.26),
            (1.325, 0.53),
            (1.3, 0.87),
            (1.3, 2),
            (0, 2),
        ]
    )
    tools = [cy(0, 0, 1.9)]
    for a in ANG:
        for r in LANES:
            tools.append(Rz(bore.translate((r, 0, 0)), a))
    for a in HINGES:
        for sign in [-1, 1]:
            tools.append(Rz(cy(RC, 0, FAST_R), a + sign * 22.5))
            tools.append(Rz(cy(XSC, sign * YSC, WINDOW), a))
        tools.append(
            Rz(cq.Solid.makeCylinder(GROOVE, 2 * CAV, (ROW, -CAV, H), (0, 1, 0)), a)
        )
    return g.cut(*tools).clean()


def modelpath(k):
    if k in NEW:
        return OUT / "STL" / (NEW[k] + ".stl")
    if k in STEM:
        return next((R / "07_M5_C6/STL").glob("C6_" + k + "_*.stl"))
    return next((R / "02_STL").glob(k + "_*.stl"))


def store_shape(k, p):
    assert p.isValid() and len(p.Solids()) == 1
    file = OUT / "STEP" / (NEW[k] + ".step")
    cq.exporters.export(p, str(file))
    q = cq.importers.importStep(str(file)).val()
    assert q.isValid() and len(q.Solids()) == 1 and abs(p.Volume() - q.Volume()) < 0.01
    cq.exporters.export(p, str(modelpath(k)), tolerance=0.002, angularTolerance=0.078)
    v = tm.load_mesh(modelpath(k))
    if not v.is_volume or v.body_count != 1:
        v.update_faces(v.unique_faces() & v.nondegenerate_faces(height=0))
        v.remove_unreferenced_vertices()
        v.export(modelpath(k))
        v = tm.load_mesh(modelpath(k))
    print(k, len(v.faces), v.is_volume, v.body_count, v.volume, flush=True)
    assert v.is_volume and v.body_count == 1
    return dict(
        STEP_readback_mm3=q.Volume(),
        STL_volume_mm3=v.volume,
        extents_mm=v.extents,
        triangles=len(v.faces),
    )


@lru_cache(None)
def model(k):
    if k == "screw":
        return fast()[0]
    if k == "nut":
        return fast()[1]
    if k == "pin":
        return tang_pin()
    if k == "rod":
        return cylinder(0.9, -48, 48)
    if k == "line":
        return cylinder(1, -48, 48)
    return mesh2m(tm.load_mesh(modelpath(k)))


def positions(module, variant=2):
    out = {}
    for i, (key, P, u) in enumerate(plan(module)):
        k = (
            old.IDS[key]
            if i < 2 or i >= 10
            else "K" + str(variant)
            if i % 2 == 0
            else "B10"
        )
        name = k if i < 2 else "rib" + str(i - 2) if i < 10 else "ring" + str(i - 10)
        out[name] = (k, P)
    out["rod"] = ("rod", np.eye(4))
    for a in ANG:
        for r in LANES if module == "M5" else (28,):
            out[f"line{r}_{a}"] = ("line", Rot(a) @ T(x=r))
    for z in UNITS:
        pre = str(z) + "/"
        for label, k in (OKEY if abs(z) == 24 else IKEY).items():
            out[pre + label] = (k, guidepose(label, z))
        for i, a in enumerate(HINGES):
            out[pre + "p" + str(i)] = ("pin", Rot(a) @ T(x=pinpos(z) - RP, z=z))
        for j in range(8):
            out[pre + "s" + str(j)] = ("screw", frame(z, j))
            out[pre + "n" + str(j)] = ("nut", frame(z, j))
    return out


def objs(module, variant=2):
    return {
        name: loc(model(k), P) for name, (k, P) in positions(module, variant).items()
    }


def testpairs(mov, fixed=None):
    pairs = (
        itertools.combinations(mov, 2)
        if fixed is None
        else itertools.product(mov, fixed)
    )
    if fixed is None:
        fixed = mov
    return [
        (a, b, round(v, 7))
        for a, b in pairs
        if (
            v := abs((mov[a] ^ fixed[b]).volume())
            if bounds(mov[a], fixed[b]) < -1e-6
            else 0
        )
        > 1e-4
    ]


if __name__ == "__main__":
    extra_dirs()
    a = outer()
    res = {}
    for key, solid in [
        ("D", a),
        ("E", a.mirror("XZ")),
        ("K2", four_seat_blade(2)),
        ("K3", four_seat_blade(3)),
    ]:
        res[key] = store_shape(key, solid)
    save("parts", res)
    obj = objs("M5")
    print("test", len(obj), testpairs(obj)[:40], flush=True)
