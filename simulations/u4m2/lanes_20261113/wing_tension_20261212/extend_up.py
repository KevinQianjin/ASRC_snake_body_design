"""Use unbounded upper force and solve subsequent stops on a fixed tilted axis."""
import argparse
from limits import J,OUT,save,np,limit
from underside import scene,read
from fixed import fit

def start(key):
    d=dict(np.load(J/"proposals"/(key+".npz")))
    k=dict(z=d["z"][0],commands_mm=d["rest"][0],root_mm=d["root"][0])
    return dict(root_frame=d["base"],support_mm=d["support"],steering=[dict(knots=[k])],target_id=str(d["id"]),entry_label=str(d["port"]))

def solve(w,ports,t,p,i,narrow):
    q=fit(w,ports[p["entry_label"]],t,i,np.inf,trim=True,narrow=narrow,upward=p)
    print("Uncapped",i,len(q["options"]),q["history"][-1].get("force"),q["history"][-1]["status"])
    return q

def endpoint(p,option,key):
    b=np.array(p["root_frame"])
    k=p["steering"][-1]["knots"][-1]
    q=dict(z=option["z"],commands_mm=option["rest"],root_mm=np.array(k["root_mm"])+b[:,0]*option["shift"])
    return dict(p,target_id=key,steering=[dict(knots=[q])])

def run(opt):
    w,ports,t=scene()
    p=start(opt.src)
    branch=opt.src
    if opt.shorten:
        assert 0.<opt.shorten<=300.
        p["support_mm"]=p["support_mm"]+opt.shorten*np.asarray(p["root_frame"])[:,0]
    for item in opt.resume:
        state=read(OUT/"upward"/item)
        assert state["parent"]==branch and state["source"]==p["target_id"]
        p=endpoint(p,state["options"][-1][-1],state["id"])
        branch=item
    with limit(np.inf):
        for n in opt.targets:
            i="A2-"+n
            for narrow in [False,True]:
                path=OUT/"upward"/f"{opt.tag}_{p['target_id']}_{i}_{int(narrow)}.json"
                if path.exists():
                    q=read(path)
                    assert q["parent"]==branch
                else:
                    q=solve(w,ports,t,p,i,narrow)
                    q.update(parent=branch,shorten_mm=opt.shorten)
                    save(path,q)
                if q["options"]:
                    p=endpoint(p,q["options"][-1][-1],i)
                    branch=path.name
                    break
            else:
                if not opt.skip:break
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("targets",nargs="+")
    a.add_argument("--src",default="A2-030_40N_up2_027_1_aim")
    a.add_argument("--tag",default="near")
    a.add_argument("--shorten",type=float,default=0.)
    a.add_argument("--resume",nargs="+",default=[])
    a.add_argument("--skip",action="store_true")
    run(a.parse_args())
