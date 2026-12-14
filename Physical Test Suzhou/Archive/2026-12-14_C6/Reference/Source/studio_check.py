"""Generate and independently re-slice Bambu projects using the checked PA12 trial settings."""

import json, os, re, hashlib, subprocess
from pathlib import Path
from zipfile import ZipFile
import numpy as np

out = Path(os.environ["F"]).resolve()
studio = os.environ["BAMBU_STUDIO"]
base = Path(os.environ["G"]) / "Physical Test Suzhou/08_PA12"
config = ZipFile(base / "Projects/02-C6-C01.3mf").read(
    "Metadata/project_settings.config"
)
projects = out / "Projects"
projects.mkdir(exist_ok=True)
raw = Path("studio").resolve()
beds = json.loads((out / "Checks/plates.json").read_text())
summary = {}
for code, bed in beds.items():
    name = bed["filename"]
    folder = raw / code
    folder.mkdir(exist_ok=True, parents=True)
    job = projects / name
    if not job.exists():
        with open(folder / "export.log", "w") as log:
            subprocess.run(
                [
                    studio,
                    "--arrange",
                    "0",
                    "--orient",
                    "0",
                    "--export-3mf",
                    name,
                    "--outputdir",
                    str(folder),
                    str(out / "Plates" / name),
                ],
                stdout=log,
                stderr=log,
                check=True,
                timeout=120,
            )
        with ZipFile(folder / name) as z, ZipFile(job, "w", 8) as new:
            assert "Metadata/project_settings.config" in z.namelist()
            for n in z.namelist():
                content = (
                    config if n == "Metadata/project_settings.config" else z.read(n)
                )
                assert str(base.parent.parent).encode() not in content and ".gcode" not in n.lower()
                new.writestr(n, content)
    if not (folder / "plate_1.gcode").is_file():
        with open(folder / "slice.log", "w") as log:
            subprocess.run(
                [studio, "--slice", "0", "--outputdir", str(folder), str(job)],
                stdout=log,
                stderr=log,
                check=True,
                timeout=300,
            )
    data = json.loads((folder / "result.json").read_text())
    assert not data["return_code"]
    (plate,) = data["sliced_plates"]
    objs = sorted(plate["objects"], key=lambda x: x["name"])
    delta = []
    for item, ref in zip(objs, bed["items"], strict=True):
        assert item["name"].startswith(ref["id"] + "_")
        box = item["bbox"]
        a = np.array([box[k] for k in "xyz"])
        b = a + np.array([box[k] for k in ["width", "depth", "height"]])
        delta.append(float(abs(np.array([a, b]) - ref["bounds_mm"]).max()))
    assert max(delta) < 0.0001, (code, max(delta))
    g = (folder / "plate_1.gcode").read_text()
    assert "BambuStudio 02.08.02.61" in g and "M109 S280" in g and "M190 S80" in g
    l = g.split("; CHANGE_LAYER")[1:]
    first = set(re.findall(r"; OBJECT_ID: (\d+)", l[0]))
    assert len(first) == len(objs) and not "FEATURE: Support" in g
    time = re.search("total estimated time: (.+)", g)[1]
    seconds = sum(
        int(count) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[k]
        for count, k in re.findall(r"(\d+)([dhms])", time)
    )
    result = dict(
        objects=len(objs),
        first_layer=len(first),
        layers=len(l),
        max_bbox_error_mm=max(delta),
        estimated_g=float(re.search(r"total filament weight \[g\] : (.+)", g)[1]),
        estimated_s=seconds,
        duration=time,
        warning=plate["warning_message"],
        supports=False,
        sha256=hashlib.sha256(job.read_bytes()).hexdigest(),
    )
    summary[code] = result
    print(code, result, flush=True)
    (out / "Checks/studio.json").write_text(json.dumps(summary, indent=2) + "\n")
