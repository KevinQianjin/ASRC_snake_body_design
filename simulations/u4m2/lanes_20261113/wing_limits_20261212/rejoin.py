"""Verify active entry/return of a jointly aimed multi-stop subset."""

from combine import *

if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    for nm in sys.argv[1:]:
        src = "A2-027_" + nm
        v = dict(np.load(L / "proposals" / (src + ".npz")))
        print(nm, "M6", v["bend"][0, -1])
        if v["bend"][0, -1] <= 27.0:
            link(w, g, G, plant, t, src, src + "_fl", 36, list(range(33, 58, 3)))
