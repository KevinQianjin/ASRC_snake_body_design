"""Check the exported models against plate manifests and write a print index."""

import csv
import json
import re
import zipfile
from pathlib import Path

import lib3mf
import numpy as np

from assemblies import UNITS
from geometry import OUT, VARIANTS, hfile, plan
from plates import HOLD, IDS, STL, mesh, name


def read(f):
    return json.loads((OUT / f).read_text())


def check():
    partinfo = read("parts.json")
    plates = read("beds.json")
    assigned = read("assembly.json")
    report = read("fit.json")["variants"]
    slicing = read("slice.json")
    steps = read("step_check.json")
    assert set(report) == set(VARIANTS) and all(
        r["geometry_screen"] for r in report.values()
    )
    assert all(n == len(plan(v)) for v, n in steps.items() if v in VARIANTS)
    assert len(list((OUT / "STEP_reference").glob("*.step"))) == 16
    assert len(list((OUT / "Models").glob("*.glb"))) == 10
    assert len(partinfo) == 18 and len(list((OUT / "STL").glob("*.stl"))) == 18
    assert (
        set(plates) == set(slicing) and len(list((OUT / "Plates").glob("*.3mf"))) == 18
    )
    for k, item in partinfo.items():
        assert item["sha256"] == hfile(STL[IDS[k]]) and item["file"] == name(IDS[k])
    index = []
    pos = {
        row["position"]: (unit, row) for unit, rows in assigned.items() for row in rows
    }
    assert len(pos) == 78
    for code, bed in plates.items():
        path = OUT / "Plates" / bed["filename"]
        assert path.name.startswith(code + "_") and hfile(path) == bed["sha256"]
        info = slicing[code]
        assert (
            info["at_first"] == info["positions"] == len(bed["items"])
            and info["unmapped"] == 0
        )
        wrapper = lib3mf.get_wrapper()
        model = wrapper.CreateModel()
        reader = model.QueryReader("3mf")
        reader.SetStrictModeActive(True)
        reader.ReadFromFile(str(path))
        assert (
            model.GetUnit() == lib3mf.ModelUnit.MilliMeter
            and not reader.GetWarningCount()
        )
        items = model.GetBuildItems()
        with zipfile.ZipFile(path) as z:
            xml = z.read("3D/3dmodel.model")
        payloads = xml.split(b"<object id=")[1:]
        assert len(payloads) == len(bed["items"])
        for r, payload in zip(bed["items"], payloads):
            sid = r["id"]
            k = r["part"]
            assert items.MoveNext()
            bi = items.GetCurrent()
            obj = model.GetMeshObjectByID(bi.GetObjectResourceID())
            assert obj.IsManifoldAndOriented()
            assert obj.GetName() == sid + "_" + Path(name(k)).stem
            assert sid.startswith(code + "-") and name(k) == r["file"]
            xyz = np.fromstring(
                re.sub(
                    rb"[^0-9e+.\-]+",
                    b" ",
                    payload.split(b"<vertices>")[1]
                    .split(b"</vertices>")[0]
                    .replace(b"vertex", b"")
                    .replace(b"/>", b" "),
                )
                .strip()
                .decode(),
                sep=" ",
                dtype=np.float32,
            ).reshape(-1, 3)
            assert np.array_equal(xyz, mesh(k).vertices.astype(np.float32))
            tri = np.fromstring(
                re.sub(
                    rb"[^0-9]+",
                    b" ",
                    payload.split(b"<triangles>")[1]
                    .split(b"</triangles>")[0]
                    .replace(b"v1", b"")
                    .replace(b"v2", b"")
                    .replace(b"v3", b""),
                )
                .strip()
                .decode(),
                sep=" ",
                dtype=np.int64,
            ).reshape(-1, 3)
            assert np.array_equal(tri, mesh(k).faces)
            bb = bi.GetOutbox()
            assert np.allclose(
                [list(bb.MinCoordinate), list(bb.MaxCoordinate)],
                r["bounds_mm"],
                atol=5e-5,
            )
            unit, asgn = pos.get(sid, ("", {}))
            if unit:
                assert asgn["part"] == k and asgn["stl"] == r["file"]
            stl = str(STL[k].relative_to(OUT.parent, walk_up=True))
            index.append(
                [
                    sid,
                    code,
                    bed["filename"],
                    k,
                    name(k),
                    unit,
                    asgn.get("feature", ""),
                    asgn.get("slot_open_towards", ""),
                    *r["center_mm"],
                    stl,
                    " | ".join(info["warnings"]),
                ]
            )
        assert not items.MoveNext()
        print(code, len(bed["items"]), flush=True)
    assert len(index) == len({i[0] for i in index}) == 126
    assert sum(len(assigned[u]) for u in UNITS if u != "U1_Leaf02") == 68
    assert sum(mesh(k).body_count for row in HOLD.values() for k in row) == 30
    with (OUT / "position_index.csv").open("w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(
            [
                "Position",
                "Bed",
                "3MF",
                "Part ID",
                "Pack STL",
                "Module",
                "Placement",
                "Ring opens toward",
                "Bed X mm",
                "Bed Y mm",
                "STL source from split_B",
                "Generic warnings",
            ]
        )
        w.writerows(index)
    with (OUT / "checksums.sha256").open("w") as log:
        for f in sorted(OUT.rglob("*")):
            if f.is_file() and f.name != "checksums.sha256":
                log.write(hfile(f) + "  " + f.relative_to(OUT).as_posix() + "\n")


if __name__ == "__main__":
    check()
