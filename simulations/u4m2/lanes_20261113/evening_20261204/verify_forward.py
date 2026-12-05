"""(Copy of evening_20261203/verify_forward.py; only the import path changed so outputs land in evening_20261204/results.)

Independent forward replay of each redistribution path with the ARCHIVED fixed-winch solver.

The recorded winch commands (rest lengths) of every accepted step are applied in sequence with the archived
controller's FeedbackDrive.solve (closed_loop_cycle), starting from the archived motion state; a failed step
is bisected in command space (up to depth 5). Each replayed state is compared with the recorded step
(M5/M6 bend, head angles, tensions) and the final state is inspected with the controller's own acceptance
function (closed_loop_cycle.inspect: tank gap, fixed-winch tangent eigenvalue, geometry, tension range).
A direct one-jump solve from the archived state to the final commands was tried first and fails (model
domain error), see results/forward_check_onejump_FAILED.log; the commands therefore define a command PATH.
"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evening_20261203"))  # 4 Dec copy: archived solver unchanged; outputs go to this folder
from redistribute import plant, FeedbackDrive, FastTank, inspect, angles, bends, SRC  # noqa: E402

rod, _ = plant(); drive = FeedbackDrive(rod, 1., 1.); tank = FastTank()
arch = np.load(SRC / "controller_states.npz")


def solve(z, Ra, Rb, depth=0):
    try:
        x = drive.solve(z, Rb)
    except ValueError:
        x = None
    if x is not None or depth >= 5:
        return x
    Rm = (Ra + Rb) / 2
    zm = solve(z, Ra, Rm, depth + 1)
    return None if zm is None else solve(zm, Rm, Rb, depth + 1)


out = []
for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path)]
    state = int(Path(path).stem.split("_")[1][1:])
    z = arch["motion_z"][state].copy(); target = angles(rod, z)
    R = np.array(rows[0]["rest_m"]).reshape(3, 4); dev = []
    ok = True
    for r in rows[1:]:
        Rn = np.array(r["rest_m"]).reshape(3, 4)
        x = solve(z, R, Rn)
        if x is None:
            ok = False; print("replay failed at step", r["step"], flush=True); break
        z, R = x, Rn
        b5, b6, _ = bends(rod, z); y, e = angles(rod, z); T = drive.force(z, R).ravel()
        dev.append([abs(b5 - r["M5_bend_deg"]), abs(b6 - r["M6_bend_deg"]), abs(y - r["yaw_deg"]), abs(e - r["elevation_deg"]),
                    float(np.abs(T - np.array(r["tensions_N"])).max())])
    dev = np.array(dev)
    m, _ = inspect(rod, drive, z, R, dict(clamp_s_mm=15.0), tank, target)
    b5, b6, mods = bends(rod, z)
    row = dict(path=Path(path).name, state=state, steps=len(rows) - 1, replay_complete=ok,
               max_abs_deviation_from_recorded=dict(zip(("M5_deg", "M6_deg", "yaw_deg", "elevation_deg", "tension_N"),
                                                         dev.max(0).tolist() if len(dev) else [None] * 5)),
               final=dict(M5_bend_deg=b5, M6_bend_deg=b6, module_frame_bend_deg=mods,
                          tank_clearance_after_allowance_mm=m["clearance_mm"] - 1.5,
                          **{k: m[k] for k in ("yaw_deg", "elevation_deg", "yaw_error_deg", "elevation_error_deg", "minimum_tension_n",
                                               "peak_tension_n", "minimum_eigenvalue", "residual", "geometry_pass", "strain", "checks_pass")}))
    print(json.dumps(row), flush=True); out.append(row)
    (HERE / f"results/forward_replay_{Path(path).stem.replace('path_', '')}.json").write_text(json.dumps(row, indent=2) + "\n")
