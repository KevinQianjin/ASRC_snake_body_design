"""Seek new inspected area using the established active-body plan and fixed target mask."""

import argparse
import gzip
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ACTIVE=HERE.parent/"active_tank_inspection_20261129"
CLOSURE=HERE.parent/"tank_coverage_closure_20261129"
sys.path.insert(0,str(ACTIVE))
from active_motion import Transitions
from plan_tour import survey
from tank_geometry import TankGeometry
from tour_results import Bundle


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tank",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--max-passes",type=int,default=30)
    parser.add_argument("--seconds",type=float,default=690.)
    parser.add_argument("--attempts",type=int,default=120)
    a=parser.parse_args()
    a.catalogue=ACTIVE/"results/extended_catalogue.npz"
    with np.load(a.catalogue) as f:
        bank={name:f[name] for name in f.files}
    with gzip.open(ACTIVE/"results/scan_proposals.json.gz","rt",encoding="utf-8") as f:
        proposals=json.load(f)
    with np.load(CLOSURE/"results/supplemental_mask.npz") as f:
        covered=f["verified"]
    tank=TankGeometry(a.tank)
    assert covered.shape==tank.areas.shape
    run=Bundle(tank,a.output,proposals,a)
    survey(tank,Transitions(bank),proposals["stations"],run,a.max_passes,a.attempts,a.seconds,12,
           prior_covered=covered)
    if run.passes:
        run.finalize()


if __name__=="__main__":
    main()
