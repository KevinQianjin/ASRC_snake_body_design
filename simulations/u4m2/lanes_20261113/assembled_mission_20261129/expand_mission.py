"""Plan further active-body passes against the assembled-only baseline."""

import argparse
import gzip
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ACTIVE = HERE.parent / "active_tank_inspection_20261129"
EXTENSION = HERE.parent / "tank_combined_inspection_20261129/results/active"
INITIAL = ACTIVE / "results"
sys.path.insert(0, str(ACTIVE))
from active_motion import Transitions
from plan_tour import survey
from tank_geometry import TankGeometry
from tour_results import Bundle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tank", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--passes", type=int, default=140)
    parser.add_argument("--attempts", type=int, default=540)
    parser.add_argument("--seconds", type=float, default=1620.)
    args = parser.parse_args()
    args.catalogue = INITIAL / "extended_catalogue.npz"
    with np.load(args.catalogue) as archive:
        bank = dict(archive)
    with gzip.open(INITIAL / "scan_proposals.json.gz", "rt", encoding="utf-8") as f:
        proposals = json.load(f)
    tank = TankGeometry(args.tank)
    prior = np.zeros(len(tank.centers), bool)
    for previous in (INITIAL, EXTENSION):
        with np.load(previous / "surface_coverage.npz") as f:
            np.testing.assert_allclose(tank.centers, f["points_mm"], rtol=0, atol=1e-9)
            prior |= f["first_frame"] >= 0
    run = Bundle(tank, args.output, proposals, args)
    survey(tank, Transitions(bank), proposals["stations"], run,
           args.passes, args.attempts, args.seconds, 13, prior_covered=prior)
    if run.passes:
        run.finalize()


if __name__ == "__main__":
    main()
