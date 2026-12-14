"""Stock tab assembly. Use the original anchors on the U4 head disk."""

from common_c6 import *
import four_leaf as u


def objs():
    rows = u.read("M2/assembly.json")
    mod = {}
    for it in rows:
        mod[it["position"]] = u.solid(
            u.load(next(R.glob("**/" + it["stl"])))
        ).transform(np.array(it["assembly_from_stl"])[:3])
    leaves = u.load(u.HERE.parent / "guides_v2/U_leaf_springs.stl").split()
    for i, (sx, sy) in u.CORNERS.items():
        mod["leaf" + i] = u.solid(
            next(q for q in leaves if tuple(np.sign(q.centroid[:2])) == (sx, sy))
        )
        for end in ["N", "F"]:
            for k, o in u.hw().items():
                if k != "bit":
                    mod[k + end + i] = o.transform(u.mount(sx, sy, end == "F")[:3])
    return mod


def new4():
    d = u.solid(u.load(R / "02_STL/B03_U4_D_A.stl"))
    p = u.box(3.25, 10.35, 16.20, 22.98, 2.84, 3.20)
    rails = u.box(2.25, 3.25, 16.20, 22.98, 2.84, 4.7) + u.box(
        10.35, 11.35, 16.20, 22.98, 2.84, 4.7
    )
    slot = u.box(3.24, 3.60, 15.5, 23.2, 3.2, 7.2)
    tool = u.cyl(u.X, u.Y, -0.10, 8, 1.2) + u.cyl(u.X, u.Y, -0.10, 1, 2.3, 1.20)
    for sx, sy in u.CORNERS.values():
        d = (d + u.mirror(p + rails, sx, sy)) - u.mirror(slot + tool, sx, sy)
    return d


def route(o, zdr=4.10):
    for j, (ln, (sx, sy)) in enumerate(u.CORNERS.items()):
        t = u.mount(sx, sy, True)
        name = "T08-" + str(15 + j)
        parts = [
            u.box(-3.3, 3.3, -3.4, 3.4, 0, 3.2),
            u.box(-1.5, 1.5, 3.39, 9.65, 0, 3.2),
            u.hw()["nut"],
        ]
        placed = [loc(q, t) for q in parts]
        near = [(-sx * u.X, sy * 24, -zdr), (-sx * u.X, 0, -zdr)]
        shifts = near + [(0, 0, -zdr), (0, 0, 0)]
        for step, (b, e) in enumerate(zip(shifts, shifts[1:])):
            V = u.tabsweep([a.translate(b) for a in placed], np.subtract(e, b))
            for n, v in o.items():
                if n not in (name, "nutF" + ln, "screwF" + ln):
                    yield (name + "/" + str(step), V, n, v)


def make4():
    import four_leaf_step as st
    from reference_step import plate
    import cadquery as cq

    d = new4()
    assert len(d.decompose()) == 1
    out = OUT / "STL/B23_U4_B_anchor_A.stl"
    t = u.mesh(d)
    t.export(out)
    v = tm.load_mesh(out)
    assert (
        v.is_volume
        and v.body_count == 1
        and v.is_watertight
        and abs(v.volume - d.volume()) < 0.02
    )
    before = u.solid(u.load(R / "02_STL/B03_U4_D_A.stl"))
    loaded = mesh2m(v)
    # Protect the A rope channels and the return groove. Section radius includes wall material.
    a_mask = u.union(
        u.box(-2.9, 2.9, 14.9, 31.5, -0.5, 8).rotate((0, 0, i)) for i in ANG
    )
    mask_delta = ((loaded - before) ^ a_mask).volume() + (
        (before - loaded) ^ a_mask
    ).volume()
    print("protected anchor change", mask_delta)
    assert mask_delta < 0.0001
    ref = plate("U4", 1)
    parts = [
        st.box(3.25, 10.35, 16.20, 22.98, 2.84, 3.20),
        st.box(2.25, 3.25, 16.2, 22.98, 2.84, 4.7),
        st.box(10.35, 11.35, 16.2, 22.98, 2.84, 4.7),
    ]
    tool = st.cyl(u.X, u.Y, -0.10, 8, 1.2).fuse(
        cq.Solid.makeCone(2.3, 1.2, 1.10, (u.X, u.Y, -0.10))
    )
    slot = st.box(3.24, 3.6, 15.5, 23.2, 3.2, 7.2)
    for sx, sy in u.CORNERS.values():

        def flip(a):
            if sx < 0:
                a = a.mirror("YZ")
            if sy < 0:
                a = a.mirror("XZ")
            return a

        ref = ref.fuse(*[flip(p) for p in parts]).cut(flip(tool), flip(slot)).clean()
    q = st.step(OUT / "STEP/B23_U4_B_anchor_A.step", ref)
    return {
        "print_volume_mm3": v.volume,
        "step_volume_mm3": q.Volume(),
        "relative_volume_difference": (q.Volume() - v.volume) / v.volume,
        "protected_A_channel_delta_mm3": mask_delta,
    }


def verify():
    result = {}
    for variant in ["U1_to_U3", "U4"]:
        o = objs()
        if variant == "U4":
            o["T08-02"] = loc(
                mesh2m(tm.load_mesh(OUT / "STL/B23_U4_B_anchor_A.stl")),
                T(z=48) @ rotation(x=180),
            )
        ropes = {
            str(r) + "_" + str(a): loc(cylinder(1, -48, 48), Rot(a) @ T(x=r))
            for r in (21, 24, 28)
            for a in ANG
        }
        leafs = [k for k in o if k.startswith("leaf")]
        base = list(o)[:10]
        rec = {}

        def check(k, it):
            rec[k] = u.check(k, it)

        check("static", ((a, o[a], b, o[b]) for a, b in itertools.combinations(o, 2)))
        check(
            "straight_ropes",
            ((a, p, b, q) for a, p in o.items() for b, q in ropes.items()),
        )
        check(
            "leaf_feed",
            (
                (a, u.travel(o[a], [0, 0, 102]), b, o[b])
                for i, a in enumerate(leafs)
                for b in base[0:1] + base[2:] + leafs[:i]
            ),
        )
        check(
            "disk_approach",
            (
                (a + str(z), o[a].translate([0, 0, sgn * z]), b, o[b])
                for a, sgn in zip(base[:2], [-1, 1])
                for z in np.linspace(0, 16, 17)
                for b in base[2:] + (leafs if sgn == 1 else [])
            ),
        )

        def access():
            for a, p, b, q in u.access(o, {}):
                if variant == "U4" and a.startswith(
                    ("T08-15/", "T08-16/", "T08-17/", "T08-18/", "nutF")
                ):
                    continue
                yield a, p, b, q
            if variant == "U4":
                yield from route(o, 4.10)

        check("hardware_before_ropes", access())
        if variant == "U4":
            check("control_original_approach", u.access(o, {}))
            check(
                "control_after_ropes",
                ((a, p, b, q) for a, p, b, q in route(o | ropes, 4.10) if b in ropes),
            )
        if variant == "U4":
            for case in rec.values():
                if case["worst_overlapping_pair"]:
                    case["worst_overlapping_pair"] = [
                        name.replace("T08-", "T09-")
                        for name in case["worst_overlapping_pair"]
                    ]
        result[variant] = rec
    save("U_checks", result)


if __name__ == "__main__":
    extra_dirs()
    save("B23", make4())
    verify()
