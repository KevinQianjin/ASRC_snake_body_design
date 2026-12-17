"""Verify an unmodified full R3 download with Python 3, before recording measurements."""
import csv
import hashlib
import json
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def sha256(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def check():
    manifest = (ROOT / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    for line in manifest:
        expected, name = line.split("  ", 1)
        assert sha256(name) == expected, name

    plates = rows("Print_Queue.csv")
    positions = rows("Part_Index.csv")
    index = {r["Position"]: r for r in positions}
    assert len(index) == len(positions) == 57
    assert len(plates) == len({p["Plate"] for p in plates}) == 24
    assert {p["Project path"] for p in plates} == {
        p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.3mf")
    }
    for p in plates:
        label = p["Plate"]
        saved = ROOT / "06_Validation" / "Slices" / (label + ".json")
        info = json.loads(saved.read_text(encoding="utf-8"))
        assert label == info["label"] and info["project"] == p["Project path"], label
        assert sha256(info["project"]) == info["sha256"], label
        with zipfile.ZipFile(ROOT / info["project"]) as project:
            assert project.testzip() is None, label
            config = ElementTree.fromstring(project.read("Metadata/model_settings.config"))
            names = [obj.find('./metadata[@key="name"]').get("value")
                     for obj in config.findall("object")]
        assert sorted(names) == sorted(obj["name"] for obj in info["items"]), label
        assert len(names) == int(p["Count"]) == info["first_layer"], label
        assert not info["warnings"] and not info["support"], label
        assert float(p["Grams"]) == info["grams"] and p["Time"] == info["duration"], label
        for obj in info["items"]:
            entry = index.pop(obj["id"])
            assert entry["Plate"] == label and entry["Studio object"] == obj["name"], label
            assert entry["Part"] == obj["part"] and entry["STL"] == obj["file"], label
            assert (ROOT / "03_CAD" / "STL" / obj["file"]).is_file(), label
    assert not index

    solids = rows("06_Validation/Solid_checks.csv")
    assert len(solids) == 39 and all(
        r["is_volume"] == "True" and r["bodies"] == "1" for r in solids)
    steps = rows("06_Validation/STEP_checks.csv")
    assert len(steps) == 42 and all(r["status"] == "valid" for r in steps)
    fit = json.loads((ROOT / "06_Validation/Fit_sweep.json").read_text(encoding="utf-8"))
    assert len(fit) == 57 and sum(r["tested_pairs"] for r in fit) == 6978
    assert all(not r["hits"] and r["peak_mm3"] <= 0.0001 for r in fit)
    access = rows("06_Validation/Nut_space.csv")
    assert len(access) == 64 and sum(r["axial_volume_only"] == "STOP" for r in access) == 24
    side = rows("06_Validation/P31_path.csv")
    assert len(side) == 160 and all(r["result"] == "clear" for r in side)
    print(f"R3 verified {len(manifest)} checksums, 24 projects and 57 object IDs.")
    print("Recorded CAD and slice checks only. Instrument fit and safe loads remain open.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable verification.")
    check()
