"""Replay the adapter and rear centreline against the three native cutout sections."""

import numpy as np
from common import J, loaded, scene
from port_study import save


def rail(w, g, x, axis, radius, sections):
    # Static samples of the fixed 20 mm straight root adaptor. These bounds
    # diagnose a candidate fixture. No articulated edge is credited here.
    depart = (g.x + 45.0 - x @ g.normal) / (axis @ g.normal)
    begin = min(0.0, depart)
    u = np.arange(0.0, begin, -0.25)
    offsets = np.linspace(0.0, 20.0, sections + 1)
    p = x + axis * (u[:, None] + offsets)[..., None]
    gap = w.point_gap(p.reshape(-1, 3)).reshape(len(u), -1).min(axis=1)
    safe = gap - radius - 0.5 - 10.0 / sections
    j = np.argmin(safe)
    return float(safe[j]), float(-u[j]), float(gap[j])


def run():
    w, ports, t = scene()
    results = []
    for i in ["A2-006", "A2-009", "A2-012"]:
        g = ports["rib-2"]
        r = g.inner_rims[-1]
        m, state, b, x = loaded(i)
        cases = [("prior", x, b[:, 0])]
        for k in ["free0", "centered0", "aligned0"]:
            path = J / "holds" / (i + "_" + k + ".npz")
            if not path.exists():
                continue
            d = dict(np.load(path))
            cases.append((k, d["root"], d["base"][:, 0]))
        for key, x, a in cases:
            off = r.line_offset(x, a) @ r.basis - r.center
            ideal = x - r.basis @ off
            for label, root in [(key, x), (key + "_centred_geometry_only", ideal)]:
                v = r.line_offset(root, a) @ r.basis - r.center
                base, where, nearest = rail(w, g, root, a, 31.5, 4)
                fine = rail(w, g, root, a, 31.5, 32)[0]
                row = dict(
                    id=i,
                    setting=label,
                    axis_angle_deg=float(np.degrees(np.arccos(-a @ g.normal))),
                    inner_offset_mm=float(np.linalg.norm(v)),
                    coarse_lower_mm=base,
                    depth_at_lowest_mm=where,
                    point_clearance_mm=nearest - 32.0,
                    fine_lower_mm=fine,
                )
                results.append(row)
                print(i, label, np.round(list(row.values())[2:], 3))
    save(J / "rail.json", results)


if __name__ == "__main__":
    run()
