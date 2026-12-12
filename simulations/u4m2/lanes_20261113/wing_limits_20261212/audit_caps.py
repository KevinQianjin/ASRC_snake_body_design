"""Rebuild forces, stiffness, module rotations and shaft collinearity for saved states."""

from pathlib import Path
import os, sys
from bay import read, save, scene
import numpy as np
from cast import make_shapes as original_shapes
import audit

B = Path(__file__).resolve().parent
OUT = B / "results"
OLD = B.parent / "wing_oval_20261212" / "results"
L = Path(os.environ["L"])


def locked_shapes(g, d):
    s = original_shapes(g, d)
    b = d["base"][:, 0]
    for a in s:
        v = a[0][1] - a[0][0]
        a[0][0] = a[0][1] - b * (v @ b)
        assert 0.0 < (v @ b) < 2100.0
        assert np.linalg.norm(np.cross(b, a[0][1] - a[0][0])) < 1.0e-7
    return s


def precert(name):
    f = L / "profiles" / (name + ".npz")
    d = dict(np.load(f))
    values = audit.fresh(d)
    for s in values:
        assert min(s["tensions_N"]) >= 2.5 and max(s["tensions_N"]) <= 30.0
        assert s["bend_deg"][-2] <= 105.0 and s["bend_deg"][-1] <= 27.0
    save(L / "audited" / (name + ".json"), dict(hash=audit.digest(f), values=values))
    print("certified", name, len(values), min(x["tangent"] for x in values), flush=True)


base_audit = audit.audit_one


def check_pass(w, g, ts, G, job, d, samp):
    from cast import pos

    # A solved end posture can be carried through the oval on a straight inclined rail.
    e = job["entry"]
    for v in samp:
        assert 2.5 <= min(v["tensions_N"]) <= max(v["tensions_N"]) <= 30.0
        assert v["bend_deg"][-1] <= 27 and max(v["bend_deg"]) <= 105.0
    feed_old = audit.feed
    if "port_q" in e:
        a, b = np.array(e["port_q"])
        assert np.max(abs(a)) == 0.0 and b[3] == 0.0
        audit.feed = lambda s: pos(s, b[:3])
    try:
        return base_audit(w, g, ts, G, job, d, samp)
    finally:
        audit.feed = feed_old


def compile_plan(folder=OUT):
    audit.audit_one = check_pass
    audit.make_shapes = locked_shapes
    audit.OUT = folder
    audit.STATE_PATH = OUT / "states"
    audit.J = L
    save(folder / "fixed_base.json", [])
    audit.compile_plan()


if __name__ == "__main__":
    if "--compile" in sys.argv:
        compile_plan()
    else:
        for name in sys.argv[1:]:
            try:
                precert(name)
            except Exception:
                import traceback

                traceback.print_exc()
