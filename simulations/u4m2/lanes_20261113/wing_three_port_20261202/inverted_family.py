"""Rebuild a downward-fold motion under the actual 500 g gravity, then search both lower fastener strips."""
import argparse
from collections import Counter
from pathlib import Path
import json
import numpy as np
from scipy.spatial.transform import Rotation

from port_study import Wing,gates,get_baseline,read_gz,save
from active_motion import Rejected,Transitions
from place_routes import FAILURES,certify,placement,prepare,samples
from refit_roll import resolve
from rod_catalog import HEAD_COM_MM,InspectionPlant
from solve_routes import angles_of,fit


def family(scene,source,mode,tilt,out):
    cap=np.asarray(source["native"]["center_mm"]); path=source["path"]; old=source["base"]
    world=np.diag([1.,-1.,1.]);local=np.diag([1.,1.,-1.])
    previous=np.diag([1.,1.,-1.])@old@local
    base=Rotation.from_euler("z",tilt,degrees=True).as_matrix()@world@old@local
    states={};log=[]
    edges=[path["entry"],*path["steering"]];bound=[e["knots"][-1] for e in edges]
    plant=InspectionPlant(HEAD_COM_MM)
    def mirrored(k):
        z=(np.asarray(k["z"]).reshape(-1,4)*[-1.,1.,-1.,1.]).ravel()
        fc=np.asarray(k["tensions_N"]).reshape(3,4)[:,[0,3,2,1]].ravel()
        cmd=np.asarray(k["commands_mm"]).reshape(3,4)[:,[0,3,2,1]]
        return z,fc,cmd
    if mode=="axis_fit":
        k=bound[-1];z,fc,cmd=mirrored(k)
        goal=world@k["head_frame"]@local
        base,_,_,_,_,_=fit(goal,base,z,cmd)
    for j,k in enumerate(bound):
        z,forces,cmd=mirrored(k)
        key=z.tobytes(),cmd.tobytes()
        if key not in states:
            if mode=="projected":
                from projected_gravity import projected
                states[key]=projected(plant,previous,base,z,forces)
            else:
                states[key]=resolve(plant,previous,base,z,forces,cmd/1000.,"tracked" if mode=="tracked" else "locked")
        full=states[key]
        log.append(dict(j=j,state=full))
    target=bound[-1];final=log[-1]["state"]
    q=np.array(target["head_frame"]).T@(cap-np.array(target["nodes_mm"][-1]))
    q=local@q
    fr=base@final["frames"][-1];last_head=cap-fr@q;last_root=last_head-base@final["nodes"][-1]
    depths=[float((np.array(k["root_mm"])-target["root_mm"])@old[:,0]) for k in bound]
    axis=base[:,0]
    def saved(state,root):
        return dict(z=state["z"].tolist(),commands_mm=state["rest"].tolist(),tensions_N=state["tension"].tolist(),
                    bend_deg=state["bend"].tolist(),scaled_tangent=state["stiffness"].item(),equilibrium_residual_Nm=state["residual"].item() if hasattr(state["residual"],"item") else state["residual"],
                    root_mm=root.tolist(),nodes_mm=(root+state["nodes"]@base.T).tolist(),head_frame=(base@state["frames"][-1]).tolist())
    virtual=[saved(k["state"],last_root+d*axis) for k,d in zip(log,depths)]
    initial=source["path"]["entry"]["knots"]
    feed=float(np.linalg.norm(np.subtract(initial[0]["root_mm"],initial[-1]["root_mm"])))
    entry={"knots":[saved(log[0]["state"],last_root+(depths[0]-feed)*axis),virtual[0]]}
    arcs=[dict(phase="steer_and_feed",knots=[x,y]) for x,y in zip(virtual,virtual[1:])]
    park=log[0]["state"]
    turn=float(np.degrees(np.arccos(np.clip(park["frames"][-1,:,0]@final["frames"][-1,:,0],-1.,1.))))
    support=last_root+float((source["support"]-source["nodes"][-1][0])@old[:,0])*axis
    trial=dict(target_id=path["target_id"],area=path["area"],capture_owner=path["capture_owner"],entry_label="oval",
               root_frame=base.tolist(),pose_angles_deg=angles_of(base),support_mm=support.tolist(),entry=entry,steering=arcs,
               active_axis_turn_deg=turn,active_tip_displacement_mm=float(np.linalg.norm(park["nodes"][-1]-final["nodes"][-1])),
               feed_assist_mm=float(np.abs(np.diff(depths)).sum()),geometry_scope="Re-equilibrated inverted template; CAD screened separately")
    # These are raw phase endpoints only. The placement solver must rebuild all CAD and motion evidence.
    save(out,trial)
    return trial


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    for k,g in ports.items():g.label=k
    _,paths=get_baseline()
    src=prepare(scene,{a.source:paths[a.source]})[a.source]
    a.out.mkdir(parents=True,exist_ok=True)
    for mode in a.modes:
        for tilt in a.tilt:
            name=mode+"_"+str(tilt)
            archive=a.out/(name+".template.json.gz"); failure=a.out/(name+".failed.json")
            if failure.exists():continue
            if archive.exists():path=read_gz(archive)
            else:
                try:path=family(scene,src,mode,tilt,archive)
                except FAILURES as err:
                    save(failure,dict(source=a.source,mode=mode,tilt_deg=tilt,reason=str(err)));continue
            template=prepare(scene,{a.source:path})[a.source]
            for trg in (r for r in scene.records if r["area"]==1 and r["id"] not in paths and r["center_mm"][1]<-280.):
                key=trg["id"]
                status=a.out/(key+"_"+name+".json");receipt=a.out/(key+".receipt.json.gz")
                if status.exists() or receipt.exists():continue
                flags=Counter()
                offers=placement(scene,ports["oval"],template,trg,samples(trg["owner"]+621,a.power),flags,3,exact_trials=15)
                item=None
                for o in offers:
                    blank={k:[] for k in ("z","rest","stiffness","pitch","roll")};blank["com_mm"]=HEAD_COM_MM
                    try:item=certify(scene,ports["oval"],template,trg,o,Transitions(blank))
                    except FAILURES as err:flags["motion_"+str(err)]+=1
                    else:
                        item["study"]="downward_fold_with_actual_gravity"
                        save(receipt,[item]);break
                save(status,dict(id=key,port="oval",drive=name,checks=flags,offers=offers,full=bool(item)))
                print(key,name,len(offers),"route" if item else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","out"):p.add_argument(k,type=Path)
    p.add_argument("--source",default="A1-065");p.add_argument("--modes",nargs="+",choices=["locked","tracked","axis_fit","projected"],default=["locked","axis_fit","tracked"])
    p.add_argument("--tilt",type=float,nargs="+",default=[0.,12.,-12.]);p.add_argument("--power",type=int,default=8)
    run(p.parse_args())
