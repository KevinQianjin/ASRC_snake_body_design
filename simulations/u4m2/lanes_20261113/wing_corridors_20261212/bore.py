"""Compare candidate carriage axes and seek nearly normal, low-offset hold poses.

This test never awards a route. Only the fixed adapter is swept on its axis.
A body root already outside at capture need not cross the bore during removal.
"""

from restore import J, R, np, scene, save
from fit_window import fixture, lens, FAILURES, InspectionPlant, HEAD_COM_MM, local
from restore import D
from importlib.util import module_from_spec, spec_from_file_location

_spec = spec_from_file_location("steering_adapter", D / "adapter.py")
_adapter = module_from_spec(_spec)
_spec.loader.exec_module(_adapter)
measure, tests = _adapter.measure, _adapter.tests
from assemble import table
from unittest.mock import patch
import free_pose, argparse


def normal(g, ns, b, align=False):
    r = g.inner_rims[-1]
    u = b[:, 0] @ r.basis
    x = ns[0] @ r.basis
    c = x[1:] + (r.x - x[0]) * u[1:] / min(-0.05, u[0]) - r.center[1:]
    # Shaft direction and centre at the smallest rim. The rod and probe
    # still see the original CAD walls, force limits and load.
    return np.r_[
        fixture(g, ns, b, False), 6.0 * (0.082 - np.r_[c, -c]), 60.0 * (0.027 - np.r_[u[1:], -u[1:]])
    ]


def seek(w, ports, t, sources):
    plant = InspectionPlant(HEAD_COM_MM)
    for src in sources:
        d = dict(np.load(J / "holds" / (src + ".npz")))
        i = str(d["id"])
        g = ports[str(d["port"])]
        b = d["base"]
        plant.orient(b)
        z = d["z"]
        n, m, F = local(plant, z, g)
        init = dict(root_frame=b, z=z, tension=d["tension"])
        window = dict(frame=b @ F, head_mm=d["root"] + b @ n[49])
        name = src + "_normal"
        try:
            with patch.object(free_pose, "vision", lens), patch.object(free_pose, "shaft", normal):
                free_pose.solve_free(
                    w, g, t[i], plant, init, window, name, rate=1.0, limit=12, align=True
                )
        except FAILURES as exc:
            save(J / "free" / (name + ".json"), dict(id=i, name=name, port=g.label, result=str(exc)))


def audit(w, ports):
    tests()
    rows = []
    for f in sorted((J / "holds").glob("*.npz")):
        d = dict(np.load(f))
        g = ports[str(d["port"])]
        if g.label == "oval":
            continue
        x = d["root"]
        a = d["base"][:, 0]
        rim = g.inner_rims[-1]
        angle = float(np.degrees(np.arccos(-a @ g.normal)))
        offset = float(np.linalg.norm(rim.line_offset(x, a) @ rim.basis - rim.center))
        crossing = (rim.x - x @ g.normal) / (a @ g.normal)
        start = min(0.0, (g.x + 62.0 - x @ g.normal) / (a @ g.normal))
        dist, face, pt, feature, ref, grid = measure(w, x + a * start, x + 20 * a)
        gap = dist - 32.0
        loc = float((pt - x) @ a)
        result = "adapter passes in isolation" if gap >= 5.0 else "adapter below 5 mm"
        if crossing > 20:
            result = "root and adapter outside inner plane at capture"
        out = dict(
            id=str(d["id"]),
            source=f.stem,
            opening=g.label,
            axis_angle_deg=angle,
            centre_offset_mm=offset,
            inner_plane_station_mm=crossing,
            axis_start_mm=start,
            axis_end_mm=20.0,
            nearest_station_mm=loc,
            nearest_triangle=face,
            feature=feature,
            adapter_clearance_mm=gap,
            four_subdivision_lower_mm=gap - 2.5,
            grid_0p1_lower_mm=grid - 32.05,
            grid_0p1_upper_mm=grid - 32.0,
            witness_error_mm=abs(ref - dist),
            finding=result,
        )
        rows.append(out)
        print(
            out["source"],
            "angle",
            round(angle, 3),
            "radial",
            round(offset, 3),
            "gap",
            round(gap, 4),
            result,
        )
    table(R / "bore_checks.csv", rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sources", nargs="*")
    opt = ap.parse_args()
    w, ports, t = scene()
    if opt.sources:
        seek(w, ports, t, opt.sources)
    else:
        audit(w, ports)
