"""Explore fixed-axis continuous routes beyond the former M6 screen."""
from fixed import fit
from train import initial,precise
from extend_up import endpoint,start
from underside import scene,read
from limits import OUT,save,np,released
import argparse

def run(opt):
    w,ports,t=scene()
    p=start(opt.src) if opt.proposal else initial(opt.src)
    prev=opt.src
    if opt.advance:
        from train import shortened
        if opt.proposal:
            assert 0.<opt.advance<=260.
            p["support_mm"]=np.asarray(p["support_mm"])+opt.advance*np.asarray(p["root_frame"])[:,0]
        else:p=shortened(p,opt.advance)
    for name in opt.resume:
        fit0=read(OUT/"upward"/name)
        assert fit0["source"]==p["target_id"] and fit0["parent"]==prev
        p=endpoint(p,fit0["options"][-1][-1],fit0["id"])
        prev=name
    with precise():
        assert released()
        for target in opt.goals:
            for mode in ("ordinary","narrow","clearance"):
                f=OUT/"upward"/f"{opt.tag}_{p['target_id']}_{target}_{opt.variant}{mode}.json"
                if f.exists():
                    q=read(f)
                    assert q["parent"]==prev and q["M6_limit_deg"] is None
                else:
                    q=fit(w,ports[p["entry_label"]],t,target,np.inf,trim=True,narrow=mode=="narrow",upward=p,clearance=mode=="clearance")
                    q.update(parent=prev,mode=mode,advance_mm=opt.advance)
                    save(f,q)
                print(target,mode,len(q["options"]),q["history"][-1].get("bend"),q["history"][-1].get("force"))
                if q["options"]:
                    p=endpoint(p,q["options"][-1][-1],target)
                    prev=f.name
                    break
            else:
                break

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument("--advance",type=float,default=0.)
    a.add_argument("--resume",nargs="+",default=[])
    a.add_argument("--variant",default="")
    a.add_argument("--proposal",action="store_true")
    a.add_argument("--src",default="A2-042_infN_low")
    a.add_argument("--tag",default="over")
    a.add_argument("goals",nargs="+")
    run(a.parse_args())
