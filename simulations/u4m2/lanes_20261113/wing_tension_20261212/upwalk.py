"""Plan backward in the downward-facing frame. Verification runs both ways."""
import argparse
from unittest.mock import patch
from underside import scene,incidence
from limits import J,save,np,limit
from withdraw import ceiling,solve_step,FAILURES
from transit import centre,local_constraints
from passage import gradient
from turn_out import aim
from escape import update
import retrieval

def go(w,gs,ts,key,opt):
    d=dict(np.load(J/"holds"/(key+".npz")))
    b=d["base"]
    i=str(d["id"])
    g=gs[str(d["port"])]
    name=key+"_"+opt.tag
    assert b[1,0]>0 and g.label.startswith("rib")
    print("Upward insertion",name,incidence(b[:,0]))
    with limit(ceiling(key)),patch.object(retrieval,"solve_step",update if opt.qp else solve_step),patch.object(retrieval,"constraints",gradient if opt.refined else local_constraints),patch.object(retrieval,"align_circle",aim if opt.aim else centre):
        try:
            from uncapped import walk
            planner=walk if ceiling(key)==np.inf else retrieval.walk
            return planner(w,g,ts[i],b,d["root"],d,name,limit=opt.steps,base_step=opt.step,retreat=opt.retreat,refresh=1,clear=7.8,horizon=opt.horizon,feed_weight=opt.feed,bend_weight=opt.bend,wall_weight=1.,circle=True,refined=opt.refined,locked=True,resume=key+"_"+opt.resume if opt.resume else None)
        except FAILURES as exc:
            save(J/"failures"/(name+".json"),dict(name=name,reason=str(exc)))
            print(name,exc)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("keys",nargs="+")
    p.add_argument("--tag",default="rise")
    p.add_argument("--refined",action="store_true")
    p.add_argument("--aim",action="store_true")
    p.add_argument("--qp",action="store_true")
    p.add_argument("--steps",type=int,default=70)
    p.add_argument("--step",type=float,default=1.8)
    p.add_argument("--retreat",type=float,default=11.)
    p.add_argument("--bend",type=float,default=20.)
    p.add_argument("--feed",type=float,default=2.85)
    p.add_argument("--horizon",type=float,default=185.)
    p.add_argument("--resume")
    a=p.parse_args()
    w,g,t=scene()
    for key in a.keys:go(w,g,t,key,a)
