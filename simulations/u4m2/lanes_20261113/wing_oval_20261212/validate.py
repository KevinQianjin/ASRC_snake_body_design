"""Check the exported schedules and continuous support travel outside the motion solver."""

from pathlib import Path
import csv, gzip, hashlib, json
import numpy as np
import re

BASE = Path(__file__).resolve().parent / "results"


def load(p):
    return (
        json.loads(gzip.decompress(p.read_bytes())) if p.suffix == ".gz" else json.loads(p.read_bytes())
    )


def csv_rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def follow(e):
    a, b = e["a"], e["b"]
    pa = np.array(a["support_mm"])
    pb = np.array(b["support_mm"])
    if not e["rigid"]:
        return np.vstack((pa, pb)), 0.0
    q, r = map(np.array, e["rigid"])
    # Enclose any continuous extrema by arc sagitta on a fine temporal grid.
    angle = r[3] - q[3]
    n = max(1, int(np.ceil(abs(angle) * 1000.0)))
    t = np.linspace(0.0, 1.0, n + 1)
    v = pa - q[:3]
    c, s = np.cos(angle * t), np.sin(angle * t)
    P = (
        np.stack([v[0] * c + v[2] * s, np.full_like(c, v[1]), -v[0] * s + v[2] * c], axis=1)
        + q[:3]
        + t[:, None] * (r - q)[:3]
    )
    assert np.linalg.norm(P[-1] - pb) < 1.0e-6
    return P, float(np.hypot(v[0], v[2]) * (1 - np.cos(0.5 * abs(angle) / n)))


def validate(folder):
    m = load(folder / "metrics.json")
    plan = load(folder / "sweeps.json")
    assert sha(folder / "sweeps.json") == m["step_hash"]
    for k, h in m["source_hashes"].items():
        assert sha(BASE / "states" / (k + ".npz")) == h
    events = csv_rows(folder / "captures.csv")
    commands = csv_rows(folder / "commands.csv")
    assert len(commands) == m["recorded_frames"] and len(plan) == 17
    assert len(events) == 168 and sorted(r["id"] for r in events) == sorted(
        t["id"] for t in load(BASE / "bay/targets.json")
    )
    runs = load(folder / "mission.json.gz")
    assert len(runs) == 17
    output = []
    all_keys = []
    elapsed = 0.0
    for label, run in runs.items():
        sequence = run["stages"]
        assert sequence[0]["start_s"] == 0 and sequence[-1]["end_s"] == run["duration_s"]
        for i, e in enumerate(sequence):
            if i:
                assert e["start_s"] == sequence[i - 1]["end_s"]
            assert min(e["gaps_mm"]) >= 5.0 and e["end_s"] > e["start_s"]
            for v in (e["a"], e["b"]):
                assert (
                    min(v["tensions_N"]) >= 2.5 and len(v["tensions_N"]) == len(v["commands_mm"]) == 12
                )
                assert v["residual_Nm"] <= 2.0e-7 and v["tangent"] > 1.0e-7
                F = np.asarray(v["head_frame"])
                assert abs(np.linalg.det(F) - 1.0) < 1.0e-7
        for stop in run["events"]:
            all_keys.append(stop["id"])
            phase = next(q for q in sequence if q["end_s"] == stop["capture_s"])
            assert phase["phase"] == "Heating and imaging" and phase["a"] == phase["b"]
            assert (
                phase["start_s"] == stop["heat_start_s"]
                and abs(phase["end_s"] - phase["start_s"] - 10.0) < 1.0e-8
            )
            assert abs(stop["elapsed_capture_s"] - elapsed - stop["capture_s"]) < 1.0e-7
        elapsed += run["duration_s"]
        parts, err = zip(*(follow(e) for e in sequence))
        pts = np.vstack(parts)
        pad = 2 * max(err)
        spans = np.ptp(pts, axis=0)
        assert pad < 0.001 and pts[:, 1].max() < -25.5
        output.append(
            dict(
                run=label,
                x_span_mm=spans[0],
                y_span_mm=spans[1],
                z_span_mm=spans[2],
                max_span_underestimate_mm=pad,
                travel_mm=np.linalg.norm(np.diff(pts, axis=0), axis=1).sum(),
            )
        )
    assert abs(elapsed - m["duration_s"]) < 1.0e-7 and all_keys == [e["id"] for e in events]
    with (folder / "fixture.csv").open("w", newline="") as f:
        table = csv.DictWriter(f, fieldnames=output[0].keys())
        table.writeheader()
        table.writerows(output)
    print(
        folder.name,
        "total support distance",
        round(sum(e["travel_mm"] for e in output), 2),
        "max spans",
        np.round(np.max([[q["x_span_mm"], q["y_span_mm"], q["z_span_mm"]] for q in output], axis=0), 3),
    )


if __name__ == "__main__":
    assert sha(BASE / "ASRC-single-oval-bay.step") == load(BASE / "cad_check.json")["sha256"]
    assert sha(BASE / "bay/scene.npz") == load(BASE / "registration.json")["mesh_sha256"]
    for d in (BASE, BASE / "mixed", BASE / "balanced"):
        validate(d)
    for row in load(BASE / "fixed_base.json"):
        receipt = load(next((BASE / "independent/receipts").glob(row["id"] + "*.json.gz")))[0]
        assert receipt["trace_sha256"] == row["trace_sha256"] and row["port"] == "oval"
        assert min(row["minimum_recorded_swept_gaps_mm"]) >= 5.0
    print("All ledger checks passed.")
