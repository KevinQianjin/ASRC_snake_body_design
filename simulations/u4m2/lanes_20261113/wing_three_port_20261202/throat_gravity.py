"""Continue the 500 g force balance while explicitly tracking the native throat tangent and camera."""
import argparse
from collections import Counter
from pathlib import Path
import json
import numpy as np
from scipy.linalg import solve
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation
from scipy.stats import qmc

from port_study import Wing,NativeClearance,gates,read_gz,save
from active_motion import Rejected
from aim_windows import optical
from control_turn import correct
from gravity_turn import keeping_gravity
from place_routes import FAILURES
from rod_catalog import HEAD_COM_MM,FixedWinch,InspectionPlant,equilibrium,make_record,yaw_matrix
from solve_routes import angles_of


def path_geometry(plant,z):
    _,_,kin=plant.base.evaluate(z,detail=True)
    nodes=np.vstack(([-1020.,0.,0.],[0.,0.,0.],1000.*kin["points"]+[20.,0.,0.]))
    return nodes,kin["frames"][-1]


def throat_source(nodes,local_cap,b,center,plane):
    loc=center+(nodes-local_cap)@b.T
    axial=loc@plane.normal-plane.x
    ix=np.flatnonzero(axial[:-1]*axial[1:]<=0.)
    if not len(ix):raise Rejected("no_port_crossing_segment")
    vals=[]
    for j in ix:
        a=axial[j]/(axial[j]-axial[j+1])
        point=(1.-a)*loc[j]+a*loc[j+1]
        vals.append((np.linalg.norm(point-plane.center@plane.basis.T),j,float(a)))
    _,j,a=min(vals)
    return j,a


def target_features(plant,z,j,u,q):
    nodes,f=path_geometry(plant,z)
    pointer=nodes[j]*(1.-u)+nodes[j+1]*u-nodes[-1]-f@q
    tangent=nodes[j+1]-nodes[j];tangent/=np.linalg.norm(tangent)
    # The narrow port has a 3.0 or 6.5 mm radial tolerance after the geometric guards.
    return np.r_[pointer/15.,tangent*1.9,f[:,0]*2.,f[:,1]*.55,nodes[-1]/420.]


def try_static(wing,gate,row,plant,z,force,base,q,original,flags):
    ns,frames,bend,detail=make_record(plant,z)
    if bend[-1]>27. or plant.geometry_constraints(z,detail).min() < -1e-7 or np.abs(detail["q"][:,3]).max()>.05:
        flags["mechanical_gate"]+=1;return None
    draws=qmc.Sobol(4,scramble=True,seed=row["owner"]+115).random_base2(7)*2.-1.
    draws=np.vstack((np.zeros(4),draws*[12.,9.,7.,9.]))
    rot=np.array([yaw_matrix(v) for v in draws[:,0]]);bs=rot@base
    fs=bs@frames[-1];cap=np.asarray(row["center_mm"])
    heads=cap-np.einsum("nij,nj->ni",fs,q+draws[:,1:])
    ok,coils=optical(wing,gate.probe,row["owner"],heads,fs,flags)
    possible=[]
    for idx,coil in zip(ok,coils,strict=True):
        b=bs[idx];head=heads[idx];f=fs[idx];axis=b[:,0]
        nodes=head+(ns-ns[-1])@b.T;support=nodes[0]-1020.*axis
        if axis@gate.normal>=-.02 or support@gate.normal<gate.x+5. or not gate.keeps_inboard(head,f):continue
        try:gaps=NativeClearance(gate,axis,support).static(wing,nodes,f)
        except Rejected as err:flags[str(err)]+=1;continue
        possible.append((min(gaps),idx,coil,gaps))
    if not possible:return None
    _,idx,coil,gaps=max(possible,key=lambda v:v[0]);b=bs[idx]
    fixed=FixedWinch(plant).drive.inverse(z,force.reshape(3,4))
    st,reason=equilibrium(plant,z,fixed)
    if st is None:flags[reason]+=1;return None
    np.testing.assert_allclose(st["tension"],force,atol=3e-6,rtol=0.)
    pitch,_,roll=angles_of(b)
    st.update(root_frame=b,pitch=pitch,roll=roll,seed=-90521)
    hold=dict(id=row["id"],root_frame=b.tolist(),head_mm=heads[idx].tolist(),coil_mm=coil.tolist(),gaps_mm=list(gaps),
              bend_deg=float(np.degrees(np.arccos(np.clip(frames[-1,0,0],-1.,1.)))))
    return st,hold


def solve_case(wing,gate,row,offer,bank,flags):
    ix=offer["seed"];win=offer["custom_window"];F=np.asarray(win["frame"]);C=np.asarray(row["center_mm"])
    head=np.asarray(win["head_mm"]);q=F.T@(C-head)
    z=bank["z"][ix].copy();forces=bank["tension"][ix].copy();old=bank["root_frame"][ix]
    dst=F@bank["frames"][ix,-1].T
    plant=InspectionPlant(HEAD_COM_MM);plant.orient(old)
    ns,fr=path_geometry(plant,z)
    j,u=throat_source(ns,ns[-1]+fr@q,dst,C,gate.inner_rims[-1])
    desired=target_features(plant,z,j,u,q); up=old[1].copy()
    arc=np.cross(up,dst[1]);norm=np.linalg.norm(arc);total=np.arccos(np.clip(up@dst[1],-1.,1.))
    if norm<1e-9 and total>1.:
        arc=np.cross(up,np.eye(3)[np.argmin(abs(up))]);norm=np.linalg.norm(arc)
    first_up=up.copy()
    # Load the actual gravity continuously; staged inclinations are independent bench setups, not in-tank pivots.
    angle=0.
    while True:
        base=keeping_gravity(dst,up)
        plant.orient(base)
        trial=try_static(wing,gate,row,plant,z,forces,base,q,win,flags)
        if trial:return trial
        if abs(total-angle)<1e-5:break
        advanced=False
        for step in (8.,3.,1.):
            new_angle=min(total,angle+np.radians(step))
            nu=Rotation.from_rotvec(arc/max(norm,1e-12)*new_angle).apply(first_up)
            newb=keeping_gravity(dst,nu);plant.orient(newb)
            oldf=forces.reshape(3,4);H=plant.hessian(z,oldf);gradient=plant.evaluate(z,oldf)[1]
            D=solve(H,-np.column_stack((plant.control_jacobian(z).T,gradient)),assume_a="sym")
            eps=.004
            J=np.column_stack([(target_features(plant,z+eps*d,j,u,q)-target_features(plant,z-eps*d,j,u,q))/(2*eps) for d in D.T])
            error=desired-target_features(plant,z,j,u,q)-J[:,-1]
            sol=lsq_linear(np.vstack((J[:,:12],.004*np.eye(12))),np.r_[error,np.zeros(12)],
                 bounds=(np.maximum(-4.5,2.51-forces),np.minimum(4.5,29.96-forces)),method="bvls",tol=2e-8).x
            newf=forces+sol
            nz=correct(plant,z+D@np.r_[sol,1.],newf,H)
            if nz is None:continue
            z,forces,up,angle=nz,newf,nu,new_angle;advanced=True;flags["gravity_increments"]+=1;break
        if not advanced:flags["gravity_continuation_limit"]+=1;break
    return None


def run(a):
    scene=Wing(a.cad);ports=gates(scene,a.ports)
    targets={r["id"]:r for r in scene.records}
    windows={r["id"]:r["poses"] for r in read_gz(a.windows)} if a.windows else {}
    with np.load(a.bank) as src:bank=dict(src)
    cases=[]
    for f in a.matrix.glob("*.json"):
        r=json.loads(f.read_text())
        if r["port"] not in a.labels or a.only and r["id"] not in a.only:continue
        row=targets[r["id"]]
        if a.lower_area_one and (row["area"]!=1 or row["center_mm"][1]>=-250.):continue
        for i,o in enumerate(r["offers"][:a.each]):
            if "custom_window" not in o:
                if not windows:raise ValueError("Archived placements require their source optical windows")
                o={**o,"custom_window":windows[r["id"]][o["window"]]}
            cases.append((i,o["gravity_change_deg"],r["port"],o))
    a.out.mkdir(parents=True,exist_ok=True)
    for i,angle,label,o in sorted(cases,key=lambda k:k[:3]):
        key=o["id"]+"_"+label+"_"+str(o["window"])+"_"+str(o["seed"]);dest=a.out/(key+".json")
        if dest.exists():continue
        flags=Counter()
        try:result=solve_case(scene,ports[label],targets[o["id"]],o,bank,flags)
        except FAILURES as e:flags[str(e)]+=1;result=None
        data=dict(id=o["id"],port=label,source_offer=o,accepted=bool(result),checks=flags)
        if result:
            state,hold=result;data['hold']=hold
            np.savez_compressed(a.out/(key+".npz"),**state)
        save(dest,data);print(key,"loaded hold" if result else "open",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("cad","ports","bank","matrix","out"):p.add_argument(k,type=Path)
    p.add_argument("--each",type=int,default=2);p.add_argument("--only",nargs="+")
    p.add_argument("--labels",nargs="+",default=["rib-1","rib-2"])
    p.add_argument("--windows",type=Path);p.add_argument("--lower-area-one",action="store_true")
    run(p.parse_args())
