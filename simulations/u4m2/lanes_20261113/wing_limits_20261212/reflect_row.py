"""Re-evaluate a reflected row on the actual, asymmetric end-panel and aperture geometry."""

from combine import *
from refit_loads import flip


def mirror(w, g, G, t, plant):
    orig = "A2-027_wideC"
    src = "A2-027_fan_fl"
    v = flip(dict(np.load(L / "proposals" / (orig + ".npz"))))
    np.savez_compressed(L / "proposals" / (src + ".npz"), **v)
    p = read(L / "proposals" / (orig + ".json"))
    aims = []
    keys = []
    for k, q in zip(p["keys"], p["q"]):
        j = "A2-%03d" % (63 - int(k[3:]))
        delta = np.array(t[j]["center_mm"]) - np.array(t[k]["center_mm"]) * [1.0, 1.0, -1.0]
        aims.append((np.array(q) * [1.0, 1.0, -1.0, -1.0] + np.r_[delta, 0.0]).tolist())
        keys.append(j)
    save(L / "proposals" / (src + ".json"), dict(keys=keys, q=aims))
    link(w, g, G, plant, t, src, src, 36, list(range(33, 58, 3)))


if __name__ == "__main__":
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    plant = InspectionPlant(HEAD_COM_MM)
    mirror(w, g, G, t, plant)
