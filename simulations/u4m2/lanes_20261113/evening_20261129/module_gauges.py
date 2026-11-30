"""Matched M5/M6 finite-gauge strain screen over the 3,405-state 500 g mission (linear FE).

Runs ``evening_20261128/attribution.py`` unchanged in physics (same crop planes, P2 tets, NiTi sleeve
backbone, 500 MPa bond at the four mounted ribs of the +/-12 mm guides, 15 linear load modes, Sobol
0.5/1.0 mm gauges) with three substitutions:

* body STL: the published lane-routed module STL (M5 anchor-B or M6 anchor-C);
* mission loads: ``results/rod_steps_<module>.npz`` from ``m5_rod_steps.py``;
* element-peak gauge sites are located at that module's own governing state (M6 used step 1869).

The M6 fixed peak sites from the 28 Nov evening study are added as fixed extra sites so both
modules are compared at identical locations as well as at their own peaks.
"""
import argparse, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EV28 = HERE.parent / "evening_20261128"
sys.path.insert(0, str(EV28))
import attribution as A  # noqa: E402
from strain_check import element_strain  # noqa: E402  (path added by crown_mesh)

cm, BS = A.cm, A.BS
CAD = HERE.parents[3] / "cad/lanes_u4m2/end_bellmouth_v1"
BODIES = {"M5": CAD / "M5_lane_anchorB.stl", "M6": CAD / "M6_lane_anchorC.stl"}
M6_SITES = ["m6_crown_peak,-4.161168554078605,-8.919598758581522,-20.519426483343892",
            "m6_ring_1,-4.374793975904893,-11.18186297635092,-5.1859461623468395"]


def make_peak_regions(extra_step):
    def peak_regions(body, modal, loads):
        positions = body.X[body.conn[:, :4]].mean(1)
        radial = np.hypot(*positions[:, :2].T)
        axial = np.abs(positions[:, 2])
        regions = {
            "whole_lattice": np.ones(len(axial), dtype=bool),
            "crown_neighborhood": (axial > 19.97) & (axial < 24) & (radial > 7) & (radial < 13),
            "inner_rings": (axial > 3) & (axial < 7) & (radial > 6) & (radial < 13),
        }
        output, extra = {}, {}
        for step in sorted(set(cm.STEPS) | {extra_step}):
            disp = (body.T @ (modal[:body.n] @ loads[step])).reshape(-1, 3)
            strain, _ = element_strain(body.X, body.conn, disp)
            mag = np.abs(np.linalg.eigvalsh(strain)).max(1)
            output[str(step)] = {}
            for name, mask in regions.items():
                i = int(np.argmax(np.where(mask, mag, -1)))
                output[str(step)][name] = dict(point_mm=positions[i].tolist(), strain=float(mag[i]))
                if step == extra_step:
                    extra["at_element_peak_" + name] = positions[i]
        return output, extra
    return peak_regions


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("module", choices=sorted(BODIES))
    p.add_argument("--out", required=True)
    p.add_argument("--peak-step", type=int, required=True)
    p.add_argument("--steps", type=int, nargs="+", default=[1709, 1869, 1884])
    p.add_argument("--lattice", type=Path)
    p.add_argument("--quality", type=float, default=7.0)
    p.add_argument("--volume", type=float, default=0.85)
    p.add_argument("--edge", type=float, default=0.39)
    p.add_argument("--max-tets", type=int, default=208000)
    p.add_argument("--extra-site", action="append", default=[])
    p.add_argument("--revision", required=True)
    args = p.parse_args()
    BS.BODY = BODIES[args.module]
    cm.INPUTS = HERE / f"results/rod_steps_{args.module}.npz"
    cm.STEPS = tuple(args.steps)
    cm.peak_regions = make_peak_regions(args.peak_step)
    args.extra_site = M6_SITES + args.extra_site
    A.run(args)
