"""Reconstruct the native inspection cutouts and audit their cached representation."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

import numpy as np
from scipy.spatial import HalfspaceIntersection
from shapely import contains_xy
from shapely.geometry import MultiPoint, Polygon
from shapely.validation import explain_validity

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "wing_fastener_mission_20261130"))
from aim_windows import Probe
from aperture_motion import Gate
from side_apertures import measure
from wing_scene import Wing, aperture, encode, placed_reference


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def aperture_hull(gate):
    interior = np.asarray(gate.shape.convex_hull.centroid.coords[0])
    points = HalfspaceIntersection(gate.planes, interior).intersections
    return MultiPoint(points).convex_hull


def corrected_gate(wing, probe, marker):
    gate = Gate(wing, probe, marker)
    wires = np.asarray(marker["outline_mm"]) @ gate.basis
    polygon = Polygon(wires[:, 1:])
    if not polygon.is_valid:
        raise ValueError(f"Invalid native rim: {explain_validity(polygon)}")
    return gate


def ray_audit(wing, old, revised):
    """Check normal rays over the planar passage and preserve blocked samples."""
    low, high = np.asarray(revised.bounds)
    y, z = np.meshgrid(np.arange(low[0], high[0], 5.), np.arange(low[1], high[1], 5.))
    points = np.column_stack((y.ravel(), z.ravel()))
    safe = contains_xy(revised.shape.buffer(-2.), points[:, 0], points[:, 1])
    points = points[safe]
    inside_old = contains_xy(old.shape, points[:, 0], points[:, 1])
    outside = np.column_stack((np.zeros(len(points)) + revised.x + 8., points)) @ revised.basis.T
    inside = outside - 38. * revised.normal
    length, triangles = wing.first_hit(outside, inside)
    collision = (triangles >= 0) & (length < 38.)
    return dict(grid_mm=5., planar_rim_inset_mm=2., ray_length_mm=38.,
                shared_rays=int(inside_old.sum()), expanded_rays=int((~inside_old).sum()),
                shared_hits=int((inside_old & collision).sum()),
                expanded_hits=int((~inside_old & collision).sum()),
                first_hit_plane_mm=np.percentile(
                    revised.x + 8. - length[collision], [0, 25, 50, 75, 100]).tolist() if collision.any() else [],
                hit_coordinates_mm=points[collision].tolist())


def run(args):
    wing, probe = Wing(args.legacy), Probe(24., 32.)
    prior = wing.evidence
    file_map = {"Assembly": args.assembly, "Area 1": args.area1, "Area 3": args.area3}
    hashes = {name: checksum(path) for name, path in file_map.items()}
    expected = {"Assembly": prior["inspected_assembly_sha256"],
                "Area 1": prior["source_panel_hashes"][0], "Area 3": prior["source_panel_hashes"][2]}
    if hashes != expected:
        raise ValueError("The native STEP sources differ from the archived scene")
    updated = aperture(args.area1, placed_reference(args.assembly)[0])
    if updated is None:
        raise ValueError("No native oval was found in the Area 1 file")
    ribs = measure(args.area3, args.assembly)
    gates = {key: corrected_gate(wing, probe, value) for key, value in {"oval": updated, **ribs}.items()}
    old, revised = Gate(wing, probe), gates["oval"]
    np.testing.assert_allclose(old.basis, revised.basis, rtol=0., atol=1e-10)
    np.testing.assert_allclose(old.x, revised.x, rtol=0., atol=1e-8)
    old_hull, new_hull = aperture_hull(old), aperture_hull(revised)
    old_vertices = np.asarray(old_hull.exterior.coords)
    guard_discrepancy = max(0., (old_vertices @ revised.planes[:, :2].T + revised.planes[:, 2]).max())
    old_raw = Polygon((np.asarray(prior["aperture"]["outline_mm"]) @ old.basis)[:, 1:])
    throats = [corrected_gate(wing, probe, rim) for rim in updated["inner_rims"]]
    audit = dict(
        source_step_sha256=hashes, old_contour_invalidity=explain_validity(old_raw),
        old_rim_dimensions_mm=(old.bounds[1] - old.bounds[0]).tolist(),
        corrected_rim_dimensions_mm=(revised.bounds[1] - revised.bounds[0]).tolist(),
        old_polygon_area_mm2=old.shape.area, corrected_polygon_area_mm2=revised.shape.area,
        old_guard_area_mm2=old_hull.area, corrected_guard_area_mm2=new_hull.area,
        old_guard_outside_corrected_guard_mm2=old_hull.difference(new_hull).area,
        old_guard_fully_contained=new_hull.covers(old_hull),
        old_guard_max_corrected_plane_violation_mm=guard_discrepancy,
        common_plane_x_mm=revised.x, fixed_source_mesh_sha256=checksum(args.legacy / "scene.npz"),
        native_inner_rims=[dict(plane_x_mm=rim.x, dimensions_mm=(rim.bounds[1] - rim.bounds[0]).tolist(),
                                polygon_area_mm2=rim.shape.area) for rim in throats],
        side_rim_dimensions_mm={key: (gate.bounds[1] - gate.bounds[0]).tolist()
                                for key, gate in gates.items() if key != "oval"},
        oval_ray_audit=ray_audit(wing, old, revised),
    )
    args.out.mkdir(parents=True, exist_ok=False)
    for name in ("scene.npz", "targets.json"):
        shutil.copyfile(args.legacy / name, args.out / name)
    encode(args.out / "source_evidence.json", {**prior, "aperture": updated})
    encode(args.out / "side_apertures.json", ribs)
    encode(args.out / "aperture_audit.json", audit)
    print(json.dumps({**audit, "oval_ray_audit": {
        key: value for key, value in audit["oval_ray_audit"].items() if key != "hit_coordinates_mm"
    }}, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("legacy", "assembly", "area1", "area3", "out"):
        parser.add_argument(key, type=Path)
    run(parser.parse_args())
