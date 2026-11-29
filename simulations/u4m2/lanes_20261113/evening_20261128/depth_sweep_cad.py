"""Build deeper native crown-section variants with the archived 28 Nov rib_patch profile.

Writes only into this run's results/crown_cad folder (the archived closeout folder is untouched).
Checks mirror crown_variants.build(): valid single solid after STEP round trip, patches beyond the
0.30 mm slot region (|z| > 19.970314 mm, r > 6.5 mm), far-field surface unchanged (< 0.012 mm).
"""

import argparse
import json
from pathlib import Path
import sys

import cadquery as cq
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "closeout_20261128"))
import crown_variants as cv  # noqa: E402

OUT = HERE / "results" / "crown_cad"


def rib_patch_g1(center, normals, sign, extra_depth, power=2, samples=33):
    """Same 1.58 mm-backed patch as cv.rib_patch, but the profile spline is interpolated with
    the analytic end derivatives d/df[c + R(cos t, sin t)] = R*dtheta*(-sin t, cos t) at the
    sample parameters (scale=False).  The archived call passed unit tangents with
    scale=True, which made the spline overshoot the R1.50 arc by about 0.006 mm near its
    end; the fused face then meets the arc in a near-tangent crossing seam."""
    base = 1.5
    point = lambda x: cq.Vector(x[0], -1.5, sign * x[1])
    angles = np.unwrap(np.arctan2(normals[:, 1], normals[:, 0]))
    fraction = np.linspace(0, 1, samples)
    sweep = angles[-1] - angles[0]
    theta = angles[0] + sweep * fraction
    depth = extra_depth * np.sin(np.pi * fraction) ** power
    profile = center + (base - depth[:, None]) * np.c_[np.cos(theta), np.sin(theta)]
    tangents = [cq.Vector(*(base * sweep * np.array([-np.sin(a), 0.0, sign * np.cos(a)])))
                for a in angles[[0, 2]]]
    edge = cq.Edge.makeSpline([point(q) for q in profile], tangents=tangents,
                              parameters=list(fraction), scale=False)
    t = np.linspace(0, 1, 2001)
    pts = np.asarray([edge.positionAt(x).toTuple() for x in t])
    radial = np.linalg.norm(np.c_[pts[:, 0], sign * pts[:, 2]] - center, axis=1)
    overshoot = float(radial.max() - base)
    front = profile[[0, samples // 2, -1]]
    back = center + 1.58 * normals
    a, _, b = [point(q) for q in front]
    c, m, d = [point(q) for q in back[::-1]]
    wire = cq.Wire.assembleEdges([edge, cq.Edge.makeLine(b, c),
                                  cq.Edge.makeThreePointArc(c, m, d), cq.Edge.makeLine(d, a)])
    return cq.Solid.extrudeLinear(wire, [], cq.Vector(0, 3, 0)), overshoot


def build(depths, g1=False, power=2):
    OUT.mkdir(parents=True, exist_ok=True)
    native = cq.importers.importStep(str(cv.SOURCE)).val().rotate((0, 0, 0), (0, 0, 1), -22.5)
    center, normals = cv.crown_section(native)
    control = trimesh.load_mesh(cv.OUT / "native_control_lattice.stl")
    summary_path = OUT / "geometry.json"
    summary = json.loads(summary_path.read_text()) if summary_path.exists() else {"variants": {}}
    for depth in depths:
        name = f"depth_{depth:.2f}".replace(".", "p") + ("_g1" if g1 else "") + (f"_sin{power}" if power != 2 else "")
        try:
            overshoot = None
            if g1:
                built = [rib_patch_g1(center, normals, sign, depth, power) for sign in (-1, 1)]
                overshoot = max(o for _, o in built)
                assert overshoot < 1e-6, overshoot
                patches = [solid.rotate((0, 0, 0), (0, 0, 1), angle)
                           for angle in cv.BS.RIBS for solid, _ in built]
            else:
                patches = [cv.rib_patch(center, normals, sign, extra_depth=depth)
                           .rotate((0, 0, 0), (0, 0, 1), angle)
                           for angle in cv.BS.RIBS for sign in (-1, 1)]
            assert all(p.isValid() and p.Volume() > 0 for p in patches)
            candidate = native.fuse(*patches, tol=1e-6).clean()
            assert candidate.isValid() and len(candidate.Solids()) == 1
            gain = candidate.Volume() - native.Volume()
            vertices = np.asarray([v.Center().toTuple() for p in patches for v in p.Vertices()])
            assert np.hypot(vertices[:, 0], vertices[:, 1]).min() > 6.5
            assert min(min(abs(b.zmin), abs(b.zmax)) for b in (p.BoundingBox() for p in patches)) > 19.970314
            dest = OUT / (name + ".step")
            cq.exporters.export(candidate, str(dest))
            lines = dest.read_text(encoding="ascii").splitlines()
            dest.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="ascii")
            loaded = cq.importers.importStep(str(dest)).val()
            assert loaded.isValid() and len(loaded.Solids()) == 1
            lattice = cv.write_lattice(loaded, OUT / (name + "_lattice.stl"))
            r = np.hypot(*control.vertices[:, :2].T)
            z = np.abs(control.vertices[:, 2])
            away = (r < 6.5) | (r > 14) | (z < 19.97) | (z > 29)
            far = trimesh.proximity.closest_point(lattice, control.vertices[away])[1]
            assert far.max() < 0.012
            # Distance of the mid-span profile point from the original R1.50 arc centre.
            summary["variants"][name] = dict(
                valid=True, extra_depth_mm=depth, profile="g1_analytic_tangent" if g1 else "archived_unit_tangent",
                depth_shape=f"sin^{power}", spline_overshoot_beyond_R1p5_mm=overshoot, profile_offset_from_arc_centre_at_midspan_mm=1.5 - depth,
                volume_added_mm3=gain, PA12_added_g=0.00101 * gain,
                lattice_volume_delta_mm3=float(lattice.volume - control.volume),
                maximum_far_vertex_change_mm=float(far.max()), watertight=bool(lattice.is_volume),
                bodies=int(lattice.body_count))
        except (RuntimeError, ValueError, AssertionError) as error:
            summary["variants"][name] = dict(valid=False, extra_depth_mm=depth, error=repr(error))
        print(name, summary["variants"][name], flush=True)
        summary_path.write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("depths", type=float, nargs="+")
    p.add_argument("--g1", action="store_true")
    p.add_argument("--power", type=int, default=2)
    a = p.parse_args()
    build(a.depths, a.g1, a.power)
