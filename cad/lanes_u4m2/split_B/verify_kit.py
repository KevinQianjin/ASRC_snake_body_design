"""Audit the archived Suzhou workshop kit, independent of historical release/ trials."""

import argparse
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import lib3mf
import numpy as np
import trimesh as tm

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2] / "Physical Test Suzhou" / "Archive" / "2026-12-14_prior"


def audit(root):
    records = root / "05_Records"

    def get(name):
        return json.loads((records / (name + ".json")).read_bytes())

    def rows(name):
        with (records / name).open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))

    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    assert __debug__, "The audit requires assertions"
    beds = get("beds")
    slices = get("slice")
    parts = {part["id"]: part for part in get("parts").values()}
    lookup = rows("Plate_index_EN.csv")
    index = {row["Position"]: row for row in lookup}
    assert len(parts) == 39 and len(lookup) == len(index) == 124
    assert (
        set(beds) == set(slices) == {f"P{i:02}" for i in range(1, 12)} | {"T01", "T08"}
    )
    active = {
        p for d in ["01_Plates", "03_Trials/Plates"] for p in (root / d).glob("*.3mf")
    }
    assert active == {root / row["3MF"] for row in lookup}
    assert {
        p
        for d in ["02_STL", "03_Trials/STL", "04_HOLD"]
        for p in (root / d).glob("*.stl")
    } == {root / v["relative_path"] for v in parts.values()}
    meshes = {}
    held = 0
    for k, part in parts.items():
        p = root / part["relative_path"]
        assert digest(p) == part["sha256"], p
        mesh = tm.load_mesh(p)
        assert (
            mesh.is_volume and mesh.is_watertight and mesh.body_count == part["solids"]
        ), k
        if p.parent.name == "04_HOLD":
            held += mesh.body_count
        meshes[k] = mesh
    assert held == 30
    all_ids = set()
    wrapper = lib3mf.get_wrapper()
    for code, bed in beds.items():
        info = slices[code]
        assert (
            info["positions"] == info["at_first"] == len(bed["items"])
            and info["unmapped"] == 0
        )
        assert bool(info["warnings"]) == (code == "P11")
        p = root / index[code + "-01"]["3MF"]
        assert p.name == bed["filename"] and digest(p) == bed["sha256"]
        model = wrapper.CreateModel()
        reader = model.QueryReader("3mf")
        reader.SetStrictModeActive(True)
        reader.ReadFromFile(str(p))
        assert (
            model.GetUnit() == lib3mf.ModelUnit.MilliMeter
            and not reader.GetWarningCount()
        )
        build = model.GetBuildItems()
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            xml = z.read("3D/3dmodel.model")
        objects = xml.split(b"<object id=")[1:]
        transforms = re.findall(rb'<item [^>]*transform="([^"]+)"', xml)
        for row, block, transform in zip(
            bed["items"], objects, transforms, strict=True
        ):
            sid = row["id"]
            k = row["part"]
            item = index[sid]
            assert sid not in all_ids and code == item["Plate"] and item["Part"] == k
            assert root / item["3MF"] == p and item["STL"] == parts[k]["relative_path"]
            assert (root / item["Map"]).is_file() and Path(item["STL"]).name == row[
                "file"
            ]
            all_ids.add(sid)
            assert build.MoveNext()
            obj = model.GetMeshObjectByID(build.GetCurrent().GetObjectResourceID())
            assert (
                obj.GetName() == sid + "_" + Path(row["file"]).stem
                and obj.IsManifoldAndOriented()
            )
            assert np.allclose(
                np.fromstring(transform, sep=" ").reshape(4, 3).T,
                np.array(row["transform"])[:3],
                rtol=0,
                atol=1e-7,
            )
            v = block.split(b"<vertices>")[1].split(b"</vertices>")[0]
            f = block.split(b"<triangles>")[1].split(b"</triangles>")[0]
            vs = np.fromstring(
                re.sub(rb"[^0-9eE.+-]+", b" ", v.replace(b"vertex", b"")).strip(),
                sep=" ",
                dtype=np.float32,
            ).reshape(-1, 3)
            fs = np.fromstring(
                re.sub(rb"[^0-9]+", b" ", re.sub(rb"v[123]=", b"", f)).strip(),
                sep=" ",
                dtype=np.int64,
            ).reshape(-1, 3)
            assert np.array_equal(
                vs, meshes[k].vertices.astype(np.float32)
            ) and np.array_equal(fs, meshes[k].faces), sid
            lo, hi = np.array(row["bounds_mm"])
            assert np.all(lo >= -1e-4) and np.all(hi <= 180) and abs(lo[2]) < 1e-4
        assert not build.MoveNext()
    assert set(index) == all_ids
    assemblies = get("assembly")
    for option, variant, counts in [
        ("A", ["P04"], (10, 68, 78)),
        ("B", ["T01", "T08"], (11, 76, 90)),
    ]:
        batch = rows("Queue_" + option + "_EN.csv")
        queue = [q["Plate"] for q in batch]
        assert queue == [
            "P01",
            "P02",
            *variant,
            "P03",
            "P05",
            "P06",
            "P07",
            "P08",
            "P09",
            "P10",
        ]
        modules = ["U1_M2" if option == "B" else "U1", "U2", "U3", "U4", "M5", "M6"]
        positions = Counter(
            (a["position"], a["part"]) for m in modules for a in assemblies[m]
        )
        printed = Counter(
            (r["id"], r["part"])
            for c in queue
            if c not in {"P01", "T01", "P10"}
            for r in beds[c]["items"]
        )
        assert printed == positions
        for n, q in enumerate(batch, 1):
            c = q["Plate"]
            assert int(q["Order"]) == n and int(q["Pieces"]) == len(beds[c]["items"])
            assert q["Open this 3MF once"] == index[c + "-01"]["3MF"]
        assert (
            len(queue),
            positions.total(),
            sum(int(q["Pieces"]) for q in batch),
        ) == counts
    for u, assignment in assemblies.items():
        for view in ["assembled", "exploded"]:
            name = "T08_M2" if u == "U1_M2" else u
            obj = tm.load_scene(root / "06_CAD/Models" / (name + "_" + view + ".glb"))
            assert len(obj.geometry) == len(assignment) + (20 if u == "U1_M2" else 0)
            for r in assignment:
                key = r["position"] + ("" if u == "U1_M2" else "_" + r["part"])
                assert key in obj.geometry, key
            if view == "assembled":
                assert abs(obj.extents[1] - 0.096) < 1e-5
    steps = get("M2/step_check")
    for i in range(1, 5):
        assert (
            digest(root / f"06_CAD/NiTi/U_leaf_spring_{i:02}.step")
            == steps[f"leaf{i:02}"]["sha256"]
        )
    screen = get("M2/screen")
    assert screen["hardware_access_before_ropes"]["above_threshold"] == 0
    assert screen["blocked_route_after_threading"]["above_threshold"] > 0
    print(
        "PASS: 13 plates, 124 positions, 39 STL masters, both print queues, 14 GLBs and four spring hashes."
    )
    print(
        "Hold P11 and six guide sets. Fit the T08 retainers before threading the ropes."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kit", nargs="?", type=Path, default=KIT)
    audit(p.parse_args().kit)
