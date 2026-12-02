"""Search denser orientations for only the remaining detached target cells."""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import time

import numpy as np

from bench_scan import DetachedPart,attitude,qualify_heads,write
from continue_active import ACTIVE,CLOSURE
from rod_catalog import COIL_PLANE_MM
from tank_geometry import TankGeometry


def poses(point,normal,width,dense):
    frame=attitude(-normal,0.)
    axes=[-normal]
    if dense:
        for tilt in (7.5,15.,22.5,29.5):
            lift=np.tan(np.radians(tilt))
            for a in np.radians(np.arange(0,360,45.)):
                axes.append(-normal+lift*(np.cos(a)*frame[:,1]+np.sin(a)*frame[:,2]))
    rolls=np.radians((0.,22.5,45.,67.5) if dense else (0.,15.,30.,45.,60.,75.))
    angles=np.array([attitude(d,r) for d in axes for r in rolls])
    half=width*np.sqrt(3000)/(2*70)
    planar=(0.,half*.86,-half*.86)
    offsets=np.array([[-COIL_PLANE_MM-stop,i,j] for stop in (7.5,11.,15.5,20.,24.5)
                      for i in planar for j in planar if not i or not j])
    heads=(np.einsum("nkj,mj->nmk",angles,offsets)+point).reshape((-1,3))
    return heads,np.repeat(angles,len(offsets),axis=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tank",type=Path)
    p.add_argument("previous",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--widths",nargs="+",type=float,default=(8.,4.))
    args=p.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    started=time.monotonic()
    with gzip.open(args.previous,"rt",encoding="utf-8") as f:
        earlier=json.load(f)
    with np.load(CLOSURE/"results/supplemental_mask.npz") as f:
        used=f["new"].copy()
    with np.load(ACTIVE/"results/surface_coverage.npz") as f:
        used |= f["first_frame"]>=0
    shots,stats=earlier["shots"],earlier["stats"]
    for k in shots:
        used[k["cells"]]=True
    tank=TankGeometry(args.tank)
    with np.load(args.tank) as data:
        labels=json.loads(data["labels"].item())
    for width in args.widths:
        for leaf in np.unique(tank.part_ids[tank.sources]):
            part=DetachedPart(tank,leaf)
            unfilled=~used[part.owned]
            start=float(part.areas[unfilled].sum()/1e6)
            diag=Counter()
            for i in np.flatnonzero(unfilled):
                if not unfilled[i]:
                    continue
                diag["target_cells_attempted"]+=1
                for expanded in (False,True):
                    candidates=poses(part.centers[i],part.normals[i],width,expanded)
                    photo=qualify_heads(part,i,width,unfilled,diag,*candidates)
                    if photo is None:
                        continue
                    used[photo["cells"]]=True
                    unfilled[np.searchsorted(part.owned,photo["cells"])]=False
                    diag["strokes"]+=1
                    shots.append({**photo,"leaf":int(leaf),"leaf_label":labels[leaf],"width_mm":width})
                    break
            end=float(part.areas[unfilled].sum()/1e6)
            stats.append(dict(leaf=int(leaf),leaf_label=labels[leaf],width_mm=width,scope="dense_residual",
                              starting_uncovered_m2=start,ending_uncovered_m2=end,
                              ending_uncovered_cells=int(unfilled.sum()),checks=dict(diag)))
            write(args.output,dict(shots=shots,stats=stats,elapsed_s=time.monotonic()-started,
                 simulated_combined_area_m2=float(tank.areas[used].sum()/1e6)))
            print(width,"mm",leaf,"delta",round(start-end,7),"m2; open",unfilled.sum(),"cells",flush=True)


if __name__=="__main__":
    main()
