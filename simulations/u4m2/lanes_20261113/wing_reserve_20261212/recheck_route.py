"""Verify archived selections or re-evaluate loaded sensor and exterior paths from scratch."""

from pathlib import Path
from tempfile import TemporaryDirectory
import os, sys, shutil, subprocess, argparse, csv, json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
BASE = ROOT.parent / "wing_oval_20261212"


def setup(work):
    for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[k] = "1"
    os.environ.update(J=str(work), L=str(work), ASRC_FREE_M6="1")
    (work / "cache").mkdir()
    sys.path[:0] = [str(ROOT)] + [
        str(ROOT.parent / (n + "_20261212"))
        for n in [
            "wing_limits",
            "wing_oval",
            "wing_tension",
            "wing_corridors",
            "wing_steering",
            "wing_access",
            "wing_three_port",
        ]
    ]
    subprocess.run(
        [
            "g++",
            "-O3",
            "-fPIC",
            "-shared",
            "-std=c++17",
            str(BASE / "swept.cpp"),
            "-o",
            str(work / "swept.so"),
        ],
        check=True,
    )


def check_rank():
    from rank import read, groups_for, score, alternatives

    folder = OUT / "selection"
    bank = read(folder / "bank.json")
    groups = groups_for(bank)
    assert len(bank) == 163 and len(groups) == 12
    rows = alternatives(bank, score(bank, folder / "profiles"), weights=(0.0,))
    jobs = read(OUT / "in_pass/sweeps.json")
    with (folder / "rank.csv").open() as f:
        record = next(csv.DictReader(f))
    assert abs(rows[0]["total_s"] - float(record["total_s"])) < 1.0e-6
    assert abs(rows[0]["passes_s"] - read(OUT / "metrics.json")["scan_s"]) < 1.0e-6
    expected = [bank[i]["name"] for i in map(int, rows[0]["indices"].split())]
    assert [j["name"] for j in jobs] in (expected, list(reversed(expected)))
    print(
        "Reproduced the time-only selection from",
        len(bank),
        "variants in",
        len(groups),
        "families.",
        rows[0]["total_s"],
    )


def check_trajectory(work):
    from original_sweep import rerun
    from subdivide import verify_run
    from change_check import validate, LIMITS
    from timeline import compose, read, table

    src = OUT / "in_pass"
    scratch = work / "check"
    scratch.mkdir()
    shutil.copytree(src / "states", scratch / "states")
    shutil.copytree(src / "exterior", scratch / "exterior")
    rerun(src, scratch)
    assert (
        read(src / "metrics.json")["source_hashes"]
        == read(scratch / "metrics.json")["source_hashes"]
    )
    verify_run(scratch, n=4, caps=LIMITS)
    validate(scratch, 4)
    final = work / "joined"
    compose(scratch, final)
    for k in [
        "duration_s",
        "unique_acquisitions",
        "entries",
        "swept_edges",
        "interior_quarter_checks",
        "exterior_quarter_checks",
    ]:
        assert (
            abs(read(final / "metrics.json")[k] - read(OUT / "metrics.json")[k])
            < 1.0e-6
        )
    a, b = table(final / "captures.csv"), table(OUT / "captures.csv")
    assert [r["id"] for r in a] == [r["id"] for r in b]
    for q, t in zip(a, b):
        for field in ["elapsed_capture_s", "standoff_min_mm", "standoff_max_mm"]:
            assert abs(float(q[field]) - float(t[field])) < 1.0e-5
    print("Rechecked the 168 exposures and all transfers. Saved inputs are unchanged.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--full",
        action="store_true",
        help="Also rerun the CAD, optical and equilibrium checks.",
    )
    args = parser.parse_args()
    with TemporaryDirectory(prefix="asrc-check-") as path:
        work = Path(path)
        setup(work)
        check_rank()
        if args.full:
            check_trajectory(work)
