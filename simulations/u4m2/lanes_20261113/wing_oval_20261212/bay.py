"""Rigid registration of three source panels plus an explicit simulation enclosure."""

import hashlib, json, os
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon, box
import trimesh
from common import J, Wing
from port_study import read_gz, save
from aperture_motion import Gate
from aim_windows import Probe

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
RAW = J / "prev/inputs/native-rim-cad"
DEST = OUT / "bay"
BASE = "17bffd992778b813bc5512098c68aeeea28f11ea"


def read(p):
    return json.loads(Path(p).read_text())


def rigid_mark(original, R, d):
    q = dict(original)
    q["normal_world"] = (R @ original["normal_world"]).tolist()
    q["center_mm"] = (R @ original["center_mm"] + d).tolist()
    outline = np.asarray(original["outline_mm"]) @ R.T + d
    q["outline_mm"] = outline.tolist()
    q["world_lo_mm"] = outline.min(axis=0).tolist()
    q["world_hi_mm"] = outline.max(axis=0).tolist()
    q["inner_rims"] = [rigid_mark(e, R, d) for e in original.get("inner_rims", [])]
    return q


def gate(w):
    # Construct the gate in local coordinates so a horizontal opening does
    # not require the projection of world vertical into its own plane.
    Q = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    marker = rigid_mark(w.evidence["aperture"], Q, np.zeros(3))
    a = Gate(w, Probe(24.0, 32.0), marker)
    a.label = "oval"
    for r in (a, *a.inner_rims):
        r.basis = Q.T @ r.basis
        r.normal = Q.T @ r.normal
        np.testing.assert_allclose(r.normal, [0.0, -1.0, 0.0], atol=1e-10)
    np.testing.assert_allclose([r.x for r in (a, *a.inner_rims)], [0.0, -5.0, -10.0], atol=1e-6)
    return a


def scene():
    w = Wing(DEST)
    return w, {"oval": gate(w)}, {q["id"]: q for q in w.records}


def rectangle(bounds):
    a, b = np.asarray(bounds)
    s = trimesh.creation.box(extents=b - a)
    s.apply_translation((a + b) / 2)
    return s


def fill(wire, level, height):
    # Extrude upward in world Y.
    prism = trimesh.creation.extrude_polygon(wire, height, engine="earcut")
    prism.apply_transform(
        np.array([[1, 0, 0, 0], [0, 0, -1, level + height], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    )
    assert prism.is_volume
    return prism


def build():
    DEST.mkdir(parents=True, exist_ok=True)
    m = read(RAW / "source_evidence.json")
    assert m["source_native_solids"] == 3 and m["total_targets"] == 168
    assert (
        m["inspected_assembly_sha256"]
        == "3b0527310f8b2b59a82e15ebe614c2b98c4709e98875aba43884eab9177f6d46"
    )
    raw = dict(np.load(RAW / "scene.npz"))
    targets = read(RAW / "targets.json")
    verts = raw["vertices"]
    # Original X intervals are disjoint. Also check the face and owner maps.
    layer = np.where(verts[:, 0] > 114.0, 0, np.where(verts[:, 0] < -39.0, 1, 2))
    fl = layer[raw["faces"]]
    assert (fl == fl[:, 0:1]).all()
    counts = [40138, 13716, 13924]
    np.testing.assert_array_equal(np.bincount(fl[:, 0]), counts)
    assert np.array_equal(fl[:, 0], np.repeat(np.arange(3), counts))
    v = verts.copy()
    Q = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
    r = Q @ np.array(targets[0]["world_rotation"]).T
    d = np.array([0.0, 5.0, 0.0]) - r @ targets[0]["world_translation"]
    initial = verts @ r.T + d
    floor = initial[(layer == 0) & (initial[:, 1] < 0.0001)][:, [0, 2]]
    poly = floor[ConvexHull(floor).vertices]
    assert poly.shape == (4, 2)
    x0, z0 = poly.min(axis=0)
    x1, z1 = poly.max(axis=0)
    xc, zc = (x0 + x1) / 2, (z0 + z1) / 2
    y1 = initial[:, 1].max()
    np.testing.assert_allclose(y1, 285.0, atol=1e-5)
    fixes = []
    panels = []
    for i in range(3):
        src = initial[layer == i]
        C = r.copy()
        delta = np.zeros(3)
        if i == 1:
            # Align the 550 mm edges of the opposite rectangular skin to Z.
            C = Q @ np.array(targets[80]["world_rotation"]).T
        p = verts[layer == i] @ C.T + d
        ctr = (p.min(axis=0) + p.max(axis=0)) * 0.5
        if i == 1:
            delta[[0, 2]] = [xc - ctr[0], zc - ctr[2]]
        if i == 2:
            delta[[0, 2]] = [xc - ctr[0], z0 - p[:, 2].min()]
        b = d + delta
        v[layer == i] = p + delta
        fixed = v[layer == i]
        np.testing.assert_allclose(C @ C.T, np.eye(3), atol=1e-10)
        assert abs(np.linalg.det(C) - 1.0) < 1e-10
        np.testing.assert_allclose((fixed - b) @ C, verts[layer == i], rtol=0, atol=1e-8)
        bounds = np.stack([fixed.min(axis=0), fixed.max(axis=0)])
        rawctr = (src.max(axis=0) + src.min(axis=0)) * 0.5
        assert abs(bounds[:, 0].mean() - xc) < 0.0002
        fixes.append((C, b))
        panels.append(
            dict(
                area=i + 1,
                faces=counts[i],
                R=C.tolist(),
                offset_mm=b.tolist(),
                bounds_mm=bounds.tolist(),
                initial_center_mm=rawctr.tolist(),
                center_shift_mm=(bounds.mean(axis=0) - rawctr).tolist(),
                adjustment_deg=float(
                    np.degrees(np.arccos(np.clip((np.trace(C @ r.T) - 1) / 2, -1.0, 1.0)))
                ),
            )
        )
    assert abs(panels[2]["bounds_mm"][0][2] - z0) < 1e-7
    assert (
        panels[0]["bounds_mm"][1][1]
        < panels[2]["bounds_mm"][0][1]
        < panels[2]["bounds_mm"][1][1]
        < panels[1]["bounds_mm"][0][1]
    )
    # True geometry on the bottom, top and one end. The remaining walls and
    # edge fills describe an inert single bay. The end wall backs both holes.
    width = 5.0
    s = width
    fillers = {
        "left": rectangle([[x0 - s, 0, z0], [x0, y1, z1]]),
        "right": rectangle([[x1, 0, z0], [x1 + s, y1, z1]]),
        "near_backing": rectangle([[x0 - s, 0, z0 - s], [x1 + s, y1, z0]]),
        "far": rectangle([[x0 - s, 0, z1], [x1 + s, y1, z1 + s]]),
    }
    plane = box(x0, z0, x1, z1)
    bottom = Polygon(poly)
    top = box(xc - 167.5, zc - 275.0, xc + 167.5, zc + 275.0)
    np.testing.assert_allclose(
        v[layer == 1].ptp(axis=0) if hasattr(v, "ptp") else np.ptp(v[layer == 1], axis=0),
        [335, 69, 550],
        atol=1e-5,
    )
    assert plane.covers(top)
    for ix, part in enumerate(plane.difference(bottom).geoms):
        if part.area > 1e-5:
            fillers[f"lower_trim_{ix}"] = fill(part, 0, s)
    fillers["upper_frame"] = fill(plane.difference(top), y1 - s, s)
    assert (
        abs(
            sum(s.volume for k, s in fillers.items() if k.startswith("lower_trim")) / width
            + bottom.area
            - plane.area
        )
        < 1e-4
    )
    verts_out = [v]
    faces_out = [raw["faces"]]
    ids = [raw["part_ids"]]
    nverts = len(v)
    components = []
    for name, obj in fillers.items():
        assert obj.is_volume
        verts_out.append(obj.vertices)
        faces_out.append(obj.faces + nverts)
        ids.append(np.full(len(obj.faces), -1))
        components.append(dict(name=name, faces=len(obj.faces), volume_mm3=obj.volume))
        nverts += len(obj.vertices)
    for i, t in enumerate(targets):
        region = t["area"] - 1
        assert t["owner"] == i
        ix = slice(5 * i, 5 * i + 5)
        assert (raw["part_ids"][raw["sources"][ix]] == i).all()
        assert (fl[raw["sources"][ix], 0] == region).all()
        C, b = fixes[region]
        for k in ("normal", "world_rotation"):
            t[k] = (C @ t[k]).tolist()
        for k in ("center_mm", "world_translation"):
            t[k] = (C @ t[k] + b).tolist()
        raw["centers"][ix] = raw["centers"][ix] @ C.T + b
        raw["normals"][ix] = raw["normals"][ix] @ C.T
    raw.update(vertices=np.vstack(verts_out), faces=np.vstack(faces_out), part_ids=np.concatenate(ids))
    np.savez_compressed(DEST / "scene.npz", **raw)
    save(DEST / "targets.json", targets)
    m["aperture"] = rigid_mark(m["aperture"], r, d)
    m.update(
        datum="Y up. Outer lower skin at Y=0. Sole access through the downward facing Area 1 oval.",
        complete_registered_cavity=False,
        closed_simulation_bay_except_oval=True,
        source_revision=BASE,
        source_triangle_count=m["triangle_count"],
        triangle_count=len(raw["faces"]),
        panels=panels,
        gravity_m_s2=[0.0, -9.81, 0.0],
        single_access="oval",
        width_depth_height_mm=[x1 - x0, z1 - z0, y1],
        envelope_xz_mm=[x0, z0, x1, z1],
        floor_outline_xz_mm=poly.tolist(),
        simulation_only_fills=components,
        assumed_closure_thickness_mm=width,
        center_xz_mm=[xc, zc],
        mesh_sha256=hashlib.sha256((DEST / "scene.npz").read_bytes()).hexdigest(),
    )
    save(DEST / "source_evidence.json", m)
    small = read(HERE.parent / "wing_three_port_20261202/results/side_ports.json")
    save(DEST / "excluded_circles.json", {k: rigid_mark(q, *fixes[2]) for k, q in small.items()})
    save(OUT / "registration.json", {k: v for k, v in m.items() if k != "aperture"})
    print("Centers moved", [(np.round(e["center_shift_mm"], 4), e["adjustment_deg"]) for e in panels])
    print("Envelope", m["width_depth_height_mm"], len(raw["faces"]), "faces")
    print("Aperture", m["aperture"]["center_mm"])
    w, g, t = scene()
    print("Opening", [(s.x, len(s.planes)) for s in (g["oval"], *g["oval"].inner_rims)])


if __name__ == "__main__":
    build()
