"""Re-solve the loaded target poses after physically reorienting the panel set."""
import argparse
import variable
from variable import solve_free,InspectionPlant,HEAD_COM_MM,FAILURES
from limits import J,save,np,limit,PRE,read_gz
from underside import scene,transform,incidence
from unittest.mock import patch

def steer_to_hole(g,ns,b,align):
    # The insertion angle is optimized. Keep the line near the centre of the
    # two tight sections without demanding perpendicular entry.
    from fit_window import fixture
    r=g.inner_rims[-1]
    u=b[:,0]@r.basis
    q=ns[0]@r.basis
    c=q[1:]+(r.x-q[0])*u[1:]/min(u[0],-.08)-r.center[1:]
    return np.r_[fixture(g,ns,b,False),2.2*(.65-np.r_[c,-c]),12.*(-u[0]-.944)]

def search(w,g,t,plant,seed,frame,head,name,cap,mode,rate,steps):
    stage=J/"free"/(name+".json")
    if stage.exists():return
    print("Start",name,flush=True)
    try:
        from refined import Refined
        guard=Refined if cap==np.inf else variable.NativeClearance
        with limit(cap),patch.object(variable,"NativeClearance",guard),patch.object(variable,"shaft",steer_to_hole):
            rec=solve_free(w,g,t,plant,seed,dict(frame=frame,head_mm=head),name,cap,mode,rate=rate,limit=steps)
        if rec["result"]=="loaded":
            d=dict(np.load(J/"holds"/(name+".npz")))
            assert d["base"][1,0]>0
            print("Tilt from vertical",incidence(d["base"][:,0]))
    except FAILURES as exc:
        save(stage,dict(id=t["id"],name=name,port=g.label,upper_N=None if cap==np.inf else cap,result=str(exc)))
        print(name,exc)

def run(args):
    w,gates,ts=scene()
    R=transform()
    plant=InspectionPlant(HEAD_COM_MM)
    paths={r["trace"]["target_id"]:r["trace"] for r in read_gz(PRE/"receipts.json.gz")}
    for j in args.seeds.split(","):
        src=paths["A2-"+j]
        last=src["steering"][-1]["knots"][-1]
        seed=dict(root_frame=np.array(src["root_frame"]),z=np.array(last["z"]),tension=np.array(last["tensions_N"]))
        frame=R@last["head_frame"]
        head=R@last["nodes_mm"][-1]
        for key in args.keys:
            goal="A2-"+key
            c=np.asarray(ts[goal]["center_mm"])
            h=head+c-ts[src["target_id"]]["center_mm"]
            for port in args.ports.split(","):
                for mode in map(int,args.modes.split(",")):
                    name=f"{goal}_{args.cap:g}N_up{port}_{j}_{mode}"
                    search(w,gates["rib-"+port],ts[goal],plant,seed,frame,h,name,args.cap,mode,args.rate,args.steps)
if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("keys",nargs="+")
    a.add_argument("--seeds",default="027")
    a.add_argument("--ports",default="2")
    a.add_argument("--modes",default="1")
    a.add_argument("--cap",type=float,default=40.)
    a.add_argument("--rate",type=float,default=.27)
    a.add_argument("--steps",type=int,default=22)
    run(a.parse_args())
