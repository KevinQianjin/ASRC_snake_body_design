"""Select shorter passes under a 38 degree M6 comparison screen, then replay the whole schedule."""

import audit
from audit import OUT, read, save


def build():
    from pathlib import Path
    import shutil

    folder = OUT / "balanced"
    folder.mkdir(exist_ok=True)
    first = read(OUT / "sweeps.json")
    other = read(OUT / "mixed" / "sweeps.json")
    import csv

    details = []
    for src in [OUT, OUT / "mixed"]:
        with (src / "passes.csv").open() as f:
            details.append(list(csv.DictReader(f)))
    picked = []
    for i, (x, y) in enumerate(zip(first, other)):
        members = lambda r: sorted(station["id"] for station in r["path"] if "id" in station)
        assert members(x) == members(y)
        options = [
            (float(rows[i]["duration_s"]), h)
            for h, rows in enumerate(details)
            if float(rows[i]["max_M6_deg"]) <= 38.0
        ]
        picked.append([x, y][min(options)[1]])
    save(folder / "sweeps.json", picked)
    audit.OUT = folder
    audit.STATE_PATH = OUT / "states"
    audit.compile_plan()


if __name__ == "__main__":
    build()
