"""Extract and query the named fuel tank CAD. All geometric coordinates are mm."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROJECT = HERE.parents[1]
BACKBONE = PROJECT / "backbone_20261108"
STEP = ROOT / "cad/tank/tank-v2.step"
SOURCE_HASH = "cd91afaaf497b0c4182aa5d4d4d9e5e57e843bfa8016fc048ac88b26c089581d"
CAD_DEFLECTION_MM = 0.5

GROUP_NAMES = [
    "Upper skin", "Lower skin", "Near side", "Far side", "Low-length end rib",
    "High-length end rib", "Central rib", "Upper stringers", "Lower stringers",
    "Access collars",
]


def source_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(cache):
    """Reuse the existing XCAF tank selection and retain part identity in the mesh."""
    sys.path.insert(0, str(PROJECT))
    from cad_sections import load_tank
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    digest = source_digest(STEP)
    if digest != SOURCE_HASH:
        raise ValueError("The planned port coordinates and labels belong to the pinned tank STEP")
    document, reader, parts, _ = load_tank(STEP)
    print(f"Read {len(parts)} tank CAD leaves", flush=True)
    vertices, faces, provenance = [], [], []
    offset = 0
    for index, part in enumerate(parts):
        body = part["shape"]
        BRepMesh_IncrementalMesh(body, CAD_DEFLECTION_MM, False, .5, True)
        cursor = TopExp_Explorer(body, TopAbs_FACE)
        while cursor.More():
            surface = TopoDS.Face_s(cursor.Current())
            location = TopLoc_Location()
            triangulation = BRep_Tool.Triangulation_s(surface, location)
            if triangulation is not None:
                transform = location.Transformation()
                points = np.array([
                    triangulation.Node(i).Transformed(transform).Coord()
                    for i in range(1, triangulation.NbNodes() + 1)
                ])
                triangles = np.array([
                    triangulation.Triangle(i).Get()
                    for i in range(1, triangulation.NbTriangles() + 1)
                ]) - 1
                if surface.Orientation() == TopAbs_REVERSED:
                    triangles = triangles[:, ::-1]
                vertices.append(points * [-1, 1, -1])
                faces.append(triangles + offset)
                provenance.append(np.full(len(triangles), index, dtype=np.int16))
                offset += len(points)
            cursor.Next()
        if (index + 1) % 90 == 0:
            print(f"Tessellated {index + 1}/{len(parts)} leaves", flush=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        cache, vertices=np.vstack(vertices), faces=np.vstack(faces),
        part_ids=np.concatenate(provenance),
        labels=json.dumps([p["assembly_path"][1:] for p in parts]),
        source_sha256=digest,
    )
    print(f"Saved labelled CAD triangles to {cache}", flush=True)


def surface_types(labels, ids, normals):
    """Select named interior surfaces of the sample tank and keep every selected face."""
    kinds = np.full(len(ids), -1, dtype=np.int16)
    _, ny, nz = normals.T
    for i, path in enumerate(labels):
        hit = ids == i
        if path[-1] == "FT P1":
            kinds[hit & (ny < -.5)] = 0
        elif path[-1] == "FT P2":
            kinds[hit & (ny > .5)] = 1
        elif path[-1] == "SOLID" and "FT P10" in path:
            kinds[hit & (nz > .45)] = 2
        elif path[-1] == "SOLID" and "FT P11" in path:
            kinds[hit & (nz < -.45)] = 3
        elif path[-1] == "COMPOUND" and "FT P9" in path:
            kinds[hit] = 4
        elif path[-1] == "COMPOUND" and "FT P8" in path:
            kinds[hit] = 5
        elif path[-1] == "COMPOUND" and "FT P7" in path:
            kinds[hit] = 6
        elif path[-1] in ("FT P4", "FT P5"):
            kinds[hit & (ny < .45)] = 7
        elif path[-1] == "FT P6":
            kinds[hit & (ny > -.45)] = 8
        elif path[-1] == "FT P3":
            kinds[hit & (ny > -.4)] = 9
    return kinds


def subdivide(triangles, normals, kinds, source_faces, edge_mm):
    """Bisect longest edges to preserve area while setting the coverage sample scale."""
    batches = []
    while len(triangles):
        edges = np.linalg.norm(triangles - np.roll(triangles, -1, axis=1), axis=2)
        index = edges.argmax(axis=1)
        split = edges.max(axis=1) > edge_mm
        if (~split).any():
            keep = ~split
            batches.append((triangles[keep], normals[keep], kinds[keep], source_faces[keep]))
        if not split.any():
            break
        t = triangles[split]
        i = index[split]
        n = np.arange(len(t))
        a, b, c = t[n, i], t[n, (i + 1) % 3], t[n, (i + 2) % 3]
        mid = (a + b) / 2
        triangles = np.concatenate((np.stack((a, mid, c), 1), np.stack((mid, b, c), 1)))
        normals = np.tile(normals[split], (2, 1))
        kinds = np.tile(kinds[split], 2)
        source_faces = np.tile(source_faces[split], 2)
    return tuple(np.concatenate(items) for items in zip(*batches))


def surface_cells(triangles, normals, kinds, source_faces, voxel_mm):
    """Keep area weights and choose a true surface representative in each bin."""
    centers = triangles.mean(axis=1)
    area = np.linalg.norm(
        np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]),
        axis=1,
    ) / 2
    major = np.argmax(np.abs(normals), axis=1)
    direction = major * 2 + (normals[np.arange(len(normals)), major] > 0)
    key = np.c_[kinds, direction, np.floor(centers / voxel_mm)].astype(np.int32)
    _, inverse = np.unique(key, axis=0, return_inverse=True)
    weight = np.bincount(inverse, weights=area)
    averages = np.column_stack([
        np.bincount(inverse, weights=coord * area) / weight for coord in centers.T
    ])
    distance = np.linalg.norm(centers - averages[inverse], axis=1)
    best = np.full(len(weight), np.inf)
    np.minimum.at(best, inverse, distance)
    positions = np.arange(len(inverse))
    chosen = np.full(len(weight), len(inverse), dtype=int)
    np.minimum.at(chosen, inverse, np.where(distance == best[inverse], positions, len(inverse)))
    return centers[chosen], normals[chosen], kinds[chosen], source_faces[chosen], weight


class TankGeometry:
    def __init__(self, cache, tile_edge=15):
        import fcl
        import trimesh
        import vtk
        from trimesh.ray.ray_pyembree import RayMeshIntersector
        from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

        with np.load(cache) as bank:
            self.vertices = bank["vertices"]
            self.faces = bank["faces"]
            labels = json.loads(bank["labels"].item())
            self.part_ids = bank["part_ids"]
            if bank["source_sha256"].item() != source_digest(STEP):
                raise ValueError("Mesh and STEP revisions differ")
        self.mesh = trimesh.Trimesh(self.vertices, self.faces, process=False)
        self.rays = RayMeshIntersector(self.mesh)
        groups = surface_types(labels, self.part_ids, self.mesh.face_normals)
        self.groups = groups
        chosen = (groups >= 0) & (self.mesh.area_faces > 1e-7)
        triangles, normals, categories, source_faces = subdivide(
            self.mesh.triangles[chosen], self.mesh.face_normals[chosen], groups[chosen],
            np.flatnonzero(chosen), tile_edge * 1.5,
        )
        self.centers, self.normals, self.kinds, self.sources, self.areas = surface_cells(
            triangles, normals, categories, source_faces, tile_edge,
        )
        np.testing.assert_allclose(self.areas.sum(), self.mesh.area_faces[chosen].sum(), rtol=1e-11)
        self.tile_index = cKDTree(self.centers)
        self.tile_edge = tile_edge

        points = vtk.vtkPoints()
        points.SetData(numpy_to_vtk(self.vertices, deep=True))
        cells = vtk.vtkCellArray()
        cells.SetCells(len(self.faces), numpy_to_vtkIdTypeArray(
            np.c_[np.full(len(self.faces), 3), self.faces].astype(np.int64).ravel(), deep=True))
        self.poly = vtk.vtkPolyData()
        self.poly.SetPoints(points)
        self.poly.SetPolys(cells)
        self.locator = vtk.vtkStaticCellLocator()
        self.locator.SetDataSet(self.poly)
        self.locator.BuildLocator()

        self.wall = fcl.CollisionObject(mesh_model(self.vertices, self.faces))
        self.distance_request = fcl.DistanceRequest()
        self.fcl = fcl
        profile = np.load(PROJECT / "results/cavity_profiles.npz")
        self.ports = np.array([
            (x, np.interp(x, profile["length_mm"], profile["floor_mm"]), 648.)
            for x in (449., 1147.)
        ])

    def first_hit(self, base, target):
        if len(target) == 0:
            return np.empty(0), np.empty(0, dtype=int)
        vectors = target - base
        length = np.linalg.norm(vectors, axis=-1)
        directions = vectors / np.maximum(length[..., None], 1e-12)
        dirs = np.atleast_2d(directions)
        starts = np.broadcast_to(base, dirs.shape)
        faces, rows, hits = self.rays.intersects_id(
            starts, dirs, multiple_hits=False, return_locations=True)
        first = np.full(len(dirs), np.inf)
        which = np.full(len(dirs), -1, dtype=int)
        first[rows] = np.linalg.norm(hits - starts[rows], axis=1)
        which[rows] = faces
        return first, which

    def point_gap(self, points):
        import vtk
        closest = [0., 0., 0.]
        cell, sub, d2 = vtk.reference(0), vtk.reference(0), vtk.reference(0.)
        distance = np.empty(len(points))
        for i, point in enumerate(points):
            self.locator.FindClosestPoint(point, closest, cell, sub, d2)
            distance[i] = float(d2) ** .5
        return distance

    def solid_gap(self, obj):
        return self.fcl.distance(obj, self.wall, self.distance_request, self.fcl.DistanceResult())

    def area_summary(self):
        return {name: float(self.areas[self.kinds == k].sum() / 1e6)
                for k, name in enumerate(GROUP_NAMES)}


def mesh_model(vertices, faces):
    import fcl
    body = fcl.BVHModel()
    body.beginModel(len(vertices), len(faces))
    body.addSubModel(np.asarray(vertices), np.asarray(faces))
    body.endModel()
    return body


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    if args.cache.exists():
        raise FileExistsError(args.cache)
    prepare(args.cache)
