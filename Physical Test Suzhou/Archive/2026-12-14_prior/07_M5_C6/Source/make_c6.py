"""Build native CAD and print meshes. Two clamshells per station, flat outer face down."""

from common_c6 import *
import cadquery as cq


def Rz(p, a):
    return p.rotate((0, 0, 0), (0, 0, 1), a)


def extrude(g, h):
    assert g.geom_type == "Polygon" and g.is_valid

    def wire(ring):
        return cq.Wire.makePolygon(
            [(x, y, 0) for x, y in list(ring.coords)[:-1]], close=True
        )

    return cq.Solid.extrudeLinear(
        wire(g.exterior), [wire(k) for k in g.interiors], (0, 0, h)
    )


def cy(x, y, r):
    return cq.Solid.makeCylinder(r, 8, (x, y, -2))


def rev(pf):
    return cq.Workplane("XZ").polyline(pf).close().revolve(360, (0, 0), (0, 1)).val()


def drill(d):
    # Smooth waist with slope 0.16 after an R1.0-mm arc. No spherical end counterbores.
    u = np.linspace(0.0, np.arctan(0.16), 5)
    half = [(float(d / 2 + 1 - np.cos(a)), float(np.sin(a))) for a in u]
    half += [(half[-1][0] + 0.16 * (1.8 - half[-1][1]), 1.8)]
    return rev(
        [(0, -0.3)]
        + [(r, 1.5 - y) for r, y in half[::-1]]
        + [(r, 1.5 + y) for r, y in half[1:]]
        + [(0, 3.3)]
    )


def leaf(i, sample):
    if sample:
        # Rotate the same lobe back to a straight coupon and add a notched count tab.
        g = sa.rotate(
            sa.translate(pad(12), -12, -RP),
            -np.degrees(np.arctan(1.4706)),
            origin=(0, 0),
        )
        g = g.union(sh.box(-7, -0.75, 7, 0.75)).union(
            Polygon(
                [
                    (4, -0.75),
                    (5.6, -3.2),
                    (10.3, -3.2),
                    (10.3, 3.2),
                    (5.6, 3.2),
                    (4, 0.75),
                ]
            )
        )
        for j in range(i):
            u = (j - (i - 1) / 2) * 1.8
            g = g.difference(Polygon([(10.55, u - 0.80), (9.42, u), (10.55, u + 0.80)]))
        g = sa.rotate(g, np.degrees(np.arctan(1.4706)), origin=(0, 0))
        p = [(0, 0)]
    else:
        g = sh.transform(old.section("M"), lambda xy: xy[:, ::-1])
        g = sh.union_all([g, pad(12), pad(-12)])
        p = [(-12, RP), (12, RP)]
    g = g.simplify(0.00005)
    assert g.is_valid and not g.interiors
    solid = extrude(g, 3.0)
    v = drill(HOLES[i - 1])
    return solid.cut(*[v.translate((x, y, 0)) for x, y in p])


def outline():
    # All fingers and the hub are integral. The two cheeks are open radially.
    pieces = [Point(0, 0).buffer(ROOT_R, quad_segs=48)]
    half = Polygon(
        [
            (7.9, 3.13),
            (11.1, 2.98),
            (18.5, CHANNEL),
            (19.958, CHANNEL),
            (21.25, 2.01),
            (21.25, 4.10),
            (19.9, 4.35),
            (18.68, 5.25),
            (17.45, 7.45),
            (13.1, 7.25),
            (9.0, 5.75),
            (7.9, 5.1),
        ]
    )
    half = half.union(Point(XSC, YSC).buffer(3.10, quad_segs=24))
    both = half.union(sa.scale(half, 1, -1, origin=(0, 0)))
    arm = Polygon(
        [
            (8.9, -1.90),
            (12.2, -1.45),
            (20.60, -1.45),
            (22.35, -3),
            (30.6, -3),
            (30.6, 3),
            (22.35, 3),
            (20.6, 1.45),
            (12.2, 1.45),
            (8.9, 1.90),
        ]
    )
    for a in HINGES:
        pieces.append(sa.rotate(both, a, origin=(0, 0)))
    for a in ANG:
        pieces.append(sa.rotate(arm, a, origin=(0, 0)))
    g = sh.union_all(pieces)
    g = g.buffer(0.65, quad_segs=6).buffer(-0.65, quad_segs=6)
    g = g.buffer(-0.55, quad_segs=6).buffer(0.55, quad_segs=6).simplify(0.011)
    # Close small angular windows between the fork and its rope arm.
    g = Polygon(g.exterior)
    assert g.is_valid
    return g


def A():
    body = extrude(outline(), H)
    # B/C holes retain the 2.60 mm throat and 3.00 mm entry at the exterior.
    # Slightly eased polyconic entry. Large opening goes to bed, open seats face up.
    bore = rev(
        [
            (0, -0.2),
            (1.54, -0.2),
            (1.50, 0.0),
            (1.43, 0.10),
            (1.37, 0.26),
            (1.325, 0.53),
            (1.30, 0.87),
            (1.30, 2),
            (0, 2),
        ]
    )
    tools = [cy(0, 0, 7.95)]
    for a in ANG:
        for r in LANES:
            tools.append(Rz(bore.translate((r, 0, 0)), a))
    for a in HINGES:
        for x, y, _ in PINS:
            tools.append(Rz(cy(x, y, FAST_R), a))
        groove = cq.Solid.makeCylinder(GROOVE, CAV * 2, (RP, -CAV, H), (0, 1, 0))
        tools.append(Rz(groove, a))
    return body.cut(*tools).clean()


def holder():
    # Side-entry wrench for positioning an AF4 nut; not a torque tool.
    outline = Polygon(
        [
            (-3.75, 2.65),
            (-3.75, 3.37),
            (5.0, 3.37),
            (12.0, 2.98),
            (28.0, 2.98),
            (34.0, 5.8),
            (51.0, 5.8),
            (51.0, -5.8),
            (34.0, -5.8),
            (28.0, -2.98),
            (12.0, -2.98),
            (5.0, -3.37),
            (-3.75, -3.37),
            (-3.75, -2.65),
            (-2.9, -2.12),
            (1.25, -2.12),
            (2.48, 0),
            (1.25, 2.12),
            (-2.9, 2.12),
        ]
    )
    g = outline.buffer(-0.28, quad_segs=5).buffer(0.28, quad_segs=5)
    return extrude(g, 1.3).cut(cy(46, 0, 2.6))


def spacer():
    # Temporary finger to hold the two open slots apart during radial installation.
    g = sh.box(22.8, -2.25, 40, 2.25).union(sh.box(32, -4.35, 51, 4.35))
    g = g.buffer(-0.85, quad_segs=5).buffer(0.85, quad_segs=5)
    return extrude(g, H).cut(cy(46.5, 0, 2.25))


def export(k, obj):
    assert obj.isValid() and len(obj.Solids()) == 1, (
        k,
        obj.isValid(),
        len(obj.Solids()),
    )
    s = (REJECT if k == "F1" else OUT) / "STEP" / (STEM[k] + ".step")
    s.parent.mkdir(exist_ok=True, parents=True)
    path(k).parent.mkdir(exist_ok=True, parents=True)
    cq.exporters.export(obj, str(s))
    cq.exporters.export(obj, str(path(k)), tolerance=0.002, angularTolerance=0.078)
    b = tm.load_mesh(path(k))
    if not b.is_volume or b.body_count != 1:
        print("heal?", k, b, b.is_watertight, flush=True)
        b.update_faces(b.unique_faces() & b.nondegenerate_faces(height=0))
        b.remove_unreferenced_vertices()
        b.export(path(k))
    b = raw(k)
    assert b.is_volume and b.body_count == 1 and b.is_winding_consistent
    st = cq.importers.importStep(str(s)).val()
    assert st.isValid() and len(st.Solids()) == 1
    delta = 100 * (b.volume / st.Volume() - 1)
    assert abs(delta) < 0.15 and abs(b.bounds[0, 2]) < 0.00001
    print(
        k,
        "volume",
        round(b.volume, 3),
        "faces",
        len(b.faces),
        "size",
        b.extents,
        "delta %",
        round(delta, 6),
        flush=True,
    )
    return dict(
        filename=STEM[k],
        cad_solid=1,
        mesh_closed=True,
        mesh_components=1,
        step_reimport_valid=True,
        triangles=len(b.faces),
        stl_mm3=b.volume,
        step_mm3=st.Volume(),
        difference_pct=delta,
        extents_mm=b.extents,
    )


if __name__ == "__main__":
    extra_dirs()
    a = A()
    checks = {
        k: export(k, p)
        for k, p in [("A", a), ("B", a.mirror("XZ")), ("W", holder()), ("S", spacer())]
    }
    for i in [1, 2, 3]:
        for f in ["Q", "F"]:
            k = f + str(i)
            checks[k] = export(k, leaf(i, f == "Q"))
    checks.pop("F1")
    save("solids", checks)
