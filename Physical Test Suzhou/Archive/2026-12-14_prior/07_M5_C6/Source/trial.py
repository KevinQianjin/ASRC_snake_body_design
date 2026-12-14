"""Single fork trial over one pair of stanchions, with a Q2 coupon in a complete guide."""

from assembly_c6 import *
from links import *


def trial():
    a = cq.Assembly(name="C6_single_Q2")
    tr = {
        "Lower": ("A", guidepose("A", 0)),
        "Upper": ("B", guidepose("B", 0)),
        "Gauge": ("Q2", Rot(HINGES[0]) @ T(x=RP) @ np.linalg.inv(FLAT)),
        "Pin": ("pin", Rot(HINGES[0])),
    }
    for i, s in enumerate([-1, 1]):
        for k in ["screw", "nut"]:
            tr[k + str(i)] = (k, fast_pose(0, HINGES[0], s))
    for ky, (k, mat) in tr.items():
        u = gp_Trsf()
        u.SetValues(*mat[:3].ravel().tolist())
        a.add(
            nominal(k),
            loc=cq.Location(u),
            name=ky,
            color=cq.Color(*(b / 255 for b in rgb(k))),
        )
    fn = OUT / "STEP" / "C01_Q2_trial_assembly.step"
    a.export(str(fn), mode="default")
    obj = cq.importers.importStep(str(fn)).val()
    assert obj.isValid() and len(obj.Solids()) == 8
    res = {}
    for i in [1, 2, 3]:
        solids = {
            ky: loc(standard(k if k != "Q2" else "Q" + str(i)), p)
            for ky, (k, p) in tr.items()
        }
        checks = [touch(a, b) for a, b in itertools.combinations(solids.values(), 2)]
        res["Q" + str(i)] = {"pairs": len(checks), "max_volume_mm3": max(checks)}
        assert max(checks) < 0.0001
    save("one_seat", dict(STEP_Q2_readback=8, trial_envelopes=res))
    print(res)


if __name__ == "__main__":
    trial()
