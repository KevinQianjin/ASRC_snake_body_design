"""Where a winch trajectory fits, use it to reach an existing group of inserted views."""

from curl import scene, check, Geometry, J, save, np, make_shapes
from connect import data, read
from cast import standard


def augment():
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for pf in sorted((J / "profiles").glob("A*.npz")):
        k = pf.stem[:6]
        dst = J / "trees" / (k + "_steer.json")
        if dst.exists():
            continue
        treefile = J / "trees" / (k + "_fixture.json")
        if not treefile.exists():
            continue
        tree = read(treefile)
        a = tree["entry"]
        if (
            a["source"] != pf.stem.rsplit("_", 1)[0]
            or a["rot_deg"] != 0
            or np.linalg.norm(a["shift_mm"]) > 1e-7
        ):
            continue
        p = dict(np.load(pf))
        shapes = make_shapes(g, p)
        x = make_shapes(g, data(a["source"]))[0]
        for f, v in zip(x, shapes[0]):
            np.testing.assert_allclose(f, v, atol=1e-6, rtol=0.0)
        result = check(G, shapes)
        print(pf.name, result)
        if result != "ok":
            continue
        tree["entry"] = dict(
            mode="steer" if len(shapes) > 1 else "axial",
            source=pf.stem,
            shift_mm=[0.0, 0.0, 0.0],
            rot_deg=0.0,
        )
        save(J / "trees" / (k + "_" + tree["entry"]["mode"] + ".json"), tree)


if __name__ == "__main__":
    augment()
