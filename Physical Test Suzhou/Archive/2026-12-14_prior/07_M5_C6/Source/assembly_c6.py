"""Design STEP with catalogue fastener envelopes and split B reference components."""

from links import *
import cadquery as cq
from OCP.gp import gp_Trsf


def cyl(r, a, b):
    return cq.Solid.makeCylinder(r, b - a, (0, 0, a))


def hexbar(w, h, z):
    return (
        cq.Workplane("XY")
        .polygon(6, 2 * w / np.sqrt(3))
        .extrude(h)
        .val()
        .translate((0, 0, z))
    )


def pin():
    return cq.Solid.makeCylinder(0.50, 6.0, (RP, -3.0, 0), (0, 1, 0))


@lru_cache(None)
def nominal(k):
    if k in STEM:
        obj = cq.importers.importStep(str(OUT / "STEP" / (STEM[k] + ".step"))).val()
    elif k.startswith("B"):
        obj = cq.importers.importStep(
            str(next((R / "06_CAD/STEP_reference").glob(k + "_*.step")))
        ).val()
    elif k == "pin":
        obj = pin()
    elif k == "screw":
        obj = (
            cyl(1.0, H - 6.0, H + 0.10)
            .fuse(cyl(1.9, H, H + 2.0))
            .cut(hexbar(1.5, 1.2, H + 1.0))
        )
    elif k == "nut":
        obj = hexbar(4.0, 1.6, -H - 1.6).cut(cyl(1.001, -H - 2.0, -H + 0.3))
    else:
        raise KeyError(k)
    assert obj.isValid() and len(obj.Solids()) == 1
    return obj.Solids()[0]


def color(k):
    return {
        "A": "175989",
        "B": "099588",
        "W": "7E56A2",
        "pin": "EF992D",
        "screw": "667D92",
        "nut": "8A9CAE",
        "rope": "B93E34",
        "rod": "536984",
        "B10": "77918E",
        "B12": "E8AA50",
        "B06": "9BABBB",
        "B07": "9BABBB",
        "S": "AF6D2A",
    }.get(k, "C95231" if k[0] == "F" else "E47333")


def rgb(k):
    return tuple(bytes.fromhex(color(k)))


def export_assembly(v):
    a = cq.Assembly(name=f"M5_C6_F{v}_dry_fit")
    labels = {}
    for name, (k, mat) in pieces(v).items():
        if k in ("rope", "rod"):
            continue
        u = gp_Trsf()
        u.SetValues(*mat[:3].ravel().tolist())
        a.add(
            nominal(k),
            loc=cq.Location(u),
            name=name + "_" + k,
            color=cq.Color(*(b / 255 for b in rgb(k))),
        )
        labels[name] = {"source": k, "matrix_mm": mat.tolist()}
    fn = OUT / "STEP" / f"M5_C6_F{v}_dry_fit.step"
    a.export(str(fn), mode="default")
    print(fn, "written", fn.stat().st_size, flush=True)
    back = cq.importers.importStep(str(fn)).val()
    assert len(back.Solids()) == len(labels) and back.isValid()
    print(len(back.Solids()), back.BoundingBox().zlen, flush=True)
    save(
        "assembly_F" + str(v),
        dict(
            components=labels,
            valid=True,
            axial_mm=back.BoundingBox().zlen,
            readback_solids=len(back.Solids()),
            scope="Geometric assembly, stock envelopes without threads. Existing B06/B07/B10/B12 context only. No outer guides, ropes, backbone or test jig.",
        ),
    )


if __name__ == "__main__":
    for v in [2, 3]:
        export_assembly(v)
