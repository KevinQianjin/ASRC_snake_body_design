"""Edge-inclusive M5 (or M6) rod/bore contact check for redistributed states (evening_20261130 EdgeContactModel, unedited).

For each saved fixed-winch state (z, R) this recomputes the two inputs the contact model takes from the motion
archive -- the M5 end rotation (evening_20261129 rod_rotations) and the M5 +/-12 mm guide-station wrenches
(cycle_closeout_20261119 guide_loads.record, the same function that produced guide_hole_loads.npz) -- and then
solves the coupled body + NiTi-rod + ring contact problem (h = 1 mm, sharp edge, D0-frame wrenches).
--reproduce first checks that archived state inputs are reproduced exactly.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; L = HERE.parent
for p in (L / "cycle_closeout_20261119", L / "shared_bore_20261119", L.parent / "backbone_20261108",
          L / "evening_20261129", L / "evening_20261130"):
    sys.path.insert(0, str(p))
from replay import plant  # noqa: E402
from guide_loads import record as guide_record  # noqa: E402
from closed_loop_cycle import FeedbackDrive  # noqa: E402
import m5_rod_steps as MS  # noqa: E402
import edge_contact as EC  # noqa: E402

SRC = L / "cycle_closeout_20261119/results/yaw_pitch"


def inputs(rod, z, T, module="M5"):
    det = rod.base.kinematic_metrics(z)[1]
    end = MS.rod_rotations(rod.base, det, MS.INDEX[module])[0]
    tags, h, _, _, _ = guide_record(rod.base, rod.profiles, z, T, True)
    W = np.stack([h[[k for k, t in enumerate(tags) if t[0] == module and t[1] == st]].sum(axis=0).reshape(6)
                  for st in (-12, 12)])
    return end, W


def main(a):
    rod, _ = plant(); drive = FeedbackDrive(rod, 1., 1.)
    Kl, rz, S0 = EC.load(a.module)
    model = EC.EdgeContactModel(Kl, rz, h=1.0, r_edge=0.0, k_l=2.0e4, exact_rot=True)
    cases = []
    arch = np.load(SRC / "controller_states.npz")
    for s in a.reproduce:
        z = arch["motion_z"][s]; T = arch["motion_tensions_N"][s].reshape(3, 4)
        end, W = inputs(rod, z, T, a.module)
        err = dict(end=float(np.abs(end - S0["end_rotvec"][s]).max()), wrench=float(np.abs(W - S0["station_wrench"][s]).max()))
        print("reproduce", s, err, flush=True)
        cases.append((f"archived_{s}", end, W, err))
    for path in a.states:
        f = np.load(path)
        T = drive.force(f["z"], f["rest_m"])
        end, W = inputs(rod, f["z"], T, a.module)
        cases.append((Path(path).stem, end, W, None))
    out = Path(a.out)
    with out.open("a") as fo:
        for name, end, W, err in cases:
            S = dict(end_rotvec=end[None], station_wrench=W[None])
            _, r = EC.run_state(model, S, 0)
            r.update(case=name, module=a.module, end_bend_deg=float(np.degrees(np.linalg.norm(end))), input_reproduction=err)
            print(name, EC.short(r), flush=True)
            fo.write(json.dumps(r, default=float) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reproduce", type=int, nargs="*", default=[])
    p.add_argument("--states", nargs="*", default=[])
    p.add_argument("--module", default="M5", choices=("M5", "M6"))
    p.add_argument("--out", required=True)
    main(p.parse_args())
