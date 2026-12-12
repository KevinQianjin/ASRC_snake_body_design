"""Test sharing near-adjacent edge, plate and roof views."""

from window import *
from fast_port import trees
from corridor import step_path
from copy import deepcopy


def pair(w, g, t, G, key, ids):
    tree = trees(key)
    entry = tree["entry"]
    s = shapes(g, load_profile(entry["source"]))[0]
    cloud = tree["cloud"]
    root = key[:6]
    for i in ids:
        k = root[:3] + "%03d" % i
        old = sorted(
            (p for p in cloud if p != "root"),
            key=lambda p: np.linalg.norm(np.array(t[k]["center_mm"]) - t[p]["center_mm"]),
        )
        origins = [
            np.array(cloud[j]["q"]) + np.r_[np.array(t[k]["center_mm"]) - t[j]["center_mm"], 0.0]
            for j in old[:6]
        ]
        sh = qs(s, origins[0])
        r = bridge(G, sh, sh)[0]
        co = optical_test(w, g, t[k], sh)
        print(
            key,
            k,
            "direct",
            r,
            co,
            "closest",
            G.distance(sh[0][1:]).min().round(2),
            np.argmin(G.distance(sh[0][1:])) + 1,
        )
        if not r and co is not None:
            ans = [
                dict(
                    shift_mm=origins[0][:3].tolist(),
                    rot_deg=np.rad2deg(origins[0][3]),
                    coil_mm=co.tolist(),
                )
            ]
        else:
            ans = region(
                w, g, G, s, t[k], origins, power=14, angle=12.0, height=10.0, side=15.0, along=10.0
            )
            print("samples", len(ans))
        for v in ans:
            b = Q(v)
            a = np.array(cloud[old[0]]["q"])
            trail = step_path(G, s, a, b, tries=80)
            if trail is not None:
                cloud[k] = dict(
                    parent=old[0], q=b.tolist(), trail=np.array(trail).tolist(), coil_mm=v["coil_mm"]
                )
                save(L / "trees" / (key + "_pair.json"), tree)
                print("paired", key, k)
                break


def main():
    w, ps, t = scene()
    g = ps["oval"]
    G = Geometry(w)
    for key, ids in [
        ("A1-001_steer", [2]),
        ("A1-002_steer", [1]),
        ("A1-079_fixture", [80]),
        ("A1-080_f1", [79]),
        ("A3-007_axial", [2, 3]),
        ("A2-007_axial", [1, 58, 61]),
        ("A2-008_axial", [2]),
        ("A2-027_smooth_fl_ext", [27]),
        ("A2-036_smooth_fl_ext", [27]),
        ("A2-036_east_rrt", [36, 33]),
    ]:
        pair(w, g, t, G, key, ids)


if __name__ == "__main__":
    main()
