from common_c6 import *


def rings(k, z):
    mesh = raw(k)
    data = tm.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])[:, :, :2]
    p = sh.get_parts(sh.polygonize(sh.linestrings(data.round(6))))
    return max(p, key=lambda g: g.area).simplify(0.018)


if __name__ == "__main__":
    for k in KEYS + ["B10"]:
        if k != "F1":
            z = 1.531 if k in "AB" else 1.081
            g = rings(k, z)
            print(k, g.area, g.bounds, len(g.interiors))
