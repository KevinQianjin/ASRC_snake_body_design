"""Search physically reflected tendon motions about vertical planes through native cap centres."""
import argparse
from collections import Counter
from pathlib import Path
import json
import numpy as np

from port_study import Wing, gates, get_baseline, save
from active_motion import Transitions
from place_routes import FAILURES, certify, labels, placement, prepare, samples
from rod_catalog import HEAD_COM_MM
from solve_routes import angles_of


def mirror(template):
    native=template["native"]; cap=np.array(native["center_mm"]);normal=np.array(native["normal"])
    transverse=np.cross(normal,[0.,1.,0.])
    if np.linalg.norm(transverse)<1e-9:transverse=np.array([0.,0.,1.])
    transverse/=np.linalg.norm(transverse)
    world=np.eye(3)-2*np.outer(transverse,transverse)
    local=np.diag([1.,1.,-1.])
    shift=cap-world@cap
    np.testing.assert_allclose(world@[0.,1.,0.],[0.,1.,0.],atol=1e-12)
    o={**template,"base":world@template["base"]@local,"pos":world@template["pos"]+shift,
       "frame":world@template["frame"]@local,"support":world@template["support"]+shift,
       "nodes":[x@world.T+shift for x in template["nodes"]],
       "frames":[world@x@local for x in template["frames"]]}
    return o,(world,local,shift)


def reflected_motion(template):
    geom,(s,l,t)=mirror(template);old=template["path"]
    # Local material curvature is an axial vector; extension is unchanged.
    def knot(k):
        out={**k}
        out["z"]=(np.asarray(k["z"]).reshape(-1,4)*[-1.,1.,-1.,1.]).ravel().tolist()
        # The physical rope slot order is +Y, +Z, -Y, -Z in A, B and C.
        for field in ("commands_mm","tensions_N"):
            out[field]=np.array(k[field]).reshape(3,4)[:,[0,3,2,1]].ravel().tolist()
        out["root_mm"]=(s@k["root_mm"]+t).tolist()
        out["nodes_mm"]=(np.array(k["nodes_mm"])@s.T+t).tolist()
        out["head_frame"]=(s@k["head_frame"]@l).tolist()
        return out
    def edge(e):return {**e,"knots":[knot(k) for k in e["knots"]]}
    geom["path"]={**old,"root_frame":geom["base"].tolist(),"pose_angles_deg":angles_of(geom["base"]),
                  "support_mm":geom["support"].tolist(),"entry":edge(old["entry"]),
                  "steering":[edge(e) for e in old["steering"]]}
    return geom


def run(a):
    wing=Wing(a.cad);ports=gates(wing,a.ports)
    for key,g in ports.items():g.label=key
    _,archive=get_baseline()
    sources=prepare(wing,archive)
    shapes={name:mirror(s)[0] for name,s in sources.items()}
    targets=[r for r in wing.records if r["id"] not in archive and (not a.only or r["id"] in a.only)]
    a.out.mkdir(parents=True,exist_ok=True)
    if a.solve:
        candidates=[(r["min_boundary_mm"],r) for f in a.solve.glob("*.json") for r in json.loads(f.read_text())["offers"]]
        candidates.sort(key=lambda v:-v[0])
        expanded={}
        for score,o in candidates:
            tar=o["target"]
            if a.only and tar not in a.only:continue
            receipt=a.out/(tar+".receipt.json.gz")
            name="_".join([tar,o["source"],o["port"],str(round(o["angle_deg"]*100))])
            status=a.out/(name+".json")
            if status.exists() or receipt.exists():continue
            source=o["source"]
            if source not in expanded:
                if len(expanded)>3:expanded.clear()
                expanded[source]=reflected_motion(sources[source])
            blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
            try:
                target=next(r for r in targets if r["id"]==tar)
                result=certify(wing,ports[o["port"]],expanded[source],target,o,Transitions(blank))
            except FAILURES as err:result=None;reason=str(err)
            else:
                result["study"]="reflected_winch_motion_through_native_port"
                save(receipt,[result]);reason="complete"
            save(status,dict(id=tar,port=o["port"],offer=o,drive="mirrored fixed winch",whole_route=bool(result),checks={reason:1}))
            print(name,reason,flush=True)
        return
    for target in targets:
        key=target["id"];report=a.out/(key+".json")
        if report.exists():continue
        choices=sorted((s for s in shapes.values() if s["native"]["area"]==target["area"]),
                       key=lambda s:np.linalg.norm(np.subtract(s["native"]["center_mm"],target["center_mm"])))
        diverse=[];seen=set()
        for s in choices:
            sig=(tuple(np.round(s["base"].ravel(),1)),tuple(np.round(s["pos"]-s["native"]["center_mm"],0)),len(s["nodes"]))
            if sig in seen:continue
            diverse.append(s);seen.add(sig)
            if len(diverse)>=a.templates:break
        data=samples(target["owner"]+11021,a.power);flags=Counter();offers=[]
        for src in diverse:
            for g in ports.values():
                offers+=placement(wing,g,src,target,data,flags,3,exact_trials=a.exact_trials)
        save(report,dict(id=key,checks=flags,offers=sorted(offers,key=lambda v:-v["min_boundary_mm"]),
                         templates=[s["native"]["id"] for s in diverse],scope="Mirrored shape screening; full sweeps pending"))
        print(key,len(offers),"mirrored placements",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","out"):p.add_argument(k,type=Path)
    p.add_argument("--only",nargs="+");p.add_argument("--power",type=int,default=8)
    p.add_argument("--templates",type=int,default=6);p.add_argument("--exact-trials",type=int,default=12)
    p.add_argument("--solve",type=Path)
    run(p.parse_args())
