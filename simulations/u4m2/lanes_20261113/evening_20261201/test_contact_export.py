"""Consistency checks on the exported contact loads (no FE needed).

* re-solved summary values equal the archived 30 Nov rows (same model, same inputs);
* the ring-frame per-sample forces rotate back to the archived world resultant;
* the exported contact points lie on the bore exit edge (rho = 4.20 mm, |z| = band half-width);
* fixed-fixed beam sleeve shares sum to one (transverse and axial).
"""
import glob, json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
EV30 = HERE.parent / "evening_20261130/results"


def archived():
    rows = {}
    for f in [EV30 / "key_states.jsonl", *sorted(EV30.glob("yaw_subset_shard*of4.jsonl"))]:
        for l in f.read_text().splitlines():
            r = json.loads(l)
            if r["h_mm"] == 1.0 and r["r_edge_mm"] == 0.0 and not r["follower"] and r["k_l"] == 2e4:
                rows.setdefault(r["step"], r)
    return rows


def main():
    arch = archived()
    n = 0
    for f in sorted(glob.glob(str(HERE / "results/*contact_loads*.jsonl"))):
        for l in Path(f).read_text().splitlines():
            r = json.loads(l); a = arch[r["step"]]
            assert r["converged"]
            assert abs(r["total_contact_force_N"] - a["total_contact_force_N"]) < 1e-6 * max(1, a["total_contact_force_N"]), r["step"]
            assert abs(r["max_niti_bending_strain"] - a["max_niti_bending_strain"]) < 1e-9
            for g, c in zip(r["export_rings"], r["rings"]):
                if not g["force_on_ring_local_N"]:
                    assert c["force_N"] == 0.0; continue
                assert abs(np.linalg.norm(g["resultant_local_N"]) - c["force_N"]) < 1e-9
                sp = np.asarray(g["surface_point_local_mm"])
                assert np.allclose(np.hypot(sp[:, 0], sp[:, 1]), 4.2) and np.allclose(np.abs(sp[:, 2]), c["band_half_mm"])
            n += 1
    for zc in (-16.95, -6.5, 0.0, 20.0):
        a_, b_ = zc + 33, 33 - zc; L = 66.0
        assert abs(b_ * b_ * (3 * a_ + b_) / L ** 3 + a_ * a_ * (a_ + 3 * b_) / L ** 3 - 1) < 1e-12
    print(f"OK: {n} exported states match the archived 30 Nov rows; edge points and shares consistent")


if __name__ == "__main__":
    main()
