"""Share the first two right-row entries at the same exact exposure dwell."""

from window import *
from active_exit import run
from refit_loads import InspectionPlant, HEAD_COM_MM
from audit_caps import precert


def link(w, g, G, plant, t, src, new, root, ids):
    r = read(L / "proposals" / (src + ".json"))
    d = dict(np.load(L / "proposals" / (src + ".npz")))
    if d["bend"][0, -1] > 27.0:
        return
    np.savez_compressed(L / "profiles" / (new + ".npz"), **d)
    s = shapes(g, d)[0]
    qs0 = {k: np.array(v) for k, v in zip(r["keys"], r["q"])}
    opts = {}
    for j in ids:
        i = "A2-%03d" % j
        aims = [
            qs0[k] + np.r_[np.array(t[i]["center_mm"]) - t[k]["center_mm"], 0.0]
            for k in sorted(qs0, key=lambda k: abs(j - int(k[3:])))
        ]
        ans = []
        for q in aims:
            v = qs(s, q)
            if not quick(G, v):
                continue
            c = optical_test(w, g, t[i], v)
            if c is not None:
                ans.append(dict(rot_deg=np.rad2deg(q[3]), shift_mm=q[:3].tolist(), coil_mm=c.tolist()))
        if not ans:
            ans = region(w, g, G, s, t[i], aims, power=11, angle=3.0, height=1.2, side=1.0, along=3.0)
        if not ans:
            print("miss", i)
            return
        opts[i] = ans
    anchor = opts["A2-%03d" % root][0]
    e = dict(source=new, mode="steer", rot_deg=anchor["rot_deg"], shift_mm=anchor["shift_mm"])
    out = L / "trees" / (new + "_stations.json")
    reach(G, s, e, opts, out)
    if len(read(out)["cloud"]) != len(ids) + 1:
        return
    if run(w, g, G, plant, new + "_stations"):
        precert(new + "_short")


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    link(w, g, G, plant, t, "A2-027_wideA", "A2-036_wide_fl", 24, list(range(3, 28, 3)))
