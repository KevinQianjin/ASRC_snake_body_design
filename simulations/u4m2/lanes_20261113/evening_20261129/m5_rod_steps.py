"""M5 (and, as a reproduction check, M6) end rotations and inner-guide wrenches over the 3,405-state 500 g mission.

Same construction as ``evening_20261125/rod_steps.py`` but with the module index as a parameter:
``body_bond.rod_rotations`` hardcodes module 5 (M6).  Here module 4 is M5.  The M6 run must
reproduce the archived ``evening_20261125/results/rod_steps.npz`` before the M5 values are used.
Output: results/rod_steps_<module>.npz (same keys as the archived file).
"""
import argparse, sys, time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as Rot

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evening_20261124"))
import body_bond as BB  # noqa: E402

INDEX = {"M5": 4, "M6": 5}
_rod = _zs = None
_module = 5


def rod_rotations(rod, det, module):
    ang = np.radians(np.arange(0, 360, 30))
    face = lambda zz: np.c_[20 * np.cos(ang), 20 * np.sin(ang), np.full(len(ang), zz)]
    fits = {zz: BB.kabsch(face(zz) - [0, 0, -12], BB.CB.to_station(face(zz), module, -12, rod, det))
            for zz in (BB.BS.Z_LO, BB.BS.Z_HI, -24.0, 0.0, 24.0)}
    R0 = fits[BB.BS.Z_LO][0]
    rel = lambda a, b: Rot.from_matrix(fits[a][0].T @ fits[b][0]).as_rotvec()
    return Rot.from_matrix(R0.T @ fits[BB.BS.Z_HI][0]).as_rotvec(), rel(-24.0, 0.0), rel(0.0, 24.0)


def _init(module):
    global _rod, _zs, _module
    _rod, _zs, _ = BB.CB.load_motion()
    _module = module


def one(s):
    return (s, *rod_rotations(_rod, _rod.kinematic_metrics(_zs[s])[1], _module))


def main(name):
    t0 = time.monotonic()
    _, zs, _ = BB.CB.load_motion()
    n = len(zs)
    end = np.zeros((n, 3)); loc = np.zeros((n, 2, 3))
    with Pool(4, initializer=_init, initargs=(INDEX[name],)) as p:
        for k, (s, e, a, b) in enumerate(p.imap_unordered(one, range(n), chunksize=16)):
            end[s] = e; loc[s, 0] = a; loc[s, 1] = b
            if k % 1000 == 0:
                print(name, k, f"{time.monotonic() - t0:.0f}s", flush=True)
    W = np.stack([BB.CB.station_wrenches(name, st) for st in BB.STATIONS], 1)
    np.savez_compressed(HERE / f"results/rod_steps_{name}.npz", end_rotvec=end, local_rotvec=loc,
                        stations_mm=np.array(BB.STATIONS), station_wrench=W)
    print("done", name, f"{time.monotonic() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("modules", nargs="+", choices=sorted(INDEX))
    for m in p.parse_args().modules:
        main(m)
