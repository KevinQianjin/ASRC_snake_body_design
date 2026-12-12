"""Replay saved equilibrium inputs in a clean scratch directory. No new search or overwrites."""

from pathlib import Path
import os, subprocess, sys, tempfile, argparse, shutil, json

A = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=["active", "mixed", "balanced", "all"], default="balanced")
    parser.add_argument(
        "--geometry-only",
        action="store_true",
        help="Reuse archived equilibrium values, recompute sweeps and optical tests.",
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="asrc-bay-") as work:
        J = Path(work)
        os.environ["J"] = work
        os.environ["ASRC_FREE_M6"] = "1"
        for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ[k] = "1"
        sys.path[:0] = [
            str(A.parent / f)
            for f in [
                "wing_tension_20261212",
                "wing_corridors_20261212",
                "wing_steering_20261212",
                "wing_access_20261211",
                "wing_three_port_20261202",
            ]
        ]
        sys.path.insert(0, str(A))
        subprocess.run(
            [
                "g++",
                "-O3",
                "-std=c++17",
                "-fPIC",
                "-shared",
                str(A / "swept.cpp"),
                "-o",
                str(J / "swept.so"),
            ],
            check=True,
        )
        import audit
        import numpy as np
        from bay import read, read_gz, save

        base = A / "results"
        audit.STATE_PATH = base / "states"
        sys.argv.append("--use-cache")
        for k in ["active", "mixed", "balanced"] if args.variant == "all" else [args.variant]:
            src = base if k == "active" else base / k
            out = J / k
            out.mkdir()
            shutil.copyfile(src / "sweeps.json", out / "sweeps.json")
            shutil.copyfile(base / "fixed_base.json", out / "fixed_base.json")
            audit.OUT = out
            if args.geometry_only:
                (J / "audited").mkdir(exist_ok=True)
                for run in read_gz(src / "mission.json.gz").values():
                    key = run["result"]["source"]
                    path = base / "states" / (key + ".npz")
                    states = {}
                    for e in run["stages"]:
                        for slot in ("a", "b"):
                            item = e[slot]
                            states[item["state_ix"]] = {
                                v: item[v]
                                for v in [
                                    "commands_mm",
                                    "tensions_N",
                                    "bend_deg",
                                    "residual_Nm",
                                    "self_gap_mm",
                                    "tangent",
                                ]
                            }
                    assert sorted(states) == list(range(len(states)))
                    save(
                        J / "audited" / (key + ".json"),
                        dict(hash=audit.digest(path), values=[states[ix] for ix in sorted(states)]),
                    )
            audit.compile_plan()
            expected = read(src / "metrics.json")
            actual = read(out / "metrics.json")
            for key in [
                "unique_acquisitions",
                "by_area",
                "entries",
                "swept_edges",
                "recorded_frames",
                "source_hashes",
                "step_hash",
            ]:
                assert expected[key] == actual[key]
            for section in ["minimums", "maximums"]:
                for v, x in expected[section].items():
                    np.testing.assert_allclose(actual[section][v], x, rtol=1e-5, atol=1e-8)
            print("Reproduced", k)


if __name__ == "__main__":
    main()
