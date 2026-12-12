"""Replay saved equilibrium inputs in a clean scratch directory. No new search or overwrites."""

from pathlib import Path
import os, subprocess, sys, tempfile, argparse, shutil, json

B = Path(__file__).resolve().parent
A = B.parent / "wing_oval_20261212"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=["selected", "first", "grouped", "all"], default="selected")
    parser.add_argument(
        "--geometry-only",
        action="store_true",
        help="Reuse archived equilibrium values, recompute sweeps and optical tests.",
    )
    parser.add_argument(
        "--half", action="store_true", help="Re-solve the selected schedule at all active half steps."
    )
    parser.add_argument(
        "--rank-only",
        action="store_true",
        help="Re-rank the archived row partitions and exterior setup orders.",
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="asrc-bay-") as work:
        J = Path(work)
        os.environ["J"] = work
        os.environ["L"] = work
        (J / "cache").mkdir()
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
        sys.path.insert(0, str(B))
        import audit
        from audit_caps import compile_plan
        import numpy as np
        from bay import read, read_gz, save

        base = B / "results"
        if args.rank_only:
            import csv

            source = base / "search"
            for key in ("profiles", "trees", "holds"):
                shutil.copytree(source / "inputs" / key, J / key)
                shutil.copytree(source / key, J / key, dirs_exist_ok=True)
            for key in ("reroute", "stages"):
                shutil.copytree(source / key, J / key)
            from choose import examine

            ranked = examine(write=False)
            with (base / "candidates.csv").open() as fp:
                table = list(csv.DictReader(fp))
            assert len(table) == len(ranked) == 14
            all_ids = sorted(t["id"] for t in read(A / "results/bay/targets.json"))
            for r, t in zip(ranked, table):
                assert r["signature"] == t["signature"] and r["passes"] == int(t["passes"])
                assert sorted(p["id"] for job in r["jobs"] for p in job["path"] if "id" in p) == all_ids
                for key in ("nominal_s", "load_and_exit_s", "moves_s", "dwell_s", "exterior_scenario_s"):
                    assert abs(r[key] - float(t[key])) < 1.0e-6
            assert [x["name"] for x in ranked[0]["jobs"]] == [
                x["name"] for x in read(base / "sweeps.json")
            ]
            print("Matched all 14 schedule scores and the selected exterior order.")
            return
        audit.STATE_PATH = base / "states"
        sys.argv.append("--use-cache")
        for k in ["selected", "first", "grouped"] if args.variant == "all" else [args.variant]:
            src = base if k == "selected" else base / k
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
            compile_plan(out)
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
            assert abs(expected["duration_s"] - actual["duration_s"]) < 1.0e-6
            print("Reproduced", k)
            if args.half and k == "selected":
                from midpoint import run as half_step

                half_step(out)
                import csv

                def records(f):
                    with f.open() as stream:
                        return list(csv.DictReader(stream))

                a = records(src / "midpoints.csv")
                b = records(out / "midpoints.csv")
                assert len(a) == len(b)
                for x, y in zip(a, b):
                    for key in ["run", "source", "state_from", "pass_all", "left_rc", "right_rc"]:
                        assert x[key] == y[key]
                    for key in ["max_N", "min_N", "M5_deg", "M6_deg", "max_delta_mm"]:
                        np.testing.assert_allclose(
                            float(x[key]), float(y[key]), atol=1.0e-6, rtol=1.0e-5
                        )
                print("Matched equilibrium midpoints", len(b))


if __name__ == "__main__":
    main()
