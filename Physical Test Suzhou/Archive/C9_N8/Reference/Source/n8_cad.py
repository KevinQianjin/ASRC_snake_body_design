"""Rebuild the Suzhou N8 socket set from C8 / N3. All dimensions in mm.

Usage: python n8_cad.py C8_KIT_ROOT EMPTY_OUTPUT_ROOT
The reference coupon is the C9-T01-06 geometry. Only the central negative
volume is changed on each full disk. Joint witnesses are cut from these disks.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import cadquery as cq
import manifold3d as md
import numpy as np
import trimesh as tm

D = 2.30
L = 15.0
ENTRY, EXIT = 0.45, 0.30
PAIRS = dict(B06="MN", B07="MB", B08="HN", B09="HC")
SAMPLES = [.005, .10, .20, .35, .45, .60, 1.80, 2.999, 3.01, 7.50, 14.70, 14.80, 14.90, 14.995]


def shaft_volume(d, inlet, outlet):
    r = d / 2
    return math.pi * (r*r*L + sum(h*h*(r+h/3) for h in (inlet, outlet)))


def solid(mesh):
    body = md.Manifold(md.Mesh64(vert_properties=np.array(mesh.vertices),
                                tri_verts=np.array(mesh.faces, dtype=np.uint64)))
    assert body.status() == md.Error.NoError
    return body


def cut_profile():
    r = D/2
    section = [(0, -1), (r+ENTRY, -1), (r+ENTRY, 0), (r, ENTRY),
               (r, L-EXIT), (r+EXIT, L), (r+EXIT, L+1), (0, L+1)]
    return (cq.Workplane("XZ").polyline(section).close().revolve().val(),
            md.CrossSection([np.array(section)]).revolve(192))


def coupon(disk):
    part = disk.intersect(cq.Solid.makeBox(10, 10, 17, (-5, -5, -1)))
    lip = cq.Solid.makeBox(12, 12, 15, (-6, -6, 3))
    core = part.cut(lip.cut(cq.Solid.makeCylinder(3.65, 17, (0, 0, 2)))).clean()
    for sign in [1, -1]:
        clip = [(-6, sign*6), (-6, sign*1.9), (-1.9, sign*6)]
        core = core.cut(cq.Workplane('XY', origin=(0, 0, -1)).polyline(clip).close().extrude(5).val())
    for y in (-3, 0, 3):
        core = core.cut(cq.Solid.makeCylinder(.85, 5, (5, y, -1)))
    ideal = 300-3*2.1**2-9*math.pi*.85**2/2+108*math.pi-shaft_volume(D, ENTRY, EXIT)
    assert abs(core.Volume()-ideal) < .0001
    return core.clean()


def inspect(mesh):
    assert mesh.is_volume and mesh.body_count == 1 and mesh.is_winding_consistent
    assert np.allclose(mesh.bounds[:, 2], [0, L], atol=.0001)
    body = solid(mesh)
    results = []
    for z in SAMPLES:
        loop = min(body.slice(z).to_polygons(), key=lambda v: np.mean(np.linalg.norm(v, axis=1)))
        u = np.roll(loop, -1, axis=0)-loop
        t = np.clip(-np.sum(loop*u, axis=1)/np.maximum((u*u).sum(axis=1), 1e-20), 0, 1)
        dmin = 2*np.linalg.norm(loop+u*t[:, None], axis=1).min()
        dmax = 2*np.linalg.norm(loop, axis=1).max()
        expected = D+2*max(ENTRY-z, 0, z-L+EXIT)
        assert abs(dmin-expected) < .003 and abs(dmax-expected) < .003, (z, dmin, dmax)
        results.append([z, round(expected, 6), round(dmin, 6), round(dmax, 6)])
    return results


def write(dest, name, part, manifold=None, **metadata):
    step = dest/'STEP'/(name+'.step')
    stl = dest/'STL'/(name+'.stl')
    assert part.isValid() and len(part.Solids()) == 1
    cq.exporters.export(part, str(step))
    read = cq.importers.importStep(str(step)).val()
    assert read.isValid() and len(read.Solids()) == 1 and abs(read.Volume()-part.Volume()) < .001
    if manifold is None:
        part.exportStl(str(stl), tolerance=.001, angularTolerance=.065, relative=False)
    else:
        src = manifold.to_mesh64()
        tm.Trimesh(np.array(src.vert_properties[:, :3]), np.array(src.tri_verts)).export(stl)
    mesh = tm.load_mesh(stl)
    if not (mesh.is_volume and mesh.body_count == 1):
        mesh.update_faces(mesh.unique_faces() & mesh.nondegenerate_faces(height=0))
        mesh.remove_unreferenced_vertices()
        mesh.export(stl)
        mesh = tm.load_mesh(stl)
    assert abs(mesh.volume-read.Volume()) < .004*read.Volume()
    data = dict(bore_mm=D, step_mm3=read.Volume(), stl_mm3=float(mesh.volume),
                connected_closed=True, z_expected_min_max_diameter_mm=inspect(mesh), **metadata)
    print(name, round(mesh.volume, 4), 'OK', flush=True)
    return data


def build(old, dest):
    for k in ['STL', 'STEP', 'Checks']:
        (dest/k).mkdir(parents=True, exist_ok=True)
    results = {}
    tool, negative = cut_profile()
    expected = shaft_volume(D, ENTRY, EXIT) - shaft_volume(2.05, .25, .15)
    for code, clipcode in PAIRS.items():
        ref, = (old/'STEP').glob('C8_N3_'+code+'_*.step')
        orig = cq.importers.importStep(str(ref)).val()
        mesh = solid(tm.load_mesh(old/'STL'/(ref.stem+'.stl')))
        part = orig.cut(tool).clean()
        delta = orig.Volume()-part.Volume()
        new = (mesh-negative).simplify(1.e-6)
        extra = abs((new-mesh).volume())
        assert abs(delta-expected) < .001 and extra < .0001
        label = 'C9_N8_'+ref.stem[6:]
        results[label] = write(dest, label, part, new, source=ref.name,
                               source_sha256=hashlib.sha256(ref.read_bytes()).hexdigest(),
                               removed_mm3=delta, added_mm3_stl=extra)
        corner = (-18.4, -5.8 if clipcode in ['MN', 'HN'] else -36.2, -30)
        size = (36.8, 42, 60)
        exact = part.intersect(cq.Solid.makeBox(*size, corner)).clean()
        section = (new ^ md.Manifold.cube(size).translate(corner)).simplify(1.e-6)
        branch = 'C9_N8_'+clipcode+'_'+code+'_section'
        results[branch] = write(dest, branch, exact, section, source=label)
        if code == 'B06':
            name = 'C9_N8_Fit_2.30mm'
            results[name] = write(dest, name, coupon(part), source=label, corners=2, notches=3,
                                  original_coupon='C9-T01-06')
        (dest/'Checks'/'cad.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    build(Path(sys.argv[1])/'Reference', Path(sys.argv[2])/'Reference')
